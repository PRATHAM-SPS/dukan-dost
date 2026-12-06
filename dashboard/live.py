"""Routes for the live counter screen: the voice call (WebRTC), the event stream and the camera."""

import asyncio
import json

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from loguru import logger
from pipecat.transports.base_transport import TransportParams
from pipecat.transports.smallwebrtc.connection import IceServer, SmallWebRTCConnection
from pipecat.transports.smallwebrtc.request_handler import (
    IceCandidate, SmallWebRTCPatchRequest, SmallWebRTCRequest, SmallWebRTCRequestHandler)
from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport

import bot as voice_bot
from app import config, db, faces, languages, voices, wake
from app.camera import CameraError, bridge_for

router = APIRouter()
webrtc = SmallWebRTCRequestHandler(
    ice_servers=[IceServer(**srv) for srv in config.ICE_SERVERS] or None)
_calls: set[asyncio.Task] = set()
MAX_IMAGE_BYTES = 4_000_000


def _need_header(request: Request) -> None:
    # A custom header cannot be sent by a cross-site form post, so this blocks drive-by requests.
    if request.headers.get("x-requested-with") != "dashboard":
        raise HTTPException(status_code=403, detail="Missing dashboard header")


def _shop(request: Request) -> int:
    """The logged-in shop (set by the login middleware in dashboard/app.py)."""
    return request.state.shop_id


async def _need_camera(request: Request) -> None:
    if not (await db.shop_info(_shop(request)))["has_camera"]:
        raise HTTPException(status_code=409, detail="The camera is turned off for this shop. Turn it on in Settings.")


@router.get("/api/config")
async def get_config(request: Request):
    info = await db.shop_info(_shop(request))
    return {"shop": info["shop"], "owner": info["owner"], "default_mode": config.VOICE_MODE,
            "modes": ["live", "economy"], "ice_servers": config.ICE_SERVERS,
            "language": info["language"], "languages": languages.public_list(),
            "voice": info["voice"], "voices": voices.public_list(),
            "owner_has_photo": info["owner_has_photo"], "wake_phrase": _phrase(info), "assistant": info["wake"]["name"],
            "has_camera": info["has_camera"]}


def _phrase(info: dict) -> str:
    return f"{info['wake']['prefix'].capitalize()} {info['wake']['name']}"


def _settings_view(info: dict) -> dict:
    return {"shop": info["shop"], "owner": info["owner"], "language": info["language"], "voice": info["voice"],
            "has_camera": info["has_camera"], "owner_has_photo": info["owner_has_photo"], "owner_photos": info["owner_faces"],
            "wake": {**info["wake"], "phrase": _phrase(info)}}


@router.get("/api/settings")
async def get_settings(request: Request):
    return {**_settings_view(await db.shop_info(_shop(request))), "languages": languages.public_list(),
            "voices": voices.public_list(), "wake_prefixes": list(wake.PREFIXES),
            "sleep_after_secs": config.SLEEP_AFTER_SECS,
            "calling": {"ready": not config.calling_missing(), "missing": config.calling_missing()}}


_previews: dict[tuple[str, str, str], bytes] = {}


@router.get("/api/voices/preview")
async def voice_preview(request: Request, voice: str, language: str = "hi-IN"):
    """A few seconds of the chosen voice in the chosen language (Google Chirp 3 HD), cached per voice and language."""
    if voice not in voices.BY_ID:
        raise HTTPException(status_code=404, detail="Unknown voice")
    language = languages.base(languages.normalise(language))
    name = (await db.shop_info(_shop(request)))["wake"]["name"]
    key = (voice, language, name)
    if key not in _previews:
        try:
            _previews[key] = await asyncio.to_thread(_synthesize, voice, language, name)
        except Exception as e:  # network, quota, permissions
            logger.warning(f"Voice preview failed: {e}")
            raise HTTPException(status_code=502, detail="Could not create the preview. Check the Google Cloud setup.")
    return Response(_previews[key], media_type="audio/wav", headers={"Cache-Control": "private, max-age=86400"})


_tts_client = None


def _synthesize(voice: str, language: str, name: str = "Pant", text: str | None = None, rate: int = 24000) -> bytes:
    global _tts_client
    from google.cloud import texttospeech as tts
    if _tts_client is None:
        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_file(config.SERVICE_ACCOUNT_FILE) \
            if config.HAS_SERVICE_ACCOUNT else None
        _tts_client = tts.TextToSpeechClient(credentials=creds)
    r = _tts_client.synthesize_speech(
        input=tts.SynthesisInput(text=text or voices.SAMPLES[language].format(name=name)),
        voice=tts.VoiceSelectionParams(language_code=language, name=languages.tts_voice(language, voice)),
        audio_config=tts.AudioConfig(audio_encoding=tts.AudioEncoding.LINEAR16, sample_rate_hertz=rate))
    return r.audio_content


@router.put("/api/settings")
async def put_settings(request: Request):
    """Change any of: shop, owner, language, voice. Voice and language apply from the next Start counter."""
    _need_header(request)
    body = await request.json()
    allowed = {"shop", "owner", "language", "voice", "wake_prefix", "wake_name", "wake_sounds", "has_camera"}
    if set(body) - allowed or not body:
        raise HTTPException(status_code=422, detail=f"Send one or more of: {', '.join(sorted(allowed))}")
    if "has_camera" in body and not isinstance(body["has_camera"], bool):
        raise HTTPException(status_code=422, detail="has_camera must be true or false")
    info = await db.update_shop_settings(
        _shop(request), name=body.get("shop"), owner=body.get("owner"), language=body.get("language"),
        voice=body.get("voice"), wake_prefix=body.get("wake_prefix"), wake_name=body.get("wake_name"),
        wake_sounds=body.get("wake_sounds"), has_camera=body.get("has_camera"))
    return _settings_view(info)


def _spec_from(prefix: str, name: str, sounds: str) -> wake.WakeSpec:
    try:
        return wake.make_spec(prefix, name, sounds)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/api/wake/check")
async def wake_check(request: Request):
    """Is this wake phrase usable? Says it aloud with four Google voices and counts how many the offline listener
    catches. Nothing is saved."""
    _need_header(request)
    b = await request.json()
    spec = _spec_from(b.get("prefix"), b.get("name"), b.get("sounds", ""))
    hits = total = 0
    unavailable = ""
    for lang, voice in (("en-IN", "Aoede"), ("en-IN", "Charon"), ("hi-IN", "Aoede"), ("hi-IN", "Charon")):
        try:
            wav = await asyncio.to_thread(_synthesize, voice, lang, spec.name, f"{spec.phrase}.", 16000)
        except Exception as e:
            unavailable = "Could not run the voice check (Google text-to-speech unavailable)."
            logger.warning(f"Wake check synthesis failed: {e}")
            break
        total += 1
        ok, _ = await asyncio.to_thread(wake.local_detect, wav[44:] + b"\x00" * 8000, 16000, spec)
        hits += ok
    strength = None if not total else ("good" if hits >= 3 else "fair" if hits == 2 else "poor")
    return {"phrase": spec.phrase, "known_words": list(spec.heard), "unknown_words": [w for w in spec.words if w not in spec.heard],
            "hits": hits, "tested": total, "strength": strength, "message": unavailable}


@router.post("/api/wake/test")
async def wake_test(request: Request, prefix: str, name: str, sounds: str = ""):
    """Microphone test: the browser sends about 3 seconds of 16 kHz mono 16-bit PCM; says whether it caught the phrase."""
    _need_header(request)
    pcm = await request.body()
    if not 16000 <= len(pcm) <= 16000 * 2 * 10:
        raise HTTPException(status_code=422, detail="Send between 0.5 and 10 seconds of audio.")
    spec = _spec_from(prefix, name, sounds)
    words = await asyncio.to_thread(wake.local_words, pcm, 16000, spec)
    heard, _ = await asyncio.to_thread(wake.local_detect, pcm, 16000, spec)
    return {"heard": heard, "words": [w["word"] for w in words]}


@router.post("/api/owner/face")
async def owner_face(request: Request, replace: bool = False):
    """Save the shopkeeper's own face from a camera frame (JPEG body)."""
    _need_header(request)
    await _need_camera(request)
    jpeg = await _jpeg(request)
    try:
        found = await asyncio.to_thread(faces.analyze_all, jpeg)
    except faces.FaceError as e:
        raise HTTPException(status_code=422, detail=str(e))
    if len(found) > 1:
        raise HTTPException(status_code=409, detail="More than one face is in view. Stand in front of the camera alone.")
    face = found[0]
    gallery = [(cid, faces.from_bytes(b)) for cid, b in await db.face_gallery(_shop(request))]
    if faces.best_match(face.embedding, gallery):
        raise HTTPException(status_code=409, detail="This face is already saved as a customer. Stand in front of the camera alone.")
    info = await db.enroll_owner_face(_shop(request), faces.to_bytes(face.embedding), face.thumbnail, replace=replace)
    return {"owner_has_photo": info["owner_has_photo"], "photos_saved": info["owner_faces"]}


@router.delete("/api/owner/face")
async def owner_face_delete(request: Request):
    _need_header(request)
    await db.forget_owner_face(_shop(request))
    return {"owner_has_photo": False}


@router.get("/api/owner/photo")
async def owner_photo(request: Request):
    data = await db.owner_photo(_shop(request))
    if not data:
        raise HTTPException(status_code=404)
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.post("/api/offer")
async def offer(body: SmallWebRTCRequest, request: Request):
    shop_id = _shop(request)
    mode = (body.request_data or {}).get("mode") or config.VOICE_MODE
    if mode not in ("live", "economy"):
        raise HTTPException(status_code=422, detail="mode must be live or economy")

    async def on_connection(connection: SmallWebRTCConnection):
        transport = SmallWebRTCTransport(
            webrtc_connection=connection,
            params=TransportParams(audio_in_enabled=True, audio_out_enabled=True))

        async def run():
            try:
                await voice_bot.run_bot(transport, mode=mode, idle_timeout_secs=300,
                                        standby=bool((body.request_data or {}).get("standby")),
                                        session_id=connection.pc_id, shop_id=shop_id)
            except Exception:
                logger.exception("Voice call crashed")
                bridge_for(shop_id).publish({"type": "call", "state": "error", "session": connection.pc_id})

        task = asyncio.create_task(run())
        _calls.add(task)
        task.add_done_callback(_calls.discard)

    return await webrtc.handle_web_request(request=body, webrtc_connection_callback=on_connection)


@router.patch("/api/offer")
async def ice_candidate(request: dict):
    patch = SmallWebRTCPatchRequest(
        pc_id=request["pc_id"], candidates=[IceCandidate(**c) for c in request.get("candidates", [])])
    await webrtc.handle_patch_request(patch)
    return {"status": "success"}


@router.post("/api/wake")
async def wake_now(request: Request):
    """The 'Wake now' button, for a noisy shop or when the wake word is not picked up."""
    _need_header(request)
    gate = bridge_for(_shop(request)).gate
    if not gate:
        raise HTTPException(status_code=409, detail="The counter is not in standby")
    await gate.force_wake()
    return {"ok": True}


@router.get("/api/events")
async def events(request: Request):
    bridge = bridge_for(_shop(request))
    queue = bridge.subscribe()

    async def stream():
        try:
            yield "retry: 2000\n\n"
            while not await request.is_disconnected():
                try:
                    event = await asyncio.wait_for(queue.get(), 15)
                    yield f"data: {json.dumps(event, default=str)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            bridge.unsubscribe(queue)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


async def _jpeg(request: Request) -> bytes:
    data = await request.body()
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image missing or too large")
    return data


@router.post("/api/snapshot/{sid}")
async def snapshot(sid: str, request: Request):
    """The browser answers a capture_request from the agent with a JPEG frame."""
    _need_header(request)
    if not bridge_for(_shop(request)).deliver(sid, await _jpeg(request)):
        raise HTTPException(status_code=404, detail="Nobody is waiting for that snapshot")
    return {"ok": True}


@router.post("/api/snapshot/{sid}/fail")
async def snapshot_fail(sid: str, request: Request):
    _need_header(request)
    bridge_for(_shop(request)).fail(sid, "The camera is off or not allowed in the browser.")
    return {"ok": True}


@router.post("/api/face/scan")
async def scan(request: Request):
    """Manual 'Who is this?' button: same lookup the voice agent does, without talking."""
    _need_header(request)
    await _need_camera(request)
    jpeg = await _jpeg(request)
    try:
        found = await asyncio.to_thread(faces.analyze_all, jpeg)
    except faces.FaceError as e:
        return {"status": "error", "message": str(e)}
    gallery = [(cid, faces.from_bytes(b)) for cid, b in await db.face_gallery(_shop(request)) + await db.owner_gallery(_shop(request))]
    matched = [(f, faces.best_match(f.embedding, gallery)) for f in found]
    others = [(f, h) for f, h in matched if not (h and h[0] == db.OWNER_ID)]
    _face, hit = (others or matched)[0]  # the shopkeeper's own face is skipped when someone else is in view
    if not hit:
        return {"status": "new"}
    if hit[0] == db.OWNER_ID:
        return {"status": "owner", "owner": (await db.shop_info(_shop(request)))["owner"]}
    return {"status": "known", "confidence": round(hit[1], 2), "card": await db.customer_card(_shop(request), hit[0])}


@router.get("/api/customers/{customer_id}/photo")
async def photo(customer_id: int, request: Request):
    data = await db.customer_photo(_shop(request), customer_id)
    if not data:
        raise HTTPException(status_code=404)
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=60"})


@router.delete("/api/customers/{customer_id}/face")
async def forget(customer_id: int, request: Request):
    _need_header(request)
    if not await db.forget_face(_shop(request), customer_id):
        raise HTTPException(status_code=404)
    bridge_for(_shop(request)).publish({"type": "data_changed"})
    return {"forgotten": True}


async def close():
    await webrtc.close()

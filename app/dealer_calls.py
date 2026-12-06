"""Calling a dealer for the owner: placing the Plivo call, tracking it, and turning it into a summary.

Flow (see also dealer_bot.py and the /plivo routes in dashboard/app.py):
  1. The owner approves an order with the code -> `start_call(order)` asks Plivo to call the dealer.
  2. Plivo fetches /plivo/answer, which tells it to stream the call audio to our websocket /plivo/ws.
  3. dealer_bot.py talks to the dealer there. When the call ends it calls `finalize()` with what was said.
  4. `finalize()` stores the summary, shows it on the owner's screen and has the owner's voice assistant read it out.

The three Plivo callbacks carry a signed token for their order, so nobody can drive a call by guessing a URL.
"""

import asyncio
import hashlib
import hmac
import json
import os
import urllib.parse

import aiohttp
import certifi
import ssl
from loguru import logger

from app import auth, config, db
from app.camera import bridge_for

PLIVO_API = os.getenv("PLIVO_API_BASE", "https://api.plivo.com/v1") + "/Account/{auth_id}/Call/"  # the override is for tests
OUTCOME_STATUS = {"confirmed": "ordered", "partial": "ordered"}  # everything else the dealer says = not ordered
_connected: set[int] = set()  # orders whose audio websocket has opened (the dealer picked up)
_openings: dict[int, asyncio.Task] = {}  # order id -> task giving (opening text, 8 kHz audio), made while the phone rings
_muted: set[int] = set()  # orders whose call is holding the owner's microphone off
_watchdogs: dict[int, asyncio.Task] = {}


# ----------------------------------------------------------------------------- signed links for Plivo
def token(order_id: int) -> str:
    return hmac.new(auth._secret(), f"dealer-call:{order_id}".encode(), hashlib.sha256).hexdigest()[:32]


def valid_token(order_id: int, t: str | None) -> bool:
    return bool(t) and hmac.compare_digest(token(order_id), t)


def plivo_number(phone: str) -> str:
    """Dealer numbers are stored as 10 digits; Plivo wants the country code."""
    digits = "".join(ch for ch in phone if ch.isdigit())
    return "91" + digits if len(digits) == 10 else digits


def public(order: dict) -> dict:
    """The order as the screen sees it (no phone number, no transcript)."""
    return {k: order[k] for k in ("id", "dealer", "company", "items", "status", "summary", "result", "created_at", "ended_at")}


def _event(order: dict, state: str, **extra) -> None:
    bridge_for(order["shop_id"]).publish({"type": "dealer_call", "state": state, "order": public(order), **extra})


# ----------------------------------------------------------------------------- placing the call
def _http() -> aiohttp.ClientSession:
    # python.org builds of Python on macOS ship no CA bundle, so use certifi's
    return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20), connector=aiohttp.TCPConnector(ssl=ssl.create_default_context(cafile=certifi.where())))


async def _plivo_post(path_url: str, data: dict) -> dict:
    auth_ = aiohttp.BasicAuth(config.PLIVO_AUTH_ID, config.PLIVO_AUTH_TOKEN)
    async with _http() as http:
        async with http.post(path_url, json=data, auth=auth_) as r:
            body = await r.text()
            if r.status not in (200, 201, 202):
                raise RuntimeError(f"Plivo said {r.status}: {body[:200]}")
            return json.loads(body) if body else {}


def _plivo_base() -> str:
    return PLIVO_API.format(auth_id=config.PLIVO_AUTH_ID)


async def start_call(order: dict) -> dict:
    """Ask Plivo to call the dealer. The order must already be 'calling' (the owner's code was right)."""
    missing = config.calling_missing()
    if missing:
        await _end(order["id"], "failed", "The call could not be placed because phone ordering is switched off in this version.", {"outcome": "not_placed"})
        raise db.ToolError("Phone ordering to dealers is switched off in this version. Tell the shopkeeper simply and politely that the order was not placed. Do not mention settings or keys.")
    q = urllib.parse.urlencode({"order": order["id"], "t": token(order["id"])})
    base = config.PUBLIC_BASE_URL
    try:
        res = await _plivo_post(_plivo_base(), {
            "to": plivo_number(order["dealer_phone"]), "from": config.PLIVO_PHONE_NUMBER,
            "answer_url": f"{base}/plivo/answer?{q}", "answer_method": "GET",
            "ring_url": f"{base}/plivo/ring?{q}", "ring_method": "POST",
            "hangup_url": f"{base}/plivo/hangup?{q}", "hangup_method": "POST"})
    except Exception as e:
        logger.warning(f"Plivo call failed to start: {e}")
        await _end(order["id"], "failed", "The call could not be placed (the phone service refused it). The order was not made.",
                   {"outcome": "not_placed", "error": str(e)[:200]})
        raise db.ToolError("The call to the dealer could not be placed. Tell the shopkeeper the order was not made.") from None
    uuid = res.get("request_uuid") or res.get("message_uuid") or ""
    await db.set_order_call(order["id"], uuid)
    bridge_for(order["shop_id"]).dealer_calls_active += 1
    _muted.add(order["id"])
    _event(order, "calling")
    _openings[order["id"]] = asyncio.create_task(prepare_opening(order))
    _watchdogs[order["id"]] = asyncio.create_task(_watchdog(order["id"], uuid))
    return {"calling": True, "dealer": order["dealer"], "order_id": order["id"]}


_OPENINGS = {
    "hi": {"female": "नमस्ते, मैं {shop} से {owner} की वॉइस असिस्टेंट बोल रही हूँ। मुझे एक ऑर्डर देना था।",
           "male": "नमस्ते, मैं {shop} से {owner} का वॉइस असिस्टेंट बोल रहा हूँ। मुझे एक ऑर्डर देना था।"},
    "mr": {"female": "नमस्कार, मी {shop} मधून {owner} यांची व्हॉइस असिस्टंट बोलत आहे. मला एक ऑर्डर द्यायची होती.",
           "male": "नमस्कार, मी {shop} मधून {owner} यांचा व्हॉइस असिस्टंट बोलत आहे. मला एक ऑर्डर द्यायची होती."},
}
_EN_OPENING = "Hello, this is the voice assistant of {owner} from {shop}. I am calling to place an order."


async def prepare_opening(order: dict) -> tuple[str, bytes]:
    """The first sentence the dealer hears, spoken the moment they pick up (no model round trip). Made while the phone rings.
    Returns ("", b"") when it cannot be made; the live model then opens the call itself."""
    from app import languages, voices
    try:
        if not config.HAS_SERVICE_ACCOUNT:
            return "", b""
        shop = await db.shop_info(order["shop_id"])
        gender = voices.BY_ID[shop["voice"]].gender
        gender = gender if gender in ("female", "male") else "female"
        lang = languages.base(languages.normalise(order["language"]))
        short = lang.split("-")[0]
        table = _OPENINGS.get(short)
        text = (table[gender] if table else _EN_OPENING).format(owner=shop["owner"] or "the shopkeeper", shop=shop["shop"])
        code = lang if table else "en-IN"
        from google.cloud import texttospeech_v1 as tts
        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_file(config.SERVICE_ACCOUNT_FILE)
        client = tts.TextToSpeechAsyncClient(credentials=creds)
        r = await asyncio.wait_for(client.synthesize_speech(
            input=tts.SynthesisInput(text=text),
            voice=tts.VoiceSelectionParams(language_code=code, name=languages.tts_voice(code, shop["voice"])),
            audio_config=tts.AudioConfig(audio_encoding=tts.AudioEncoding.LINEAR16, sample_rate_hertz=8000)), 15)
        return text, r.audio_content[44:]  # drop the WAV header: raw 16-bit mono PCM
    except Exception as e:
        logger.warning(f"Could not prepare the opening line: {e}")
        return "", b""


async def hangup_call(call_uuid: str | None) -> None:
    if not (call_uuid and config.PLIVO_AUTH_ID):
        return
    try:
        auth_ = aiohttp.BasicAuth(config.PLIVO_AUTH_ID, config.PLIVO_AUTH_TOKEN)
        async with _http() as http:
            await http.delete(f"{_plivo_base()}{call_uuid}/", auth=auth_)
    except Exception as e:
        logger.warning(f"Could not hang up call {call_uuid}: {e}")


async def _watchdog(order_id: int, call_uuid: str) -> None:
    """A call never runs forever: past the limit it is hung up and the owner is told."""
    await asyncio.sleep(config.DEALER_CALL_MAX_SECS + 45)
    order = await db.get_order(order_id)
    if order and order["status"] == "calling":
        await hangup_call(call_uuid)
        await _end(order_id, "failed", "The call took too long and was ended. Nothing was confirmed with the dealer.", {"outcome": "timeout"})


# ----------------------------------------------------------------------------- call progress (Plivo callbacks)
async def on_ring(order_id: int) -> None:
    order = await db.get_order(order_id)
    if order and order["status"] == "calling":
        _event(order, "ringing")


async def on_connected(order_id: int) -> None:
    _connected.add(order_id)
    order = await db.get_order(order_id)
    if order:
        _event(order, "connected")


async def on_hangup(order_id: int, call_status: str, cause: str) -> None:
    """Plivo says the call is over. If the dealer never picked up there is no audio session, so end it here."""
    if order_id in _connected:
        return  # the audio session ends the order itself, with the transcript
    status = (call_status or "").lower()
    why = {"busy": "The dealer's phone was busy.", "no-answer": "The dealer did not pick up.", "timeout": "The dealer did not pick up.",
           "cancel": "The call was cancelled before the dealer picked up.", "failed": "The call could not connect."}.get(
        status, f"The call ended without the dealer answering ({cause or status or 'unknown reason'}).")
    await _end(order_id, "no_answer", why + " The order was not made. You can try again.", {"outcome": "no_answer", "cause": cause or status})


# ----------------------------------------------------------------------------- finishing
async def _end(order_id: int, status: str, summary: str, result: dict | None = None, transcript: list | None = None) -> dict | None:
    order = await db.finish_order(order_id, status, summary, result, transcript)
    task = _watchdogs.pop(order_id, None)
    if task and task is not asyncio.current_task():
        task.cancel()
    _connected.discard(order_id)
    if order_id in _muted:
        _muted.discard(order_id)
        if order:
            b = bridge_for(order["shop_id"])
            b.dealer_calls_active = max(0, b.dealer_calls_active - 1)
    if not order:
        return None  # already finished by the other path
    bridge = bridge_for(order["shop_id"])
    _event(order, "ended")
    if bridge.speak:  # the owner's voice assistant tells them, if they are at the counter
        asyncio.create_task(bridge.speak(order))
    return order


async def _generate(prompt: str) -> str:
    """One short text answer from Gemini (Vertex with the service account, else the API key)."""
    from google import genai
    from google.oauth2 import service_account
    if config.HAS_SERVICE_ACCOUNT:
        creds = service_account.Credentials.from_service_account_file(
            config.SERVICE_ACCOUNT_FILE, scopes=["https://www.googleapis.com/auth/cloud-platform"])
        client = genai.Client(vertexai=True, project=config.GOOGLE_PROJECT_ID, location=config.VERTEX_LOCATION_TEXT, credentials=creds)
    else:
        client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])
    r = await asyncio.wait_for(client.aio.models.generate_content(model=config.GEMINI_TEXT_MODEL, contents=prompt), 25)
    return r.text or ""


OUTCOMES = ("confirmed", "partial", "declined", "unavailable", "callback_later")


async def derive_result(order: dict, transcript: list[dict]) -> dict:
    """The call ended without the assistant recording an outcome (it forgot `finish_call`, or the dealer hung up first).
    Work it out from what was said. Anything unclear is "no outcome", which is never shown as ordered."""
    items = ", ".join(f"{i['quantity']} {i['unit']} {i['item']}".replace("  ", " ") for i in order["items"])
    said = "\n".join(f"{t['role'].upper()}: {t['text']}" for t in transcript if t.get("text"))
    none = {"outcome": "no_answer_recorded", "notes": "The call ended before the dealer confirmed anything."}
    if not any(t["role"] == "dealer" for t in transcript):
        return none
    prompt = (f"A voice assistant phoned a dealer to order: {items}. Transcript:\n{said}\n\n"
              'Answer with JSON only: {"outcome": one of "confirmed" (the dealer clearly agreed to every item), "partial" (agreed to some), '
              '"declined" (refused), "unavailable" (nothing in stock), "callback_later" (no decision), '
              '"confirmed_items": string, "unavailable_items": string, "total_price": number or null, "delivery": string, '
              '"notes": string (advance asked, extra items the dealer tried to sell, callback)}. '
              'Use "confirmed" or "partial" only if the DEALER clearly said yes in the transcript. Use only facts from the transcript.')
    try:
        raw = (await _generate(prompt)).strip().strip("`")
        raw = raw[raw.index("{"): raw.rindex("}") + 1]
        data = json.loads(raw)
        if data.get("outcome") not in OUTCOMES:
            return none
        return {k: v for k, v in data.items() if v not in (None, "")}
    except Exception as e:
        logger.warning(f"Could not read the call outcome: {e}")
        return none


async def summarise(order: dict, transcript: list[dict], result: dict, owner_language: str) -> str:
    """A short, spoken-style summary for the owner of what the dealer said. Falls back to a plain one if the model fails."""
    from app import languages
    lang = languages.BY_PRIMARY[languages.normalise(owner_language)]
    items = ", ".join(f"{i['quantity']} {i['unit']} {i['item']}".replace("  ", " ") for i in order["items"])
    said = "\n".join(f"{t['role'].upper()}: {t['text']}" for t in transcript if t.get("text"))
    outcome = result.get("outcome") or "unknown"
    prompt = (
        f"You are DukaanDost, a voice assistant. You just phoned the dealer {order['dealer']} for the shopkeeper to order: {items}.\n"
        f"Call outcome recorded by the assistant: {outcome}. Details: {json.dumps({k: v for k, v in result.items() if k != 'outcome'}, ensure_ascii=False)}\n"
        f"Transcript of the call:\n{said}\n\n"
        f"Write what the shopkeeper should hear, in {lang.name}"
        f"{' (written in English letters, the way people text)' if languages.is_roman(owner_language) else ''}: 3 to 5 short spoken sentences, "
        "no lists, no markdown. Say clearly whether the order was confirmed, which items are confirmed or not available, the price, "
        "the delivery day or time, and anything the dealer asked for (advance payment, a callback) or tried to add. "
        "Use only facts from the call; if something was not said, say it was not said. Do not invent numbers.")
    try:
        text = (await _generate(prompt)).strip()
        if text:
            return text
    except Exception as e:
        logger.warning(f"Summary model failed: {e}")
    return _plain_summary(order, result, items)


def _plain_summary(order: dict, result: dict, items: str) -> str:
    outcome = result.get("outcome")
    if outcome in OUTCOME_STATUS:
        bits = [f"{order['dealer']} confirmed the order for {items}."]
        if result.get("unavailable_items"):
            bits.append(f"Not available: {result['unavailable_items']}.")
        if result.get("total_price"):
            bits.append(f"Total price: {result['total_price']} rupees.")
        if result.get("delivery"):
            bits.append(f"Delivery: {result['delivery']}.")
        return " ".join(bits)
    return f"{order['dealer']} did not confirm the order for {items}. " + (result.get("notes") or "Please call them yourself or try again.")


async def finalize(order_id: int, transcript: list[dict], result: dict | None, owner_language: str) -> None:
    """Called by the call's audio session when the conversation ends."""
    order = await db.get_order(order_id)
    if not order or order["status"] != "calling":
        return
    if not result:
        result = await derive_result(order, transcript)
    status = OUTCOME_STATUS.get(result.get("outcome"), "not_ordered")
    summary = await summarise(order, transcript, result, owner_language)
    await _end(order_id, status, summary, result, transcript)

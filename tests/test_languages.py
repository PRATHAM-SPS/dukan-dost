"""Languages, the reply-language router and the owner-photo flow. Throwaway database, no Google, no camera.

    python tests/test_languages.py
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
TEST_DB = "dukaandost_lang_test"
os.environ["DATABASE_URL"] = f"postgresql:///{TEST_DB}"
os.environ["PATH"] = "/opt/homebrew/opt/postgresql@17/bin" + os.pathsep + os.environ["PATH"]

import numpy as np  # noqa: E402

from app import config, db, faces, languages, lang_router, prompts, tools  # noqa: E402
from app import voices as voicelib  # noqa: E402
from app import wake  # noqa: E402
from app.camera import bridge  # noqa: E402
from pipecat.frames.frames import (  # noqa: E402
    LLMFullResponseEndFrame, LLMFullResponseStartFrame, LLMTextFrame, TTSUpdateSettingsFrame)
from pipecat.processors.frame_processor import FrameDirection  # noqa: E402
from pipecat.services.google.tts import GoogleTTSService  # noqa: E402

assert config.DATABASE_URL.endswith(TEST_DB)
failed = 0


def check(label, cond, detail=""):
    global failed
    print(("PASS " if cond else "FAIL ") + label + ("" if cond else f"  {detail}"))
    failed += 0 if cond else 1


def vec(seed):
    v = np.random.default_rng(seed).normal(size=128)
    return (v / np.linalg.norm(v)).astype(np.float32)


async def call(name, args):
    out = {}

    class P:
        function_name = name
        arguments = args

        async def result_callback(self, r):
            out.update(r)

    await next(t for t in tools.TOOLS if t.name == name).handler(P())
    return out


async def run_router(primary, chunks, voice="Charon"):
    """Feed one reply through the router; return (spoken text, [voice updates], published languages)."""
    r = lang_router.ReplyLanguageRouter(GoogleTTSService.Settings, primary, voice)
    pushed = []

    async def push(frame, direction=FrameDirection.DOWNSTREAM):
        pushed.append(frame)

    async def noop(*a, **k):
        return None
    r.push_frame = push
    r._FrameProcessor__started = True
    r.process_frame = lang_router.ReplyLanguageRouter.process_frame.__get__(r)
    import pipecat.processors.frame_processor as fp
    orig = fp.FrameProcessor.process_frame
    fp.FrameProcessor.process_frame = noop
    seen = []
    unsub = bridge.subscribe() if hasattr(bridge, "subscribe") else None
    try:
        await r.process_frame(LLMFullResponseStartFrame(), FrameDirection.DOWNSTREAM)
        for c in chunks:
            await r.process_frame(LLMTextFrame(c), FrameDirection.DOWNSTREAM)
        await r.process_frame(LLMFullResponseEndFrame(), FrameDirection.DOWNSTREAM)
    finally:
        fp.FrameProcessor.process_frame = orig
    text = "".join(f.text for f in pushed if isinstance(f, LLMTextFrame))
    voices = [f.delta.voice for f in pushed if isinstance(f, TTSUpdateSettingsFrame)]
    return text, voices


async def main():
    # --- language list
    codes = [l.code for l in languages.LANGUAGES]
    check("all Indian languages are -IN codes", all(c.endswith("-IN") for c in codes))
    check("11 languages", len(codes) == 11, str(codes))
    check("unknown code falls back to default", languages.normalise("fr-FR") == languages.DEFAULT)
    check("voice name", languages.tts_voice("ta-IN") == "ta-IN-Chirp3-HD-Charon")
    check("tag split", languages.split_tag("[ta-IN] vanakkam") == ("ta-IN", "vanakkam"))
    check("double bracket tag", languages.split_tag("[[mr-IN]] namaskar")[0] == "mr-IN")
    check("invalid tag ignored", languages.split_tag("[fr-FR] bonjour")[0] is None)
    check("no tag", languages.split_tag("hello")[0] is None)
    check("script detect Tamil", languages.detect_from_script("வணக்கம்", "hi-IN") == "ta-IN")
    check("script detect falls back to primary", languages.detect_from_script("hello", "te-IN") == "te-IN")
    p = prompts.build_system_prompt("ta-IN", tagged=True)
    check("prompt names primary + tag rule", "Tamil" in p and "square brackets" in p)
    check("untagged prompt has no tag rule", "square brackets" not in prompts.build_system_prompt("ta-IN"))

    check("roman primary kept", languages.normalise("ta-IN-roman") == "ta-IN-roman")
    check("roman of unsupported base falls back", languages.normalise("pa-IN-roman") == "pa-IN")
    check("roman uses the base voice", languages.tts_voice("hi-IN-roman") == "hi-IN-Chirp3-HD-Charon")
    names = [o["name"] for o in languages.public_list()]
    check("Hinglish and Tanglish offered", "Hinglish" in names and "Tanglish" in names, str(names))
    pr = prompts.build_system_prompt("ta-IN-roman", tagged=True)
    check("roman prompt asks for English letters", "English (Roman) letters" in pr and "Tanglish" in pr and "[hi-IN]" in pr)
    text, voices = await run_router("ta-IN-roman", ["[ta-IN] Vanakkam, epdi irukeenga?"])
    check("roman primary: no voice change, text kept", voices == [] and text == "Vanakkam, epdi irukeenga?", f"{text!r} {voices}")
    text, voices = await run_router("hi-IN-roman", ["Ramesh par udhaar hai"])
    check("untagged Latin text keeps roman primary's base voice", voices == [] , str(voices))

    # --- voices
    check("30 voices, unique Indian names", len(voicelib.VOICES) == 30 and len({v.name for v in voicelib.VOICES}) == 30)
    check("both genders", {v.gender for v in voicelib.VOICES} == {"female", "male"})
    check("unknown voice -> default", voicelib.normalise("Nope") == voicelib.DEFAULT and voicelib.normalise("Kore") == "Kore")
    check("voice in TTS name", languages.tts_voice("ta-IN", "Kore") == "ta-IN-Chirp3-HD-Kore")
    check("sample sentence for every language", all(l.code in voicelib.SAMPLES for l in languages.LANGUAGES))
    text, vs = await run_router("hi-IN", ["[ta-IN] வணக்கம்"], voice="Kore")
    check("router keeps the chosen voice when the language switches", vs == ["ta-IN-Chirp3-HD-Kore"], str(vs))

    # --- wake phrase chosen by the owner
    sp = wake.make_spec("hey", "Dost", "")
    check("Dost is known offline", sp.heard == ("dost",) and sp.phrase == "Hey Dost", str(sp))
    check("grammar has the phrase and decoys", "hey dost" in wake.grammar_for(sp) and "[unk]" in wake.grammar_for(sp))
    check("regex matches the custom phrase", wake.split_wake("hey dost ramesh ka hisaab", sp) == (True, "ramesh ka hisaab"))
    check("custom spec ignores Pant", wake.split_wake("hey pant", sp)[0] is False)
    check("default still wakes on Pant", wake.split_wake("Hey Pant, hello")[0] is True)
    check("unknown name explained", await _raises_value(lambda: wake.make_spec("hey", "Munim", "")))
    check("sounds-like rescues it", wake.make_spec("hello", "Munim", "mooney").heard == ("mooney",))
    check("non-English letters rejected", await _raises_value(lambda: wake.make_spec("hey", "पंत", "")))
    check("bad greeting rejected", await _raises_value(lambda: wake.make_spec("yo", "Dost", "")))
    check("sentence samples take the name", "Dost" in voicelib.SAMPLES["hi-IN"].format(name="Dost"))
    pr = prompts.build_system_prompt("hi-IN", name="Dost", phrase="Hey Dost")
    check("prompt uses the custom name", 'calls you "Dost"' in pr and "Hey Dost" in pr and "Pant" not in pr)

    # --- router
    text, voices = await run_router("hi-IN", ["[ta-", "IN] வணக்கம் ", "sir"])
    check("router strips tag, speaks rest", text == "வணக்கம் sir", repr(text))
    check("router switches voice to Tamil", voices == ["ta-IN-Chirp3-HD-Charon"], str(voices))
    text, voices = await run_router("hi-IN", ["Namaste ", "ji"])
    check("no tag, Latin text -> stays primary, no switch", text == "Namaste ji" and voices == [], f"{text!r} {voices}")
    text, voices = await run_router("hi-IN", ["[en-IN] Hello there"])
    check("tag in one chunk", text == "Hello there" and voices == ["en-IN-Chirp3-HD-Charon"], f"{text!r} {voices}")
    text, voices = await run_router("hi-IN", ["[hi-IN]"])
    check("tag-only reply is fine", text == "" and voices == [])

    # --- DB: primary language and owner photo
    await db.apply_schema(seed=True)
    await db.init_pool()
    check("seed language 'mr' normalised", (await db.shop_info(config.SHOP_ID))["language"] == "mr-IN")
    await db.set_primary_language(config.SHOP_ID, "ta-IN")
    check("language saved", (await db.shop_info(config.SHOP_ID))["language"] == "ta-IN")
    await db.set_primary_language(config.SHOP_ID, "hi-IN-roman")
    check("Hinglish saved", (await db.shop_info(config.SHOP_ID))["language"] == "hi-IN-roman")
    await db.set_primary_language(config.SHOP_ID, "ta-IN")
    info = await db.update_shop_settings(config.SHOP_ID, name="  Sharma Store ", owner="Ravi", voice="Kore")
    check("shop settings saved", info["shop"] == "Sharma Store" and info["owner"] == "Ravi" and info["voice"] == "Kore" and info["language"] == "ta-IN", str(info))
    check("empty name rejected", await _raises(db.update_shop_settings(config.SHOP_ID, name="  ")))
    check("unknown voice rejected", await _raises(db.update_shop_settings(config.SHOP_ID, voice="Nope")))
    w = await db.update_shop_settings(config.SHOP_ID, wake_prefix="hello", wake_name="Dost", wake_sounds="")
    check("wake phrase saved", w["wake"] == {"prefix": "hello", "name": "Dost", "sounds": ""}, str(w["wake"]))
    check("unusable wake name rejected, old kept", await _raises(db.update_shop_settings(config.SHOP_ID, wake_name="Munim"))
          and (await db.shop_info(config.SHOP_ID))["wake"]["name"] == "Dost")
    check("bad language rejected", await _raises(db.set_primary_language(config.SHOP_ID, "xx-YY")))
    check("owner starts without photo", not (await db.shop_info(config.SHOP_ID))["owner_has_photo"])

    # --- owner recognised, never a customer
    owner_vec = vec(5)
    await db.enroll_owner_face(config.SHOP_ID, faces.to_bytes(owner_vec), b"thumb")
    check("owner photo stored", (await db.shop_info(config.SHOP_ID))["owner_has_photo"] and await db.owner_photo(config.SHOP_ID) == b"thumb")

    async def fake_snap(*a, **k):
        return b"x"
    bridge.request_snapshot = fake_snap
    cur = {"v": owner_vec}
    faces.analyze_all = lambda _j: [faces.FaceResult(v, b"t", len(cur["vs"])) for v in cur["vs"]]
    cur["vs"] = [owner_vec]
    r = await call("see_customer_face", {})
    check("owner is recognised as owner", r.get("is_owner") and r.get("known_customer") is False, str(r))
    r2 = await call("save_customer_face", {"customer_name": "Owner Self", "phone": "9876543210", "consent_confirmed": True})
    check("owner cannot be enrolled as customer", "error" in r2 or not r2.get("saved"), str(r2))
    # owner (larger, closer) AND a stranger in the same frame -> the stranger is who we look at
    cur["vs"] = [owner_vec, vec(77)]
    r = await call("see_customer_face", {})
    check("owner + stranger in frame: looks at the stranger", r.get("known_customer") is False and not r.get("is_owner"), str(r))
    check("note says the shopkeeper is also in view", "also in view" in r.get("note", ""), str(r))
    r = await call("save_owner_face", {})
    check("cannot save owner photo with two faces in frame", "error" in r or not r.get("saved"), str(r))
    # owner + a saved customer -> the customer
    await db.enroll_face(config.SHOP_ID, "Raju Patil", "9876500000", faces.to_bytes(vec(88)), b"t", 0, None)
    cur["vs"] = [owner_vec, vec(88)]
    r = await call("see_customer_face", {})
    check("owner + known customer: reports the customer", r.get("known_customer") and r.get("name", r.get("customer")) , str(r)[:200])
    cur["vs"] = [vec(77)]
    r = await call("see_customer_face", {})
    check("stranger is still a new face", r.get("known_customer") is False and not r.get("is_owner"), str(r))
    r = await call("save_owner_face", {})
    check("owner can add a second photo", r.get("saved") and r.get("photos_saved") == 2, str(r))
    await db.forget_owner_face(config.SHOP_ID)
    check("owner photo removed", not (await db.shop_info(config.SHOP_ID))["owner_has_photo"] and await db.owner_gallery(config.SHOP_ID) == [])
    await db.close_pool()


async def _raises_value(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


async def _raises(coro):
    try:
        await coro
    except Exception:
        return True
    return False


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


if __name__ == "__main__":
    sh("dropdb", "--if-exists", TEST_DB)
    r = sh("createdb", TEST_DB)
    if r.returncode:
        sys.exit(f"Could not create test database: {r.stderr}")
    try:
        asyncio.run(main())
    finally:
        sh("dropdb", "--if-exists", TEST_DB)
    print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
    sys.exit(1 if failed else 0)

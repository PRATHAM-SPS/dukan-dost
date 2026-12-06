"""Runtime configuration, read from environment variables (and a local .env file)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load only this project's .env. Without an explicit path, python-dotenv walks up parent
# folders and can pick up an unrelated .env (for example one in the home directory).
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)  # real environment variables win

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql:///dukaandost")
SHOP_ID = int(os.getenv("SHOP_ID", "1"))

# "live"     -> Gemini Live (speech-to-speech), the Premium mode.
# "economy"  -> Google STT + Gemini text model + Google TTS, the Economy mode.
VOICE_MODE = os.getenv("VOICE_MODE", "live").lower()

# Economy mode settings. Chirp 3 HD voices exist per locale, e.g. hi-IN-Chirp3-HD-Charon.
GEMINI_TEXT_MODEL = os.getenv("GEMINI_TEXT_MODEL", "gemini-3.5-flash")  # 3.8-flash stalled for 10 to 60 s on this project
GEMINI_THINKING = os.getenv("GEMINI_THINKING", "low")  # low | medium | high (3.x models; "minimal" is not accepted)
STT_LANGUAGES = [c.strip() for c in os.getenv("STT_LANGUAGES", "hi-IN,mr-IN,en-IN").split(",") if c.strip()]
TTS_LANGUAGE = os.getenv("TTS_LANGUAGE", "hi-IN")
TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-Chirp3-HD-Charon")
GOOGLE_STT_LOCATION = os.getenv("GOOGLE_STT_LOCATION", "us")  # Chirp 3 (auto language detection) runs in "us"

# Gemini Live voice name (Puck, Charon, Kore, Fenrir, Aoede).
LIVE_VOICE = os.getenv("LIVE_VOICE", "Aoede")

# --- Google credentials -----------------------------------------------------------------
# One service-account file is used for the Gemini models (via Vertex AI), Speech-to-Text and
# Text-to-Speech. If the file is missing, the bot falls back to GOOGLE_API_KEY (Gemini API).
_ROOT = Path(__file__).resolve().parent.parent
_sa = Path(os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "credentials/google-service-account.json")).expanduser()
SERVICE_ACCOUNT_FILE = str(_sa if _sa.is_absolute() else _ROOT / _sa)
HAS_SERVICE_ACCOUNT = os.path.isfile(SERVICE_ACCOUNT_FILE)

GOOGLE_PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT_ID", "")
if HAS_SERVICE_ACCOUNT:
    import json as _json

    with open(SERVICE_ACCOUNT_FILE, encoding="utf-8") as _f:
        GOOGLE_PROJECT_ID = GOOGLE_PROJECT_ID or _json.load(_f).get("project_id", "")
    # Make every Google client library pick up the same credentials.
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = SERVICE_ACCOUNT_FILE

# Vertex AI locations. Gemini 3 text models are served from "global"; Gemini Live from specific regions.
VERTEX_LOCATION_TEXT = os.getenv("VERTEX_LOCATION_TEXT", "global")
VERTEX_LOCATION_LIVE = os.getenv("VERTEX_LOCATION_LIVE", "us-central1")


# --- always-on counter: the bot sleeps until it hears the wake phrase "Hey Pant"
WAKE_NAMES = [n.strip().lower() for n in os.getenv(
    "WAKE_NAMES", "pant,pants,punt,panth,pent,paint,पंत,पन्त,पैंट,पेंट,पन्थ").split(",") if n.strip()]
WAKE_DISPLAY = os.getenv("WAKE_DISPLAY", "Hey Pant")
SLEEP_AFTER_SECS = float(os.getenv("SLEEP_AFTER_SECS", "25"))  # silence after which it goes back to sleep

# --- hosting
# STUN/TURN for WebRTC when the server is not on the same machine as the browser, e.g.
# ICE_SERVERS='[{"urls":"stun:stun.l.google.com:19302"}]' (add a TURN entry with username/credential if needed)
import json as _json  # noqa: E402

ICE_SERVERS = _json.loads(os.getenv("ICE_SERVERS", "[]") or "[]")
ACCESS_CODE = os.getenv("ACCESS_CODE", "")  # if set, the whole site asks for it (user name: anything)
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# "local": the wake phrase is detected on this machine (Vosk), so nothing goes to Google while asleep.
# "google": after the local detector fires, Google Speech-to-Text double-checks that clip (fewer false wakes, costs a few seconds of STT per trigger).
WAKE_CONFIRM = os.getenv("WAKE_CONFIRM", "local")


# --- calling dealers (Plivo). Without these the owner can still add dealers and start an order, but no call is placed.
PLIVO_AUTH_ID = os.getenv("PLIVO_AUTH_ID", "")
PLIVO_AUTH_TOKEN = os.getenv("PLIVO_AUTH_TOKEN", "")
PLIVO_PHONE_NUMBER = os.getenv("PLIVO_PHONE_NUMBER", "")  # the Plivo number calls come from, with country code
# Public https address of this server, e.g. an ngrok URL. Plivo fetches its call instructions and opens the audio
# websocket there, so it must be reachable from the internet (localhost does not work).
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
# The code the owner must say before the assistant calls a dealer. Hardcoded for now; replace with a code sent by SMS/WhatsApp.
DEALER_ORDER_OTP = os.getenv("DEALER_ORDER_OTP", "1976")
DEALER_CALL_MAX_SECS = int(os.getenv("DEALER_CALL_MAX_SECS", "240"))  # a dealer call never runs longer than this


def calling_missing() -> list[str]:
    """What is still needed before dealer calls can be placed."""
    return [k for k, v in (("PLIVO_AUTH_ID", PLIVO_AUTH_ID), ("PLIVO_AUTH_TOKEN", PLIVO_AUTH_TOKEN),
                           ("PLIVO_PHONE_NUMBER", PLIVO_PHONE_NUMBER), ("PUBLIC_BASE_URL", PUBLIC_BASE_URL)) if not v]

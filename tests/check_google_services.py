"""Checks that the service account can reach Vertex Gemini, Text-to-Speech, Speech-to-Text and Gemini Live.

    .venv/bin/python tests/check_google_services.py

Sends only tiny test inputs. Needs the APIs enabled in the Google Cloud project.
"""
import sys, os, asyncio, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import config
from google.oauth2 import service_account
SC = ["https://www.googleapis.com/auth/cloud-platform"]
creds = service_account.Credentials.from_service_account_file(config.SERVICE_ACCOUNT_FILE, scopes=SC)
pid = config.GOOGLE_PROJECT_ID
def err(e): return f"{type(e).__name__}: {str(e)[:350]}"
audio = None

print("== 1. Vertex Gemini text:", config.GEMINI_TEXT_MODEL, "@", config.VERTEX_LOCATION_TEXT)
from google import genai
for model in (config.GEMINI_TEXT_MODEL, "gemini-2.5-flash"):
    try:
        c = genai.Client(vertexai=True, project=pid, location=config.VERTEX_LOCATION_TEXT, credentials=creds)
        r = c.models.generate_content(model=model, contents="Reply with exactly one word: namaste")
        print("   OK", model, "->", (r.text or "").strip()[:40]); break
    except Exception as e:
        print("   FAIL", model, err(e))

print("== 2. Text-to-Speech:", config.TTS_VOICE)
try:
    from google.cloud import texttospeech as tts
    tc = tts.TextToSpeechClient(credentials=creds)
    resp = tc.synthesize_speech(
        input=tts.SynthesisInput(text="नमस्ते, आज का हिसाब बताइए।"),
        voice=tts.VoiceSelectionParams(language_code=config.TTS_LANGUAGE, name=config.TTS_VOICE),
        audio_config=tts.AudioConfig(audio_encoding=tts.AudioEncoding.LINEAR16, sample_rate_hertz=24000))
    audio = resp.audio_content
    print("   OK bytes:", len(audio))
except Exception as e:
    print("   FAIL", err(e))

print("== 3. Speech-to-Text (transcribing the TTS clip)")
try:
    from google.cloud.speech_v2 import SpeechClient
    from google.cloud.speech_v2.types import cloud_speech
    if audio is None: raise RuntimeError("no audio from step 2")
    sc = SpeechClient(credentials=creds)
    req = cloud_speech.RecognizeRequest(
        recognizer=f"projects/{pid}/locations/global/recognizers/_",
        config=cloud_speech.RecognitionConfig(
            auto_decoding_config=cloud_speech.AutoDetectDecodingConfig(),
            language_codes=["hi-IN"], model="latest_long"),
        content=audio)
    out = sc.recognize(request=req)
    text = " ".join(r.alternatives[0].transcript for r in out.results if r.alternatives)
    print("   OK transcript:", text)
except Exception as e:
    print("   FAIL", err(e))

print("== 4. Gemini Live on Vertex @", config.VERTEX_LOCATION_LIVE)
async def live():
    model = "google/gemini-3.8-live"  # the default Pipecat uses for Gemini Live on Vertex AI
    print("   default model:", model)
    from google.genai import types
    c = genai.Client(vertexai=True, project=pid, location=config.VERTEX_LOCATION_LIVE, credentials=creds)
    cfg = types.LiveConnectConfig(response_modalities=["AUDIO"])
    async with c.aio.live.connect(model=model, config=cfg) as s:
        await s.send_client_content(turns=types.Content(role="user", parts=[types.Part(text="Say hello in one short sentence.")]), turn_complete=True)
        got = 0
        async def rx():
            nonlocal got
            async for m in s.receive():
                if m.data: got += len(m.data)
                if m.server_content and m.server_content.turn_complete: break
        await asyncio.wait_for(rx(), 25)
        print("   OK audio bytes received:", got)
try:
    asyncio.run(live())
except Exception as e:
    print("   FAIL", err(e))

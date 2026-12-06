"""Wake word gate: the bot ignores the room until the shopkeeper says "Hey Pant".

While asleep, audio never reaches the voice model. We cut the microphone stream into utterances with a
local voice-activity detector and send ONLY those short clips to Google Speech-to-Text to look for the
wake phrase. When it is heard the gate opens and audio flows to the agent as usual. It closes again after
a spell of silence, or when the agent calls end_conversation.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from threading import Lock

from loguru import logger

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams, VADState
from pipecat.frames.frames import BotStartedSpeakingFrame, BotStoppedSpeakingFrame, InputAudioRawFrame, StartFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

from app import config
from app.camera import bridge as default_bridge

PREFIX = r"(?:hey|hay|hai|hei|he|ae|a|ok|okay|hello|hi|हे|हेय|हेई|हाय|ऐ|ए|हैलो|हेलो)"
MIN_CLIP_SECS, MAX_CLIP_SECS, PREROLL_SECS = 0.5, 12.0, 0.4

VOSK_DIR = Path(__file__).resolve().parent.parent / "models" / "vosk" / "vosk-model-small-en-in-0.4"
VOSK_URL = "https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip"

# ---------------------------------------------------------------- the wake phrase (chosen by the owner)
# greeting word -> how the offline recogniser may hear it
PREFIXES = {"hey": ("hey", "hay"), "hello": ("hello",), "hi": ("hi",), "ok": ("ok", "okay"), "namaste": ("namaste",)}
DEFAULT_PREFIX, DEFAULT_NAME, DEFAULT_SOUNDS = "hey", "Pant", "paint, punt, point"


@dataclass(frozen=True)
class WakeSpec:
    prefix: str  # key of PREFIXES
    name: str  # as shown, e.g. "Pant"
    words: tuple[str, ...]  # lowercase spellings the recogniser may produce for the name (name first)
    heard: tuple[str, ...]  # the subset of `words` the offline model actually knows
    extra: tuple[str, ...] = ()  # more spellings accepted when matching Google's text (Devanagari for Pant)

    @property
    def phrase(self) -> str:
        return f"{self.prefix.capitalize()} {self.name}"


_vosk_model = None
_vosk_lock = Lock()


def _model():
    global _vosk_model
    import vosk

    with _vosk_lock:
        if _vosk_model is None:
            if not VOSK_DIR.exists():
                raise RuntimeError(f"Wake-word model missing. Run: python -m app.wake --download  ({VOSK_DIR})")
            vosk.SetLogLevel(-1)
            _vosk_model = vosk.Model(str(VOSK_DIR))
        return _vosk_model


def in_vocab(word: str) -> bool:
    try:
        return _model().vosk_model_find_word(word) > 0
    except RuntimeError:
        return True  # model not installed (tests, first run): accept, detection will report the real problem


def make_spec(prefix: str = DEFAULT_PREFIX, name: str = DEFAULT_NAME, sounds: str = DEFAULT_SOUNDS) -> WakeSpec:
    """Validate what the owner typed and build the wake phrase. Raises ValueError with a message to show them."""
    prefix = (prefix or DEFAULT_PREFIX).strip().lower()
    if prefix not in PREFIXES:
        raise ValueError(f"The greeting must be one of: {', '.join(PREFIXES)}.")
    name = re.sub(r"\s+", " ", (name or "").strip())
    if not re.fullmatch(r"[A-Za-z]{2,20}", name):
        raise ValueError("Write the name in English letters, one word of 2 to 20 letters (for example Dost, Raju, Munim).")
    extras = [w for w in re.split(r"[,\s]+", (sounds or "").lower()) if w]
    if any(not re.fullmatch(r"[a-z]{2,20}", w) for w in extras) or len(extras) > 6:
        raise ValueError("'Also sounds like' takes up to 6 words in English letters, separated by commas.")
    words = tuple(dict.fromkeys([name.lower(), *extras]))
    heard = tuple(w for w in words if in_vocab(w))
    if not heard:
        raise ValueError(
            f"The offline listener does not know the word '{name}'. Add how an English speaker would spell its sound "
            f"in 'Also sounds like' (for example Munim: mooney, moony; Bhai: buy, by), or choose another name.")
    extra = tuple(config.WAKE_NAMES) if name.lower() == DEFAULT_NAME.lower() else ()
    return WakeSpec(prefix, name, words, heard, extra)


DEFAULT_SPEC = make_spec()

# Vosk is told the only things it may hear are the wake phrase and look-alikes ("decoys"), so ordinary speech is
# matched to a decoy or [unk] instead of being forced into the wake phrase.
_GENERIC_DECOYS = ["hey", "pen", "paper", "pan", "pants", "paid", "pay", "pending", "painter", "hen", "hand", "pound",
                   "pin", "pine", "bent", "ant", "band", "happy", "hey you", "hey there", "hey man", "[unk]"]
_ALPHABET = "abcdefghijklmnopqrstuvwxyz"


def _neighbours(word: str, limit: int = 20) -> list[str]:
    """Real words one letter away from the name ("pant" -> "pan", "pent", "punt"): they sound like it, so the
    recogniser should be allowed to pick them instead of forcing the name."""
    out: list[str] = []
    cands = {word[:i] + word[i + 1:] for i in range(len(word))}
    cands |= {word[:i] + c + word[i + 1:] for i in range(len(word)) for c in _ALPHABET}
    cands |= {word[:i] + c + word[i:] for i in range(len(word) + 1) for c in _ALPHABET}
    for c in sorted(cands):
        if len(c) >= 2 and c != word and in_vocab(c):
            out.append(c)
    return out[:limit]


@lru_cache(maxsize=16)
def grammar_for(spec: WakeSpec) -> str:
    heys = PREFIXES[spec.prefix]
    phrases = [f"{h} {w}" for h in heys for w in spec.heard]
    decoys = [d for d in _GENERIC_DECOYS if d not in spec.heard and d not in phrases]
    for w in spec.heard:
        decoys += [d for d in _neighbours(w) if d not in spec.heard and d not in decoys]
    decoys += [h for h in heys if h not in decoys]  # the greeting alone is not a wake
    return json.dumps(list(dict.fromkeys(phrases + decoys)))


def local_words(pcm: bytes, rate: int, spec: WakeSpec) -> list[dict]:
    import vosk

    rec = vosk.KaldiRecognizer(_model(), rate, grammar_for(spec))
    rec.SetWords(True)
    step = 3200
    for i in range(0, len(pcm), step):
        rec.AcceptWaveform(pcm[i:i + step])
    return json.loads(rec.FinalResult()).get("result", [])


def local_detect(pcm: bytes, rate: int = 16000, spec: WakeSpec = DEFAULT_SPEC) -> tuple[bool, float]:
    """(heard the wake phrase?, seconds of audio left after it). Runs fully offline."""
    words = local_words(pcm, rate, spec)
    total = len(pcm) / 2 / rate
    heys, names = set(PREFIXES[spec.prefix]), set(spec.heard)
    for a, b in zip(words, words[1:]):  # whole words only: greeting directly followed by the name
        # "Hey Pant" is two words said together at the start of a sentence: not "arre ... (long gap) ... pankha".
        if a["word"] in heys and b["word"] in names and b["start"] - a["end"] <= 0.45 and a["start"] <= 1.3:
            return True, max(0.0, total - b["end"])
    return False, 0.0


@lru_cache(maxsize=16)
def _regexes(spec: WakeSpec):
    names = "|".join(re.escape(n) for n in dict.fromkeys([*spec.words, *spec.extra]))
    return (re.compile(rf"(?<!\w){PREFIX}[\s,.!-]*(?:{names})(?!\w)", re.IGNORECASE),
            re.compile(rf"^\W*(?:{names})\W*$", re.IGNORECASE))  # the whole clip is just the name


_DEVA = {"ह": "h", "प": "p", "न": "n", "त": "t", "ट": "t", "थ": "th", "ठ": "th", "ं": "n", "ँ": "n", "्": "", "ा": "a",
         "ि": "i", "ी": "i", "े": "e", "ै": "ai", "ु": "u", "ू": "u", "ो": "o", "ौ": "au", "ए": "e", "ऐ": "ai",
         "अ": "a", "आ": "a", "य": "y", "ई": "i", "इ": "i", "ड": "d", "द": "d", "ध": "dh"}
# "hey pant" as heard by a speech recogniser: hey / hay / hai / happn / hepan / he pan / हैपन / हे पंत ...
_SOUNDS_LIKE = re.compile(r"h(?:a|e|i|o|y)+y?p+(?:a|e|i|u|o)*n(?:t|th|d)?h?")
_NOT_WAKE = {"happen", "happens", "happening", "happened", "hapen"}


def _roman(token: str) -> str:
    return "".join(_DEVA.get(ch, ch) for ch in token.lower() if ch.isalpha() or ch in _DEVA)


def split_wake(text: str, spec: WakeSpec = DEFAULT_SPEC) -> tuple[bool, str]:
    """(heard the wake phrase at the start of the clip?, whatever was said after it)."""
    text = text.strip()
    wake_re, bare_re = _regexes(spec)
    m = wake_re.search(text)
    if m:
        return True, text[m.end():].strip(" ,.!-")
    if bare_re.match(text):
        return True, ""
    if spec != DEFAULT_SPEC:  # the sound-alike patterns below are written for "Hey Pant" only
        return False, text
    tokens = text.split()
    for k in (1, 2):  # "happn" (one token) or "he pan" (two tokens)
        if len(tokens) < k:
            break
        joined = "".join(_roman(t) for t in tokens[:k])
        if joined not in _NOT_WAKE and _SOUNDS_LIKE.fullmatch(joined):
            return True, " ".join(tokens[k:])
    return False, text


class WakeGate(FrameProcessor):
    def __init__(self, *, ack_callback, credentials=None, project_id=None, session_id=None,
                 spec: WakeSpec = DEFAULT_SPEC, bridge=None, **kwargs):
        super().__init__(**kwargs)
        self.bridge = bridge or default_bridge  # the shop's own event bridge
        self.spec = spec  # the wake phrase this shop chose
        self.session_id = session_id
        self._ack = ack_callback  # async: make the agent say "Ji, boliye"
        self._vad = SileroVADAnalyzer(params=VADParams(stop_secs=0.5))  # bridge the pause in "Hey Pant, ..."
        self._awake = False
        self._bot_speaking = False
        self._last_activity = time.monotonic()
        self._rate = 16000
        self._preroll: deque = deque()
        self._clip: list[InputAudioRawFrame] = []
        self._in_speech = False
        self._clip_started = 0.0
        self._watcher: asyncio.Task | None = None
        self._creds, self._project = credentials, project_id
        self._stt = None
        self.on_state = None  # optional hook for tests

    async def cleanup(self):
        await super().cleanup()
        if self._watcher:
            await self.cancel_task(self._watcher)
            self._watcher = None
        if self.bridge.gate is self:
            self.bridge.gate = None

    # ------------------------------------------------------------------ frames
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, StartFrame):
            self._rate = getattr(frame, "audio_in_sample_rate", 16000)
            self._vad.set_sample_rate(self._rate)
            self._watcher = self.create_task(self._watch())
            await self.push_frame(frame, direction)
        elif isinstance(frame, InputAudioRawFrame):
            state = await self._vad.analyze_audio(frame.audio)
            speaking = state in (VADState.STARTING, VADState.SPEAKING)
            if self._awake:
                if speaking:
                    self._last_activity = time.monotonic()
                await self.push_frame(frame, direction)
            else:
                await self._listen_for_wake(frame, state)
        elif isinstance(frame, BotStartedSpeakingFrame):
            self._bot_speaking = True
            await self.push_frame(frame, direction)
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._bot_speaking = False
            self._last_activity = time.monotonic()
            await self.push_frame(frame, direction)
            if self.bridge.sleep_requested and self._awake:
                await self._sleep("asked to stop")
        else:
            await self.push_frame(frame, direction)

    # ------------------------------------------------------------------ asleep: find "Hey Pant"
    async def _listen_for_wake(self, frame: InputAudioRawFrame, state: VADState) -> None:
        max_pre = int(PREROLL_SECS * 1000 / 20)
        if state in (VADState.STARTING, VADState.SPEAKING, VADState.STOPPING):
            if not self._in_speech:
                self._in_speech, self._clip_started = True, time.monotonic()
                self._clip = list(self._preroll)
            self._clip.append(frame)
            if time.monotonic() - self._clip_started > MAX_CLIP_SECS:
                await self._finish_clip()
        else:
            if self._in_speech:
                await self._finish_clip()
            self._preroll.append(frame)
            while len(self._preroll) > max_pre:
                self._preroll.popleft()

    async def _finish_clip(self) -> None:
        clip, self._clip, self._in_speech = self._clip, [], False
        secs = sum(len(f.audio) for f in clip) / 2 / self._rate
        if secs < MIN_CLIP_SECS:
            return
        self.create_task(self._check_clip(clip))

    async def _check_clip(self, clip: list[InputAudioRawFrame]) -> None:
        pcm = b"".join(f.audio for f in clip)
        try:
            heard, tail_secs = await asyncio.to_thread(local_detect, pcm, self._rate, self.spec)
        except Exception as e:
            logger.warning(f"Wake-word check failed: {e}")
            return
        if not heard or self._awake:
            return  # ordinary talk in the room: dropped here, nothing leaves this machine
        has_command = tail_secs > 0.8  # speech continues after "Hey Pant"
        logger.info(f"standby: local detector heard the wake phrase (command after it: {has_command})")
        if config.WAKE_CONFIRM == "google":
            try:
                text = await asyncio.to_thread(self._transcribe, pcm)
            except Exception as e:
                logger.warning(f"Google wake confirmation failed, trusting the local detector: {e}")
            else:
                confirmed = False
                for guess in text.split(" | "):
                    ok, rest = split_wake(guess, self.spec)
                    if ok:
                        confirmed, has_command = True, len(rest.split()) >= 2
                        break
                logger.info(f"standby: Google heard {text!r} -> confirmed={confirmed}")
                if not confirmed:
                    return
        await self._wake()
        if has_command:
            # "Hey Pant, dekho isper kitna udhaar hai": let the agent hear the whole clip now.
            for f in clip:
                await self.push_frame(f)
        else:
            await self._ack()

    def _transcribe(self, pcm: bytes) -> str:
        from google.cloud.speech_v2 import SpeechClient
        from google.cloud.speech_v2.types import cloud_speech

        if self._stt is None:
            from google.oauth2 import service_account
            creds = service_account.Credentials.from_service_account_file(self._creds) if self._creds else None
            self._stt = SpeechClient(credentials=creds)
        phrase = cloud_speech.PhraseSet.Phrase
        adaptation = cloud_speech.SpeechAdaptation(phrase_sets=[
            cloud_speech.SpeechAdaptation.AdaptationPhraseSet(inline_phrase_set=cloud_speech.PhraseSet(phrases=[
                phrase(value=self.spec.phrase, boost=10)] + ([phrase(value="हे पंत", boost=10)] if self.spec == DEFAULT_SPEC else [])))])
        req = cloud_speech.RecognizeRequest(
            recognizer=f"projects/{self._project}/locations/global/recognizers/_",
            config=cloud_speech.RecognitionConfig(
                explicit_decoding_config=cloud_speech.ExplicitDecodingConfig(
                    encoding=cloud_speech.ExplicitDecodingConfig.AudioEncoding.LINEAR16,
                    sample_rate_hertz=self._rate, audio_channel_count=1),
                language_codes=["hi-IN", "en-IN"], model="latest_short", adaptation=adaptation,
                features=cloud_speech.RecognitionFeatures(max_alternatives=3)),
            content=pcm)
        out = self._stt.recognize(request=req)
        # Best guess first, then the runner-up guesses: "Hey Pant" is easy to mishear as "open" or "hepan".
        guesses = [" ".join(r.alternatives[i].transcript for r in out.results if len(r.alternatives) > i) for i in range(3)]
        return " | ".join(g for g in guesses if g)

    # ------------------------------------------------------------------ state changes
    async def force_wake(self) -> None:
        """The on-screen 'Wake now' button."""
        if not self._awake:
            await self._wake()
            await self._ack()

    async def _wake(self) -> None:
        self._awake, self._last_activity = True, time.monotonic()
        self.bridge.sleep_requested = False
        self.bridge.publish({"type": "wake", "state": "awake", "session": self.session_id})
        logger.info("Woken up")

    async def _sleep(self, why: str) -> None:
        self._awake = False
        self.bridge.sleep_requested = False
        self._preroll.clear()
        self.bridge.publish({"type": "wake", "state": "asleep", "session": self.session_id})
        logger.info(f"Back to sleep ({why})")

    async def _watch(self) -> None:
        while True:
            await asyncio.sleep(1)
            if self.bridge.dealer_calls_active:
                self._last_activity = time.monotonic()  # on the phone to a dealer: the counter is busy, not idle
                continue
            if (self._awake and not self._bot_speaking
                    and time.monotonic() - self._last_activity > config.SLEEP_AFTER_SECS):
                await self._sleep("quiet for a while")


if __name__ == "__main__":
    import io
    import sys
    import urllib.request
    import zipfile

    if "--download" in sys.argv and not VOSK_DIR.exists():
        VOSK_DIR.parent.mkdir(parents=True, exist_ok=True)
        print("downloading", VOSK_URL)
        with urllib.request.urlopen(VOSK_URL) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(VOSK_DIR.parent)

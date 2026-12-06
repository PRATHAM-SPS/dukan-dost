"""Indian languages the assistant can speak, checked against Google's services (see notes per entry).

Premium (Gemini Live) understands and answers in all of these by itself. Economy mode uses Chirp 3 speech
recognition with automatic language detection, and switches the Chirp 3 HD text-to-speech voice for every reply.
Odia, Assamese, Nepali and other Indian languages are not here because Google has no speech voice for them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Lang:
    code: str  # BCP-47, e.g. "hi-IN"
    name: str
    native: str
    script: tuple[int, int] | None  # Unicode block of its script (None = Latin)
    beta: str = ""  # non-empty = works but with a caveat, shown in the UI


LANGUAGES: list[Lang] = [
    Lang("hi-IN", "Hindi", "हिन्दी", (0x900, 0x97F)),
    Lang("en-IN", "English (India)", "English", None),
    Lang("mr-IN", "Marathi", "मराठी", (0x900, 0x97F)),
    Lang("ta-IN", "Tamil", "தமிழ்", (0xB80, 0xBFF)),
    Lang("te-IN", "Telugu", "తెలుగు", (0xC00, 0xC7F)),
    Lang("bn-IN", "Bengali", "বাংলা", (0x980, 0x9FF)),
    Lang("gu-IN", "Gujarati", "ગુજરાતી", (0xA80, 0xAFF)),
    Lang("kn-IN", "Kannada", "ಕನ್ನಡ", (0xC80, 0xCFF)),
    Lang("ml-IN", "Malayalam", "മലയാളം", (0xD00, 0xD7F)),
    Lang("pa-IN", "Punjabi", "ਪੰਜਾਬੀ", (0xA00, 0xA7F),
         beta="Speech recognition writes Punjabi in Hindi script; replies can come back in Hindi. Understandable but not perfect."),
    Lang("ur-IN", "Urdu", "اردو", (0x600, 0x6FF),
         beta="Understood as spoken Hindustani and usually answered in Hindi."),
]
BY_CODE = {l.code: l for l in LANGUAGES}

# "Hinglish" style options: the same language and the same voice, but replies are written in English letters.
# Only offered as the primary language; the voices read romanised text as clearly as native script (checked by
# transcribing it back with Chirp 3: similarity 0.67-0.79 for both).
ROMAN_NAMES = {"hi-IN": "Hinglish", "mr-IN": "Marathlish", "ta-IN": "Tanglish", "te-IN": "Tenglish",
               "bn-IN": "Banglish", "gu-IN": "Gujlish", "kn-IN": "Kanglish", "ml-IN": "Manglish"}
ROMAN_SUFFIX = "-roman"
PRIMARY_OPTIONS = LANGUAGES + [
    Lang(f"{code}{ROMAN_SUFFIX}", name, f"{BY_CODE[code].name} in English letters", None) for code, name in ROMAN_NAMES.items()]
BY_PRIMARY = {l.code: l for l in PRIMARY_OPTIONS}
DEFAULT = "hi-IN"


def base(code: str) -> str:
    """'ta-IN-roman' -> 'ta-IN' (the language the speech services know about)."""
    return code[:5]


def is_roman(code: str) -> bool:
    return code.endswith(ROMAN_SUFFIX)
TTS_VOICE_NAME = "Charon"  # every language has this Chirp 3 HD voice (verified with Google's voice list)


def normalise(code: str | None) -> str:
    """'hi', 'HI', 'hi-in', 'hi_IN' -> 'hi-IN'; unknown -> default."""
    if not code:
        return DEFAULT
    c = code.strip().replace("_", "-")
    if c.lower().endswith(ROMAN_SUFFIX):
        b = normalise(c[: -len(ROMAN_SUFFIX)])
        return b + ROMAN_SUFFIX if b in ROMAN_NAMES else b
    for lang in LANGUAGES:
        if c.lower() in (lang.code.lower(), lang.code.split("-")[0].lower()):
            return lang.code
    return DEFAULT


def tts_voice(code: str, voice: str = TTS_VOICE_NAME) -> str:
    return f"{base(normalise(code))}-Chirp3-HD-{voice}"


_TAG = re.compile(r"^\s*\[\[?\s*([a-zA-Z]{2}-[A-Z]{2})\s*\]\]?\s*")


def split_tag(text: str) -> tuple[str | None, str]:
    """'[ta-IN] Vanakkam' -> ('ta-IN', 'Vanakkam'). Unknown or missing tag -> (None, text)."""
    m = _TAG.match(text)
    if not m:
        return None, text
    code = m.group(1)
    return (code if code in BY_CODE else None), text[m.end():]


def detect_from_script(text: str, primary: str) -> str:
    """Language of a reply from the script it is written in; Latin script (English, or Hinglish and other
    languages typed in English letters) -> the shop's primary voice. Devanagari -> Hindi, or Marathi if that is primary."""
    counts: dict[str, int] = {}
    letters = 0
    for ch in text:
        if not ch.isalpha():
            continue
        letters += 1
        o = ord(ch)
        for lang in LANGUAGES:
            if lang.script and lang.script[0] <= o <= lang.script[1]:
                counts[lang.code] = counts.get(lang.code, 0) + 1
                break
    if not letters:
        return primary
    if not counts:  # Latin letters only: English, or Hindi/Marathi/etc. written in English letters
        return primary
    best = max(counts, key=counts.get)
    if best == "hi-IN" and base(primary) == "mr-IN":
        return "mr-IN"  # same script; trust the shop's primary language
    return best


def language_list_for_prompt() -> str:
    return ", ".join(f"{l.name} ({l.code})" for l in LANGUAGES)


def public_list() -> list[dict]:
    return [{"code": l.code, "name": l.name, "native": l.native, "note": l.beta} for l in PRIMARY_OPTIONS]

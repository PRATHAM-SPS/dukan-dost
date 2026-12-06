"""The assistant's voice: Google's 30 Chirp 3 HD / Gemini voices under Indian names.

Every voice exists in every language we offer (checked with Google's voice list), and Gemini Live uses the same
30 names, so one choice covers Premium and Economy. `id` is Google's own voice name, `name` is what people see.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Voice:
    id: str  # Google voice name, e.g. "Kore"
    name: str  # shown to the shopkeeper
    gender: str  # "female" | "male"
    style: str  # how it sounds, from Google's description


_F, _M = "female", "male"
VOICES: list[Voice] = [
    Voice("Aoede", "Aarohi", _F, "Breezy"), Voice("Kore", "Priya", _F, "Firm"),
    Voice("Leda", "Anjali", _F, "Youthful"), Voice("Zephyr", "Tara", _F, "Bright"),
    Voice("Sulafat", "Sneha", _F, "Warm"), Voice("Vindemiatrix", "Lakshmi", _F, "Gentle"),
    Voice("Achernar", "Ananya", _F, "Soft"), Voice("Autonoe", "Diya", _F, "Bright"),
    Voice("Callirrhoe", "Kavya", _F, "Easy-going"), Voice("Despina", "Meera", _F, "Smooth"),
    Voice("Erinome", "Nisha", _F, "Clear"), Voice("Gacrux", "Sunita", _F, "Mature"),
    Voice("Laomedeia", "Ishita", _F, "Upbeat"), Voice("Pulcherrima", "Riya", _F, "Forward"),
    Voice("Charon", "Raj", _M, "Informative"), Voice("Puck", "Aman", _M, "Upbeat"),
    Voice("Fenrir", "Rahul", _M, "Excitable"), Voice("Orus", "Amit", _M, "Firm"),
    Voice("Achird", "Arjun", _M, "Friendly"), Voice("Algenib", "Vikram", _M, "Gravelly"),
    Voice("Algieba", "Rohan", _M, "Smooth"), Voice("Alnilam", "Karan", _M, "Firm"),
    Voice("Enceladus", "Aditya", _M, "Breathy"), Voice("Iapetus", "Siddharth", _M, "Clear"),
    Voice("Rasalgethi", "Suresh", _M, "Informative"), Voice("Sadachbia", "Dev", _M, "Lively"),
    Voice("Sadaltager", "Manoj", _M, "Knowledgeable"), Voice("Schedar", "Harsh", _M, "Even"),
    Voice("Umbriel", "Kabir", _M, "Easy-going"), Voice("Zubenelgenubi", "Naveen", _M, "Casual"),
]
BY_ID = {v.id: v for v in VOICES}
DEFAULT = "Fenrir"  # Rahul


def normalise(voice_id: str | None) -> str:
    return voice_id if voice_id in BY_ID else DEFAULT


def public_list() -> list[dict]:
    return [{"id": v.id, "name": v.name, "gender": v.gender, "style": v.style} for v in VOICES]


# A short line in each language for the preview button. {name} is the assistant's name, in English letters.
SAMPLES = {
    "hi-IN": "नमस्ते, मैं {name} हूँ। रमेश पर सात सौ पचास रुपये का उधार बाकी है।",
    "en-IN": "Hello, I am {name}. Ramesh still owes seven hundred and fifty rupees.",
    "mr-IN": "नमस्कार, मी {name} आहे. रमेश कडे सातशे पन्नास रुपये उधारी बाकी आहे.",
    "ta-IN": "வணக்கம், நான் {name}. ரமேஷ் கிட்ட எழுநூற்று ஐம்பது ரூபாய் கடன் பாக்கி இருக்கு.",
    "te-IN": "నమస్కారం, నేను {name}. రమేష్ దగ్గర ఏడు వందల యాభై రూపాయల అప్పు ఉంది.",
    "bn-IN": "নমস্কার, আমি {name}। রমেশের কাছে সাত শো পঞ্চাশ টাকা বাকি আছে।",
    "gu-IN": "નમસ્તે, હું {name} છું. રમેશ પાસે સાતસો પચાસ રૂપિયા ઉધાર બાકી છે.",
    "kn-IN": "ನಮಸ್ಕಾರ, ನಾನು {name}. ರಮೇಶ್ ಹತ್ತಿರ ಏಳು ನೂರು ಐವತ್ತು ರೂಪಾಯಿ ಸಾಲ ಬಾಕಿ ಇದೆ.",
    "ml-IN": "നമസ്കാരം, ഞാൻ {name}. രമേഷിന്റെ കയ്യിൽ എഴുനൂറ്റി അമ്പത് രൂപ കടം ബാക്കി ഉണ്ട്.",
    "pa-IN": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਂ {name} ਹਾਂ। ਰਮੇਸ਼ ਦਾ ਸੱਤ ਸੌ ਪੰਜਾਹ ਰੁਪਏ ਉਧਾਰ ਬਾਕੀ ਹੈ।",
    "ur-IN": "السلام علیکم، میں {name} ہوں۔ رمیش پر سات سو پچاس روپے ادھار باقی ہے۔",
}

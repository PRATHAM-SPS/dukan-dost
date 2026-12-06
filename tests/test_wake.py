"""Wake-phrase matching ("Hey Pant") on the kinds of text a speech recogniser returns. No Google, no audio.

    .venv/bin/python tests/test_wake.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.wake import split_wake  # noqa: E402

SHOULD_WAKE = {
    "Hey Pant": "", "hey pant": "", "हे पंत": "", "he pan": "", "hepan": "", "happn": "", "हैपन": "", "है पान": "",
    "हेय पैंट": "", "hello pant": "", "pant": "",
    "hey Panth yah Dekho is per Kitna Udhar hai": "yah Dekho is per Kitna Udhar hai",
    "हेपन यह देखो इस पर कितना उधर है": "यह देखो इस पर कितना उधर है",
    "हैपेंट यह देखो": "यह देखो",
    "हे पंत, ये देखो इसपर 500 उधार है": "ये देखो इसपर 500 उधार है",
}
SHOULD_STAY_ASLEEP = [
    "मुझे 2 किलो चावल और 1 लीटर तेल चाहिए", "अरे भाई आज बहुत गर्मी है", "यह देखो इस पर कितना उधर है", "बस धन्यवाद",
    "happen to know", "कितना पैसा हुआ", "हाँ भाई ठीक है", "ये देखो pant isper 500 udhaar hai", "how are you",
    "ek paan dena", "hapus", "", "पंखा चालू कर दो",
]
failed = 0
for text, rest in SHOULD_WAKE.items():
    heard, got = split_wake(text)
    ok = heard and got.strip(" ,.!-") == rest
    failed += not ok
    print(("PASS " if ok else "FAIL ") + f"wakes: {text!r}" + ("" if ok else f"  -> {heard}, {got!r}"))
for text in SHOULD_STAY_ASLEEP:
    heard, _ = split_wake(text)
    failed += heard
    print(("PASS " if not heard else "FAIL ") + f"stays asleep: {text!r}")
print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)

"""Offline wake-word accuracy: real speech clips (Google TTS in 10 Indian-language voices), no network.

    .venv/bin/python tests/test_wake_local.py
"""
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.wake import local_detect  # noqa: E402

A = Path(__file__).resolve().parent / "audio"


def load(p):
    w = wave.open(str(p), "rb")
    return w.readframes(w.getnframes())


pos, neg = sorted((A / "pos").glob("*.wav")), sorted((A / "neg").glob("*.wav"))
t0 = time.time()
missed = [p.name for p in pos if not local_detect(load(p))[0]]
false = [p.name for p in neg if local_detect(load(p))[0]]
cmd_ok = [local_detect(load(p))[1] > 0.8 for p in pos if p.name.endswith(("_1.wav", "_3.wav"))]
print(f"wake phrase caught: {len(pos) - len(missed)}/{len(pos)}   missed: {missed or 'none'}")
print(f"false wakes on ordinary speech: {len(false)}/{len(neg)}   {false or ''}")
print(f"'command follows the wake phrase' detected: {sum(cmd_ok)}/{len(cmd_ok)}")
print(f"({(len(pos) + len(neg) + len(cmd_ok)) / max(time.time() - t0, 1e-9):.0f} clips/second on this machine)")
ok = len(missed) <= len(pos) * 0.05 and len(false) <= len(neg) * 0.1
print("\nALL PASSED" if ok else "\nFAILED (accuracy below the bar: <=5% misses, <=10% false wakes)")
sys.exit(0 if ok else 1)

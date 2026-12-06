"""Local face detection and matching (OpenCV YuNet + SFace). Nothing here leaves the machine.

analyze(jpeg) -> FaceResult  (embedding + a small thumbnail of the face)
best_match(embedding, gallery) -> (customer_id, score) or None
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import Lock

import cv2
import numpy as np

MODELS = Path(__file__).resolve().parent.parent / "models"
DETECTOR = MODELS / "face_detection_yunet_2023mar.onnx"
RECOGNIZER = MODELS / "face_recognition_sface_2021dec.onnx"

# SFace's published cosine threshold is 0.363. We ask for a little more, plus a clear gap to the
# runner-up, because a wrong name on someone's dues is worse than asking the owner to confirm.
MATCH_THRESHOLD = 0.45
MIN_MARGIN = 0.05
MIN_FACE_PX = 70  # detected face must be at least this wide (after resizing)
MAX_SIDE = 960

_lock = Lock()
_detector = None
_recognizer = None


class FaceError(Exception):
    """A user-facing reason the photo could not be used (no face, too small, ...)."""


@dataclass
class FaceResult:
    embedding: np.ndarray  # shape (128,), L2-normalised float32
    thumbnail: bytes  # small JPEG of the face
    faces_in_frame: int


def _load():
    global _detector, _recognizer
    if _detector is None:
        for m in (DETECTOR, RECOGNIZER):
            if not m.exists():
                raise FaceError(f"Face model missing: {m.name}. Run: python -m app.faces --download")
        cv2.setNumThreads(2)  # leave the other cores to the live voice call while a photo is checked
        _detector = cv2.FaceDetectorYN.create(str(DETECTOR), "", (320, 320), 0.85, 0.3, 5000)
        _recognizer = cv2.FaceRecognizerSF.create(str(RECOGNIZER), "")
    return _detector, _recognizer


MAX_FACES = 4


def analyze_all(jpeg: bytes) -> list[FaceResult]:
    """Every usable face in the photo (up to MAX_FACES), largest first. Raises FaceError if there is none."""
    img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise FaceError("The camera image could not be read.")
    h, w = img.shape[:2]
    scale = min(1.0, MAX_SIDE / max(h, w))
    if scale < 1.0:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        h, w = img.shape[:2]
    out: list[FaceResult] = []
    with _lock:  # OpenCV's detector keeps per-call state
        detector, recognizer = _load()
        detector.setInputSize((w, h))
        _, found = detector.detect(img)
        if found is None or len(found) == 0:
            raise FaceError("No face found. Ask the customer to look at the camera in good light.")
        ranked = sorted(found, key=lambda f: f[2] * f[3], reverse=True)
        usable = [f for f in ranked if f[2] >= MIN_FACE_PX][:MAX_FACES]
        if not usable:
            raise FaceError("The face is too far away. Ask the customer to come closer to the camera.")
        for face in usable:
            emb = recognizer.feature(recognizer.alignCrop(img, face)).flatten().astype(np.float32)
            emb /= np.linalg.norm(emb) or 1.0
            x, y, bw, bh = (int(v) for v in face[:4])
            pad = int(0.25 * max(bw, bh))
            crop = img[max(0, y - pad): y + bh + pad, max(0, x - pad): x + bw + pad]
            crop = cv2.resize(crop, (160, int(160 * crop.shape[0] / max(crop.shape[1], 1))), interpolation=cv2.INTER_AREA)
            ok, buf = cv2.imencode(".jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, 82])
            out.append(FaceResult(emb, buf.tobytes() if ok else b"", len(usable)))
    return out


def analyze(jpeg: bytes) -> FaceResult:
    """The largest (closest) face only."""
    return analyze_all(jpeg)[0]


def to_bytes(emb: np.ndarray) -> bytes:
    return np.asarray(emb, dtype=np.float32).tobytes()


def from_bytes(b: bytes) -> np.ndarray:
    return np.frombuffer(b, dtype=np.float32)


def best_match(emb: np.ndarray, gallery: list[tuple[int, np.ndarray]]):
    """gallery: (customer_id, embedding) rows, several per customer allowed.

    Returns (customer_id, score) when the best customer clears the threshold AND beats the
    best *other* customer by MIN_MARGIN; otherwise None.
    """
    per_customer: dict[int, float] = {}
    for cid, e in gallery:
        s = float(np.dot(emb, e))
        if s > per_customer.get(cid, -1.0):
            per_customer[cid] = s
    if not per_customer:
        return None
    ranked = sorted(per_customer.items(), key=lambda kv: kv[1], reverse=True)
    best_id, best = ranked[0]
    runner_up = ranked[1][1] if len(ranked) > 1 else -1.0
    if best >= MATCH_THRESHOLD and best - runner_up >= MIN_MARGIN:
        return best_id, best
    return None


if __name__ == "__main__":
    import sys
    import urllib.request

    if "--download" in sys.argv:
        hf = "https://huggingface.co/opencv"
        MODELS.mkdir(exist_ok=True)
        for url, dest in (
            (f"{hf}/face_detection_yunet/resolve/main/{DETECTOR.name}", DETECTOR),
            (f"{hf}/face_recognition_sface/resolve/main/{RECOGNIZER.name}", RECOGNIZER),
        ):
            print("downloading", dest.name)
            urllib.request.urlretrieve(url, dest)

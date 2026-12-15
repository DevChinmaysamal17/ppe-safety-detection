"""Model registry + inference. Models are loaded once and cached."""
import re
import threading
from collections import Counter

from fastapi import HTTPException
from ultralytics import YOLO

from ..config import DEFAULT_MODEL, DEVICE, MODELS_DIR

# Classes like "NO-Hardhat", "NO-Safety Vest", "no_mask", "without helmet", "missing vest" = violation.
VIOLATION_RE = re.compile(r"^(no|without|missing)[\s_\-]", re.I)


def is_violation(label: str) -> bool:
    return bool(VIOLATION_RE.match(label))


class _Entry:
    def __init__(self, model):
        self.model = model
        self.lock = threading.Lock()  # one predict() at a time per model instance


_cache: dict = {}
_cache_lock = threading.Lock()


def available() -> list:
    return sorted(p.name for p in MODELS_DIR.glob("*.pt"))


def resolve(name):
    """Validate a model name from the client (blocks path tricks) and apply the default."""
    names = available()
    if not names:
        raise HTTPException(503, f"No .pt models found in {MODELS_DIR}")
    if not name:
        return DEFAULT_MODEL if DEFAULT_MODEL in names else names[0]
    if name not in names:
        raise HTTPException(404, f"Unknown model '{name}'. Available: {names}")
    return name


def load(name: str) -> _Entry:
    name = resolve(name)
    with _cache_lock:
        if name not in _cache:
            _cache[name] = _Entry(YOLO(str(MODELS_DIR / name)))
        return _cache[name]


def class_names(name: str) -> list:
    names = load(name).model.names
    return [names[i] for i in sorted(names)]


def infer(name: str, frame, conf: float):
    """Returns (annotated_frame, detections)."""
    entry = load(name)
    with entry.lock:
        result = entry.model.predict(frame, device=DEVICE, conf=conf, verbose=False)[0]
        annotated = result.plot()
    names = result.names
    boxes = result.boxes
    detections = []
    if boxes is not None and len(boxes):
        for cls, cf, xyxy in zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist()):
            label = names[int(cls)]
            detections.append(
                {
                    "label": label,
                    "conf": round(float(cf), 3),
                    "box": [round(v, 1) for v in xyxy],
                    "violation": is_violation(label),
                }
            )
    return annotated, detections


def count_labels(detections: list) -> dict:
    return dict(Counter(d["label"] for d in detections))

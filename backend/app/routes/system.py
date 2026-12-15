from fastapi import APIRouter

from ..config import DEFAULT_MODEL, DEVICE, MODELS_DIR
from ..services import detector

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health():
    return {"ok": True, "device": DEVICE, "models_dir": str(MODELS_DIR), "models": detector.available()}


@router.get("/models")
def models():
    out = []
    for name in detector.available():
        item = {"name": name, "size_mb": round((MODELS_DIR / name).stat().st_size / 1e6, 1)}
        try:
            item["classes"] = detector.class_names(name)
        except Exception as e:  # corrupt / incompatible weights
            item["error"] = str(e)
        out.append(item)
    names = [m["name"] for m in out]
    default = DEFAULT_MODEL if DEFAULT_MODEL in names else (names[0] if names else None)
    return {"default": default, "models": out}

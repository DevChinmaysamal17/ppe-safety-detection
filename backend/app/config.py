import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# backend/app/config.py -> project root is two levels above backend/
ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.getenv("PPE_DATA_DIR", ROOT / "data"))
UPLOADS = DATA / "uploads"
SNAPSHOTS = DATA / "snapshots"
DB_PATH = DATA / "ppe.db"
MODELS_DIR = Path(os.getenv("PPE_MODELS_DIR", ROOT / "models"))
DEFAULT_MODEL = os.getenv("PPE_DEFAULT_MODEL", "ppe_yolov8.pt")

MAX_WIDTH = int(os.getenv("PPE_MAX_WIDTH", "960"))  # frames wider than this are downscaled before inference
MAX_UPLOAD_MB = int(os.getenv("PPE_MAX_UPLOAD_MB", "500"))
SNAPSHOT_EVERY_SEC = float(os.getenv("PPE_SNAPSHOT_EVERY_SEC", "3"))

for _p in (UPLOADS, SNAPSHOTS):
    _p.mkdir(parents=True, exist_ok=True)


def pick_device() -> str:
    env = os.getenv("PPE_DEVICE")
    if env:
        return env
    try:
        import torch

        if torch.cuda.is_available():
            return "0"
        if torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


DEVICE = pick_device()

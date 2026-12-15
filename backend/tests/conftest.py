"""Test setup: fake YOLO (no weights / torch needed) and an isolated temp data + models dir."""
import os
import sys
import tempfile
import types
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="ppe-test-"))
(_tmp / "models").mkdir()
for _n in ("best.pt", "ppe_yolov8.pt"):
    (_tmp / "models" / _n).write_bytes(b"fake")
os.environ["PPE_DATA_DIR"] = str(_tmp / "data")
os.environ["PPE_MODELS_DIR"] = str(_tmp / "models")
os.environ["PPE_DEVICE"] = "cpu"
os.environ["PPE_SNAPSHOT_EVERY_SEC"] = "0"


class _Arr(list):
    def tolist(self):
        return list(self)


class _Boxes:
    cls = _Arr([0.0, 2.0])
    conf = _Arr([0.91, 0.62])
    xyxy = _Arr([[10.0, 10.0, 60.0, 60.0], [80.0, 20.0, 120.0, 90.0]])

    def __len__(self):
        return 2


class _Result:
    names = {0: "Hardhat", 1: "Person", 2: "NO-Hardhat"}
    boxes = _Boxes()

    def __init__(self, frame):
        self._frame = frame

    def plot(self):
        return self._frame.copy()


class FakeYOLO:
    def __init__(self, path):
        self.names = _Result.names

    def predict(self, frame, **kw):
        return [_Result(frame)]


_fake = types.ModuleType("ultralytics")
_fake.YOLO = FakeYOLO
sys.modules["ultralytics"] = _fake

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

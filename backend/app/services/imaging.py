import base64

import cv2
import numpy as np

from ..config import MAX_WIDTH


def resize(frame):
    """Downscale wide frames (e.g. 4K) before inference. Huge speed-up on a laptop."""
    h, w = frame.shape[:2]
    if w <= MAX_WIDTH:
        return frame
    scale = MAX_WIDTH / w
    return cv2.resize(frame, (MAX_WIDTH, int(h * scale)), interpolation=cv2.INTER_AREA)


def encode_jpg(img, quality: int = 80):
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes() if ok else None


def decode_image(data: bytes):
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


def to_data_url(img) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(encode_jpg(img, 88)).decode()

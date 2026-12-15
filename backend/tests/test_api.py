import time

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def make_video(path, frames=12):
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (320, 240))
    for i in range(frames):
        w.write(np.full((240, 320, 3), i * 10, np.uint8))
    w.release()


def png_bytes():
    ok, buf = cv2.imencode(".png", np.full((120, 160, 3), 90, np.uint8))
    return buf.tobytes()


def test_health_and_models(client):
    assert client.get("/api/health").json()["ok"]
    m = client.get("/api/models").json()
    assert m["default"] == "ppe_yolov8.pt"
    assert {x["name"] for x in m["models"]} == {"best.pt", "ppe_yolov8.pt"}
    assert "NO-Hardhat" in m["models"][0]["classes"]


def test_unknown_model_and_bad_id(client):
    assert client.get("/api/videos/" + "0" * 32 + "/stats?model=../../etc/passwd").status_code == 404
    assert client.get("/api/videos/not-a-valid-id/stream").status_code == 404


def test_image_detect_and_compare(client):
    r = client.post("/api/detect/image?model=best.pt", files={"file": ("a.png", png_bytes(), "image/png")})
    body = r.json()
    assert r.status_code == 200
    assert body["violation_count"] == 1 and body["counts"] == {"Hardhat": 1, "NO-Hardhat": 1}
    assert body["image"].startswith("data:image/jpeg;base64,")

    r = client.post(
        "/api/compare/image?models=best.pt,ppe_yolov8.pt", files={"file": ("a.png", png_bytes(), "image/png")}
    )
    assert [x["model"] for x in r.json()["results"]] == ["best.pt", "ppe_yolov8.pt"]

    bad = client.post("/api/detect/image", files={"file": ("a.png", b"notanimage", "image/png")})
    assert bad.status_code == 400


def test_video_upload_stream_stats_history(client, tmp_path):
    vid = tmp_path / "clip.mp4"
    make_video(vid)
    up = client.post("/api/videos", files={"video": ("clip.mp4", vid.read_bytes(), "video/mp4")})
    assert up.status_code == 200
    vid_id = up.json()["id"]
    assert any(v["id"] == vid_id and v["filename"] == "clip.mp4" for v in client.get("/api/videos").json())

    assert client.post("/api/videos", files={"video": ("x.txt", b"hi", "text/plain")}).status_code == 400

    with client.stream("GET", f"/api/videos/{vid_id}/stream?model=ppe_yolov8.pt&conf=0.3&stride=2") as r:
        assert r.status_code == 200
        data = b"".join(r.iter_bytes())
    assert data.count(b"--frame") == 6  # 12 frames, stride 2

    time.sleep(0.2)
    s = client.get(f"/api/videos/{vid_id}/stats?model=ppe_yolov8.pt").json()
    assert s["processed"] == 6 and s["running"] is False
    assert s["violation_frames"] == 6 and s["violating_labels"] == ["NO-Hardhat"]
    assert s["peak"]["Hardhat"] == 1

    sessions = [h for h in client.get("/api/history").json() if h["source"] == vid_id]
    assert len(sessions) == 1 and sessions[0]["frames"] == 6 and sessions[0]["event_count"] > 0
    detail = client.get(f"/api/history/{sessions[0]['id']}").json()
    snap = detail["events"][0]["snapshot"]
    assert client.get(f"/api/snapshots/{snap}").status_code == 200

"""MJPEG video streaming with live statistics and Telegram alerts."""

import time
import uuid
from pathlib import Path
from typing import Generator

import cv2

from ..config import SNAPSHOT_EVERY_SEC, SNAPSHOTS
from . import alerts, db, detector
from .imaging import encode_jpg, resize


STATS: dict = {}


def stats_key(video_id: str, model: str) -> str:
    return f"{video_id}:{model}"


def empty_stats(model: str) -> dict:
    return {
        "running": False,
        "model": model,
        "frame": 0,
        "total": 0,
        "processed": 0,
        "fps": 0.0,
        "current": {},
        "peak": {},
        "violation_frames": 0,
        "violating_labels": [],
    }


def frames(
    path: Path,
    video_id: str,
    model: str,
    conf: float,
    stride: int,
) -> Generator[bytes, None, None]:

    cap = cv2.VideoCapture(str(path))

    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {path}")

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    video_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

    session_id = uuid.uuid4().hex

    db.start_session(
        session_id,
        "video",
        video_id,
        model,
        conf,
    )

    stats = empty_stats(model)
    stats.update(
        running=True,
        total=total,
    )

    STATS[stats_key(video_id, model)] = stats

    peak = {}
    violating = set()
    violation_frames = 0
    processed = 0
    frame_index = 0
    last_snapshot_time = -1e9
    started = time.time()

    try:
        while True:
            if not cap.grab():
                break

            frame_index += 1

            if stride > 1 and frame_index % stride:
                continue

            success, frame = cap.retrieve()

            if not success:
                break

            frame = resize(frame)

            annotated, detections = detector.infer(
                model,
                frame,
                conf,
            )

            # Video timestamp in seconds.
            timestamp = frame_index / video_fps

            # This is the important Telegram alert call.
            alerts.engine.observe(
                session_id=session_id,
                source="video",
                t_sec=timestamp,
                detections=detections,
                frame=annotated,
                live=False,
            )

            processed += 1

            counts = detector.count_labels(detections)

            violations = [
                detection["label"]
                for detection in detections
                if detection.get("violation")
            ]

            for label, count in counts.items():
                peak[label] = max(
                    peak.get(label, 0),
                    count,
                )

            if violations:
                violation_frames += 1
                violating.update(violations)

                if timestamp - last_snapshot_time >= SNAPSHOT_EVERY_SEC:
                    last_snapshot_time = timestamp

                    snapshot_name = (
                        f"{session_id}_{int(timestamp * 1000)}.jpg"
                    )

                    encoded_snapshot = encode_jpg(
                        annotated,
                        85,
                    )

                    if encoded_snapshot:
                        (SNAPSHOTS / snapshot_name).write_bytes(
                            encoded_snapshot
                        )

                        db.add_event(
                            session_id,
                            timestamp,
                            sorted(set(violations)),
                            snapshot_name,
                        )

            elapsed = max(time.time() - started, 1e-6)

            stats.update(
                frame=frame_index,
                processed=processed,
                current=counts,
                peak=dict(peak),
                violation_frames=violation_frames,
                violating_labels=sorted(violating),
                fps=round(processed / elapsed, 1),
            )

            encoded_frame = encode_jpg(
                annotated,
                85,
            )

            if encoded_frame:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + encoded_frame
                    + b"\r\n"
                )

    finally:
        cap.release()

        stats["running"] = False

        db.finish_session(
            session_id,
            processed,
            violation_frames,
            peak,
        )

        alerts.engine.end(session_id)
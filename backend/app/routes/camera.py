import time
import uuid
from typing import Generator

import cv2
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from ..services import alerts, detector

router = APIRouter(
    prefix="/api/camera",
    tags=["camera"],
)


def camera_frames(
    model_name: str,
    conf: float,
    camera_index: int,
) -> Generator[bytes, None, None]:

    camera = cv2.VideoCapture(camera_index)

    if not camera.isOpened():
        raise RuntimeError(
            f"Could not open camera {camera_index}. "
            "Check macOS camera permissions."
        )

    session_id = uuid.uuid4().hex
    started = time.time()

    try:
        while True:
            success, frame = camera.read()

            if not success:
                break

            annotated, detections = detector.infer(
                model_name,
                frame,
                conf,
            )

            # Live-camera time in seconds.
            elapsed_seconds = time.time() - started

            # Send Telegram alerts for persistent violations.
            alerts.engine.observe(
                session_id=session_id,
                source="live camera",
                t_sec=elapsed_seconds,
                detections=detections,
                frame=annotated,
                live=True,
            )

            success, encoded = cv2.imencode(
                ".jpg",
                annotated,
                [cv2.IMWRITE_JPEG_QUALITY, 85],
            )

            if success:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + encoded.tobytes()
                    + b"\r\n"
                )

            time.sleep(0.01)

    finally:
        camera.release()
        alerts.engine.end(session_id)


@router.get("/stream")
async def camera_stream(
    model: str | None = None,
    conf: float = Query(
        0.25,
        ge=0.05,
        le=0.95,
    ),
    camera_index: int = Query(
        0,
        ge=0,
        le=5,
    ),
):
    model_name = detector.resolve(model)

    # Load the selected model before streaming starts.
    await run_in_threadpool(
        detector.load,
        model_name,
    )

    def generate():
        try:
            yield from camera_frames(
                model_name,
                conf,
                camera_index,
            )
        except RuntimeError as error:
            raise HTTPException(
                status_code=503,
                detail=str(error),
            )

    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )
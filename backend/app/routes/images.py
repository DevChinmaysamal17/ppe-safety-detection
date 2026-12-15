import uuid
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool

from ..services import db, detector
from ..services.imaging import decode_image, resize, to_data_url

router = APIRouter(prefix="/api", tags=["images"])


def _run(img, model: str, conf: float, filename: str) -> dict:
    annotated, dets = detector.infer(model, resize(img), conf)
    counts = detector.count_labels(dets)
    violations = [d for d in dets if d["violation"]]

    sid = uuid.uuid4().hex
    db.start_session(sid, "image", filename, model, conf)
    db.finish_session(sid, 1, 1 if violations else 0, counts)

    return {
        "model": model,
        "detections": dets,
        "counts": counts,
        "violation_count": len(violations),
        "image": to_data_url(annotated),
    }


async def _read_image(file: UploadFile):
    img = decode_image(await file.read())
    if img is None:
        raise HTTPException(400, "Could not decode image")
    return img


@router.post("/detect/image")
async def detect_image(
    file: UploadFile = File(...),
    model: Optional[str] = None,
    conf: float = Query(0.25, ge=0.05, le=0.95),
):
    name = detector.resolve(model)
    img = await _read_image(file)
    return await run_in_threadpool(_run, img, name, conf, file.filename or "image")


@router.post("/compare/image")
async def compare_image(
    file: UploadFile = File(...),
    models: str = Query(..., description="comma-separated model names"),
    conf: float = Query(0.25, ge=0.05, le=0.95),
):
    names = [detector.resolve(m.strip()) for m in models.split(",") if m.strip()]
    if len(names) < 2:
        raise HTTPException(400, "Pass at least two models")
    img = await _read_image(file)
    results = [await run_in_threadpool(_run, img, n, conf, file.filename or "image") for n in names]
    return {"results": results}

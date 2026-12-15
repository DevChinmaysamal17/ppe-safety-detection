import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from ..config import MAX_UPLOAD_MB, UPLOADS
from ..services import db, detector, streaming

router = APIRouter(prefix="/api/videos", tags=["videos"])

ALLOWED = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
ID_RE = re.compile(r"[0-9a-f]{32}")


def find_video(video_id: str) -> Path:
    if not ID_RE.fullmatch(video_id):
        raise HTTPException(404, "Video not found")
    matches = list(UPLOADS.glob(f"{video_id}.*"))
    if not matches:
        raise HTTPException(404, "Video not found")
    return matches[0]


@router.post("")
async def upload_video(video: UploadFile = File(...)):
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(400, f"Unsupported video format. Allowed: {sorted(ALLOWED)}")
    video_id = uuid.uuid4().hex
    dest = UPLOADS / f"{video_id}{suffix}"
    limit = MAX_UPLOAD_MB * 1024 * 1024
    size = 0
    with dest.open("wb") as out:
        while chunk := await video.read(1024 * 1024):
            size += len(chunk)
            if size > limit:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, f"Video larger than {MAX_UPLOAD_MB} MB")
            out.write(chunk)
    db.add_video(video_id, video.filename or dest.name)
    return {"id": video_id, "filename": video.filename, "size_mb": round(size / 1e6, 1)}


@router.get("")
def list_videos():
    names = db.video_names()
    items = []
    for p in sorted(UPLOADS.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if p.suffix.lower() in ALLOWED and ID_RE.fullmatch(p.stem):
            items.append(
                {"id": p.stem, "filename": names.get(p.stem, p.name), "size_mb": round(p.stat().st_size / 1e6, 1)}
            )
    return items


@router.get("/{video_id}/stream")
async def stream(
    video_id: str,
    request: Request,
    model: Optional[str] = None,
    conf: float = Query(0.25, ge=0.05, le=0.95),
    stride: int = Query(1, ge=1, le=10),
):
    path = find_video(video_id)
    name = detector.resolve(model)
    await run_in_threadpool(detector.load, name)  # fail with a proper HTTP error before streaming starts

    async def body():
        it = streaming.frames(path, video_id, name, conf, stride)
        try:
            while not await request.is_disconnected():
                chunk = await run_in_threadpool(next, it, None)
                if chunk is None:
                    break
                yield chunk
        finally:
            it.close()  # releases the capture + writes the session to the DB

    return StreamingResponse(body(), media_type="multipart/x-mixed-replace; boundary=frame")


@router.get("/{video_id}/stats")
def stats(video_id: str, model: Optional[str] = None):
    name = detector.resolve(model)
    return streaming.STATS.get(streaming.stats_key(video_id, name), streaming.empty_stats(name))

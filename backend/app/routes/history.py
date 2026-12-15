from fastapi import APIRouter, HTTPException

from ..services import db

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
def history(limit: int = 100):
    return db.list_sessions(min(max(limit, 1), 500))


@router.get("/{session_id}")
def session(session_id: str):
    s = db.get_session(session_id)
    if not s:
        raise HTTPException(404, "Session not found")
    return s

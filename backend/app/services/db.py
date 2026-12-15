import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from ..config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS videos (
    id TEXT PRIMARY KEY,
    filename TEXT,
    uploaded_at TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    kind TEXT,              -- 'video' | 'image'
    source TEXT,            -- video id or image filename
    model TEXT,
    conf REAL,
    started_at TEXT,
    finished_at TEXT,
    frames INTEGER DEFAULT 0,
    violation_frames INTEGER DEFAULT 0,
    summary TEXT            -- JSON: peak per-frame count per class
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    t_sec REAL,
    labels TEXT,
    snapshot TEXT
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init() -> None:
    with conn() as c:
        c.executescript(SCHEMA)


def add_video(video_id: str, filename: str) -> None:
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO videos VALUES (?,?,?)", (video_id, filename, now()))


def video_names() -> dict:
    with conn() as c:
        return {r["id"]: r["filename"] for r in c.execute("SELECT id, filename FROM videos")}


def start_session(session_id: str, kind: str, source: str, model: str, conf: float) -> None:
    with conn() as c:
        c.execute(
            "INSERT INTO sessions (id, kind, source, model, conf, started_at) VALUES (?,?,?,?,?,?)",
            (session_id, kind, source, model, conf, now()),
        )


def finish_session(session_id: str, frames: int, violation_frames: int, summary: dict) -> None:
    with conn() as c:
        c.execute(
            "UPDATE sessions SET finished_at=?, frames=?, violation_frames=?, summary=? WHERE id=?",
            (now(), frames, violation_frames, json.dumps(summary), session_id),
        )


def add_event(session_id: str, t_sec: float, labels: list, snapshot: str) -> None:
    with conn() as c:
        c.execute(
            "INSERT INTO events (session_id, t_sec, labels, snapshot) VALUES (?,?,?,?)",
            (session_id, round(t_sec, 2), json.dumps(labels), snapshot),
        )


def _session_row(r) -> dict:
    d = dict(r)
    d["summary"] = json.loads(d["summary"]) if d.get("summary") else {}
    return d


def list_sessions(limit: int = 100) -> list:
    with conn() as c:
        rows = c.execute(
            """SELECT s.*, (SELECT COUNT(*) FROM events e WHERE e.session_id = s.id) AS event_count
               FROM sessions s ORDER BY started_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [_session_row(r) for r in rows]


def get_session(session_id: str):
    with conn() as c:
        r = c.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if not r:
            return None
        events = c.execute(
            "SELECT t_sec, labels, snapshot FROM events WHERE session_id=? ORDER BY t_sec", (session_id,)
        ).fetchall()
    out = _session_row(r)
    out["events"] = [{**dict(e), "labels": json.loads(e["labels"])} for e in events]
    return out

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from ..config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS alert_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    data TEXT
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    source TEXT,
    created_at TEXT,
    labels TEXT,         -- JSON: {label: peak count}
    duration_sec REAL,
    t_sec REAL,
    snapshot TEXT,
    status TEXT,         -- pending | sent | failed | skipped
    detail TEXT          -- short, secret-free reason when not 'sent'
);
"""

_ready = False


@contextmanager
def _conn():
    global _ready
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    try:
        if not _ready:
            c.executescript(SCHEMA)
            _ready = True
        yield c
        c.commit()
    finally:
        c.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_settings() -> dict:
    with _conn() as c:
        row = c.execute("SELECT data FROM alert_settings WHERE id=1").fetchone()
    return json.loads(row["data"]) if row else {}


def save_settings(data: dict) -> None:
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO alert_settings (id, data) VALUES (1, ?)", (json.dumps(data),))


def add_alert(session_id, source, labels, duration_sec, t_sec, snapshot) -> int:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO alerts (session_id, source, created_at, labels, duration_sec, t_sec, snapshot, status)"
            " VALUES (?,?,?,?,?,?,?, 'pending')",
            (session_id, source, _now(), json.dumps(labels), round(duration_sec, 1), round(t_sec, 1), snapshot),
        )
        return cur.lastrowid


def set_status(alert_id: int, status: str, detail: str = "") -> None:
    with _conn() as c:
        c.execute("UPDATE alerts SET status=?, detail=? WHERE id=?", (status, detail[:200], alert_id))


def list_alerts(limit: int = 100) -> list:
    with _conn() as c:
        rows = c.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["labels"] = json.loads(d["labels"] or "{}")
        out.append(d)
    return out

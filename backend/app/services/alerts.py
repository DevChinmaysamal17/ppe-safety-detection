"""Violation alert engine for video + live streams (never used for single images).

Rule: a violation "episode" starts when >= min_count confident violation detections are present in a
frame. Short gaps (<= grace_sec) don't end it, so flicker doesn't reset the clock. Once an episode has
lasted >= min_duration_sec, one alert fires; after that, the next alert for the same stream can only
fire after cooldown_sec (so an ongoing problem sends a reminder, not a flood).

Time base: callers pass t_sec. For uploaded videos use video time (frame_index / fps); for live
cameras use wall-clock seconds since the stream started.

Telegram bot token + chat id come from env vars only (PPE_TELEGRAM_TOKEN, PPE_TELEGRAM_CHAT_ID) and
are never stored in the DB or returned by the API.
"""
import os
import queue
import threading
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Optional

import httpx

from ..config import SNAPSHOTS
from . import alert_store
from .imaging import encode_jpg


@dataclass
class AlertSettings:
    enabled: bool = True
    min_duration_sec: float = 5.0   # violation must persist this long
    min_count: int = 1              # simultaneous violating detections needed to count as an episode
    min_conf: float = 0.5           # ignore violation detections below this confidence
    cooldown_sec: float = 60.0      # minimum gap between alerts for the same stream
    grace_sec: float = 1.5          # tolerated gap inside an episode (flicker)
    labels: Optional[list] = None   # None = every violation class; else only these labels


def get_settings() -> AlertSettings:
    s = AlertSettings()
    for k, v in alert_store.load_settings().items():
        if hasattr(s, k):
            setattr(s, k, v)
    return s


def update_settings(patch: dict) -> AlertSettings:
    s = get_settings()
    for k, v in patch.items():
        if hasattr(s, k):
            setattr(s, k, v)
    alert_store.save_settings(asdict(s))
    return s


# ---------------------------------------------------------------- Telegram

def telegram_configured() -> bool:
    return bool(os.getenv("PPE_TELEGRAM_TOKEN") and os.getenv("PPE_TELEGRAM_CHAT_ID"))


def _telegram_send(text: str, photo: Optional[bytes] = None) -> tuple:
    """Returns (ok, detail). detail NEVER contains the token (httpx error strings include the URL)."""
    token = os.getenv("PPE_TELEGRAM_TOKEN")
    chat_id = os.getenv("PPE_TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False, "Telegram not configured (set PPE_TELEGRAM_TOKEN and PPE_TELEGRAM_CHAT_ID)"
    base = f"https://api.telegram.org/bot{token}"
    try:
        if photo:
            r = httpx.post(
                f"{base}/sendPhoto",
                data={"chat_id": chat_id, "caption": text[:1000]},
                files={"photo": ("violation.jpg", photo, "image/jpeg")},
                timeout=20,
            )
        else:
            r = httpx.post(f"{base}/sendMessage", data={"chat_id": chat_id, "text": text}, timeout=20)
    except Exception as e:  # network down, DNS, timeout...
        return False, f"network error: {type(e).__name__}"
    if r.status_code == 200:
        return True, ""
    try:
        desc = r.json().get("description", "")
    except Exception:
        desc = ""
    return False, f"Telegram HTTP {r.status_code}: {desc}"[:200]


# One background worker so a slow Telegram call never stalls inference.
_q: "queue.Queue" = queue.Queue()
_worker_started = False
_worker_lock = threading.Lock()


def _worker():
    while True:
        alert_id, text, photo = _q.get()
        try:
            ok, detail = _telegram_send(text, photo)
            if not ok and "network error" in detail:  # one retry for transient failures
                ok, detail = _telegram_send(text, photo)
            alert_store.set_status(alert_id, "sent" if ok else "failed", detail)
        except Exception as e:  # never let the worker die
            alert_store.set_status(alert_id, "failed", f"internal error: {type(e).__name__}")
        finally:
            _q.task_done()


def _ensure_worker():
    global _worker_started
    with _worker_lock:
        if not _worker_started:
            threading.Thread(target=_worker, daemon=True, name="alert-sender").start()
            _worker_started = True


def send_test() -> tuple:
    return _telegram_send("✅ PPE Monitor: test alert. Telegram is connected.")


def flush(timeout: float = 5.0) -> None:
    """Wait for queued alerts to be sent (used by tests and on shutdown)."""
    done = threading.Event()
    threading.Thread(target=lambda: (_q.join(), done.set()), daemon=True).start()
    done.wait(timeout)


# ---------------------------------------------------------------- engine

def _fmt_time(t_sec: float, live: bool) -> str:
    if live:
        return datetime.now().strftime("%H:%M:%S")
    m, s = divmod(int(t_sec), 60)
    return f"{m:02d}:{s:02d} into the video"


@dataclass
class _State:
    start: Optional[float] = None
    last_seen: float = 0.0
    peak: dict = field(default_factory=dict)
    last_alert: Optional[float] = None


class AlertEngine:
    def __init__(self):
        self._states: dict = {}
        self._settings_cache = None
        self._settings_at = 0.0

    def _settings(self, now_wall: float) -> AlertSettings:
        # re-read at most once per second so changes from the UI apply to running streams
        if self._settings_cache is None or now_wall - self._settings_at > 1.0:
            self._settings_cache = get_settings()
            self._settings_at = now_wall
        return self._settings_cache

    def end(self, session_id: str) -> None:
        self._states.pop(session_id, None)

    def observe(self, session_id: str, source: str, t_sec: float, detections: list, frame,
                live: bool = False) -> Optional[int]:
        """Call once per processed frame of a video or live stream. Returns the alert id if one fired."""
        import time

        cfg = self._settings(time.time())
        if not cfg.enabled:
            return None
        st = self._states.setdefault(session_id, _State())

        viol = [
            d for d in detections
            if d.get("violation") and d["conf"] >= cfg.min_conf
            and (not cfg.labels or d["label"] in cfg.labels)
        ]

        if len(viol) >= cfg.min_count:
            if st.start is None:
                st.start, st.peak = t_sec, {}
            st.last_seen = t_sec
            for label, n in Counter(d["label"] for d in viol).items():
                st.peak[label] = max(st.peak.get(label, 0), n)
        elif st.start is not None and t_sec - st.last_seen > cfg.grace_sec:
            st.start, st.peak = None, {}  # episode ended without ever reaching the duration

        if st.start is None or t_sec - st.start < cfg.min_duration_sec:
            return None
        if st.last_alert is not None and t_sec - st.last_alert < cfg.cooldown_sec:
            return None

        st.last_alert = t_sec
        return self._fire(session_id, source, t_sec, t_sec - st.start, dict(st.peak), frame, live)

    def _fire(self, session_id, source, t_sec, duration, peak, frame, live) -> int:
        jpg = encode_jpg(frame, 85) if frame is not None else None
        snap = ""
        if jpg:
            snap = f"alert_{session_id}_{int(t_sec * 1000)}.jpg"
            (SNAPSHOTS / snap).write_bytes(jpg)
        alert_id = alert_store.add_alert(session_id, source, peak, duration, t_sec, snap)

        lines = ", ".join(f"{label} x{n}" for label, n in sorted(peak.items()))
        text = (
            f"⚠️ PPE violation: {source}\n"
            f"{lines}\n"
            f"Ongoing for {duration:.0f}s · {_fmt_time(t_sec, live)}"
        )
        if telegram_configured():
            _ensure_worker()
            _q.put((alert_id, text, jpg))
        else:
            alert_store.set_status(alert_id, "skipped", "Telegram not configured")
        return alert_id


engine = AlertEngine()

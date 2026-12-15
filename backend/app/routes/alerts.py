from typing import Optional

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from ..services import alert_store, alerts

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


class SettingsPatch(BaseModel):
    enabled: Optional[bool] = None
    min_duration_sec: Optional[float] = Field(None, ge=0, le=600)
    min_count: Optional[int] = Field(None, ge=1, le=50)
    min_conf: Optional[float] = Field(None, ge=0.05, le=0.95)
    cooldown_sec: Optional[float] = Field(None, ge=0, le=86400)
    grace_sec: Optional[float] = Field(None, ge=0, le=60)
    labels: Optional[list[str]] = None  # empty list = all violation classes


def _settings_out():
    from dataclasses import asdict

    return asdict(alerts.get_settings())


@router.get("/status")
def status():
    return {"telegram_configured": alerts.telegram_configured(), "settings": _settings_out()}


@router.put("/settings")
def put_settings(body: SettingsPatch):
    patch = body.model_dump(exclude_unset=True)
    if "labels" in patch and not patch["labels"]:
        patch["labels"] = None
    alerts.update_settings(patch)
    alerts.engine._settings_cache = None  # apply immediately
    return {"settings": _settings_out()}


@router.post("/test")
async def test():
    ok, detail = await run_in_threadpool(alerts.send_test)
    return {"ok": ok, "detail": detail}


@router.get("")
def history(limit: int = 100):
    return alert_store.list_alerts(min(max(limit, 1), 500))

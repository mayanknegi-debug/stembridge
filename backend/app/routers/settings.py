from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import AppSetting
from app.schemas import RuntimeSettingsOut, RuntimeSettingsUpdate
from app.services.pipeline import get_effective_runtime_config

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _build_settings_out(db: Session) -> RuntimeSettingsOut:
    settings = get_settings()
    cfg = get_effective_runtime_config(db, settings)
    return RuntimeSettingsOut(
        ai_primary_api=2 if cfg["ai_primary_api"] == 2 else 1,
        ai_failover_enabled=bool(cfg["ai_failover_enabled"]),
        free_quota_only=bool(cfg["free_quota_only"]),
        auto_delete_temp_files=bool(cfg["auto_delete_temp_files"]),
        temp_file_ttl_minutes=int(cfg["temp_file_ttl_minutes"]),
        max_upload_size_mb=settings.max_upload_size_mb,
        max_pdf_pages=settings.max_pdf_pages,
        api_1_configured=bool(settings.qwen_api_1_key.strip()),
        api_2_configured=bool(settings.qwen_api_2_key.strip()),
        api_1_model=settings.qwen_api_1_model,
        api_2_model=settings.qwen_api_2_model,
    )


@router.get("", response_model=RuntimeSettingsOut)
def get_runtime_settings(db: Session = Depends(get_db)):
    return _build_settings_out(db)


@router.patch("", response_model=RuntimeSettingsOut)
def update_runtime_settings(payload: RuntimeSettingsUpdate, db: Session = Depends(get_db)):
    updates = payload.model_dump(exclude_none=True)
    for key, val in updates.items():
        row = db.get(AppSetting, key)
        if row is None:
            db.add(AppSetting(key=key, value={"val": val}))
        else:
            row.value = {"val": val}
    db.commit()
    return _build_settings_out(db)

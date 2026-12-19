from urllib.parse import urlparse

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import ApiProviderState, ApiUsageLog
from app.schemas import ApiProviderStatusOut, ApiStatusResponse
from app.services.pipeline import get_effective_runtime_config
from app.services.qwen_client import QwenFailoverClient

router = APIRouter(prefix="/api/status", tags=["api-status"])


@router.get("", response_model=ApiStatusResponse)
def get_api_status(db: Session = Depends(get_db)):
    settings = get_settings()
    client = QwenFailoverClient(settings=settings)
    client.ensure_provider_states(db)
    runtime_cfg = get_effective_runtime_config(db, settings)

    providers_out: list[ApiProviderStatusOut] = []
    for api_id in (1, 2):
        cfg = client.providers[api_id]
        state = db.get(ApiProviderState, api_id)
        assert state is not None
        parsed_url = urlparse(cfg.base_url)
        providers_out.append(
            ApiProviderStatusOut(
                api_id=api_id,
                label=cfg.label,
                configured=cfg.is_configured,
                model_id=cfg.model,
                base_url_host=parsed_url.netloc or cfg.base_url,
                is_paid_marked=cfg.is_paid,
                free_token_limit=cfg.free_token_limit,
                status=state.status,
                retry_after_until=state.retry_after_until,
                last_error=state.last_error,
                requests_total=state.requests_total,
                requests_success=state.requests_success,
                requests_failed=state.requests_failed,
                prompt_tokens_total=state.prompt_tokens_total,
                completion_tokens_total=state.completion_tokens_total,
                total_tokens_total=state.total_tokens_total,
                last_used_at=state.last_used_at,
            )
        )

    logs = (
        db.query(ApiUsageLog)
        .order_by(ApiUsageLog.created_at.desc())
        .limit(50)
        .all()
    )

    return ApiStatusResponse(
        primary_api=2 if runtime_cfg["ai_primary_api"] == 2 else 1,
        failover_enabled=bool(runtime_cfg["ai_failover_enabled"]),
        free_quota_only=bool(runtime_cfg["free_quota_only"]),
        shared_quota_notice=(
            "Important: Two API keys from the same provider account may share quota. "
            "API 2 must be an independent provider account or independently provisioned service; "
            "two keys do not double free usage."
        ),
        providers=providers_out,
        recent_logs=logs,
    )

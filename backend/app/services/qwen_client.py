import base64
import json
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Literal

import httpx
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import ApiProviderState, ApiUsageLog


@dataclass(frozen=True)
class QwenProviderConfig:
    api_id: Literal[1, 2]
    label: str
    api_key: str
    base_url: str
    model: str
    free_token_limit: int
    is_paid: bool

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key.strip() and self.base_url.strip() and self.model.strip())


@dataclass
class QwenRecognitionResult:
    api_id: Literal[1, 2]
    failover_occurred: bool
    failover_reason: str | None
    content: str
    structured_blocks: list[dict[str, Any]]
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class AllApisUnavailableError(Exception):
    """Raised when neither API 1 nor API 2 can serve the request."""

    def __init__(self, message: str, reason_code: str = "paused_unavailable"):
        super().__init__(message)
        self.reason_code = reason_code


class ProviderCallError(Exception):
    """Internal exception representing a single provider attempt failure."""

    def __init__(
        self,
        message: str,
        error_type: str,
        status_code: int | None = None,
        retry_after_seconds: int | None = None,
    ):
        super().__init__(message)
        self.error_type = error_type
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds


def parse_retry_after(header_value: str | None) -> int | None:
    if not header_value:
        return None
    header_value = header_value.strip()
    if header_value.isdigit():
        return max(1, int(header_value))
    try:
        dt = parsedate_to_datetime(header_value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = int((dt - datetime.now(timezone.utc)).total_seconds())
        return max(1, delta)
    except Exception:
        return None


def _classify_http_error(status_code: int, body_text: str, retry_after: int | None) -> ProviderCallError:
    lowered = body_text.lower()
    if status_code == 429 or "rate limit" in lowered or "throttling" in lowered:
        return ProviderCallError(
            f"Rate limited (HTTP {status_code})",
            error_type="rate_limited",
            status_code=status_code,
            retry_after_seconds=retry_after or 60,
        )
    if (
        status_code in (402, 403)
        or "quota" in lowered
        or "insufficient_quota" in lowered
        or "arrearage" in lowered
        or "allocationquota" in lowered
    ):
        return ProviderCallError(
            f"Quota exhausted or billing required (HTTP {status_code})",
            error_type="quota_exhausted",
            status_code=status_code,
            retry_after_seconds=retry_after,
        )
    if status_code in (401,):
        return ProviderCallError(
            "Authentication failed for provider (check API key)",
            error_type="auth_error",
            status_code=status_code,
        )
    return ProviderCallError(
        f"Provider HTTP error {status_code}",
        error_type="unavailable",
        status_code=status_code,
        retry_after_seconds=retry_after,
    )


def _extract_json_blocks(raw_text: str) -> list[dict[str, Any]]:
    """Parse structured JSON blocks from Qwen-VL-OCR response if present, else wrap as text."""
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and isinstance(parsed.get("blocks"), list):
            return parsed["blocks"]
        if isinstance(parsed, list):
            return [b for b in parsed if isinstance(b, dict)]
    except Exception:
        pass
    return [{"type": "text", "content": raw_text, "latex": "", "uncertain": False}]


class QwenFailoverClient:
    """Strict two-API Qwen-VL-OCR client with automatic failover, Retry-After, and free-quota guard."""

    SYSTEM_PROMPT = (
        "You are a mathematical OCR assistant for blind and low-vision students. "
        "Transcribe the page image accurately in reading order. "
        "Return ONLY valid JSON with key 'blocks': an array of objects, each having: "
        "{'type': 'heading'|'text'|'math_block'|'math_inline', 'content': string, "
        "'latex': string (valid LaTeX without $ delimiters for math), "
        "'uncertain': boolean, 'uncertainty_note': string}. "
        "If any symbol, subscript, superscript, fraction, or integral is blurry or ambiguous, "
        "set 'uncertain': true and explain why in 'uncertainty_note'. Never guess silently."
    )

    def __init__(
        self,
        settings: Settings,
        http_client: httpx.Client | None = None,
    ):
        self.settings = settings
        self.http_client = http_client or httpx.Client(timeout=45.0)
        self.providers: dict[Literal[1, 2], QwenProviderConfig] = {
            1: QwenProviderConfig(
                api_id=1,
                label="API 1 (Primary Qwen-VL-OCR)",
                api_key=settings.qwen_api_1_key,
                base_url=settings.qwen_api_1_base_url,
                model=settings.qwen_api_1_model,
                free_token_limit=settings.qwen_api_1_free_token_limit,
                is_paid=settings.qwen_api_1_is_paid,
            ),
            2: QwenProviderConfig(
                api_id=2,
                label="API 2 (Secondary Qwen-VL-OCR)",
                api_key=settings.qwen_api_2_key,
                base_url=settings.qwen_api_2_base_url,
                model=settings.qwen_api_2_model,
                free_token_limit=settings.qwen_api_2_free_token_limit,
                is_paid=settings.qwen_api_2_is_paid,
            ),
        }

    def ensure_provider_states(self, db: Session) -> None:
        for api_id, cfg in self.providers.items():
            state = db.get(ApiProviderState, api_id)
            if state is None:
                state = ApiProviderState(
                    api_id=api_id,
                    label=cfg.label,
                    status="healthy" if cfg.is_configured else "unconfigured",
                )
                db.add(state)
            elif not cfg.is_configured:
                state.status = "unconfigured"
            elif state.status == "unconfigured" and cfg.is_configured:
                state.status = "healthy"
        db.commit()

    def _ordered_api_ids(self, primary_api: Literal[1, 2], failover_enabled: bool) -> list[Literal[1, 2]]:
        secondary: Literal[1, 2] = 2 if primary_api == 1 else 1
        if failover_enabled:
            return [primary_api, secondary]
        return [primary_api]

    def _check_provider_eligible(
        self,
        cfg: QwenProviderConfig,
        state: ApiProviderState,
        free_quota_only: bool,
    ) -> str | None:
        """Returns an error_type string if provider cannot be called, else None."""
        if not cfg.is_configured:
            return "unconfigured"
        if free_quota_only and cfg.is_paid:
            return "paid_blocked"
        if free_quota_only and cfg.free_token_limit > 0 and state.total_tokens_total >= cfg.free_token_limit:
            state.status = "quota_exhausted"
            state.last_error = f"Free token limit ({cfg.free_token_limit}) reached."
            return "quota_exhausted"
        if state.retry_after_until is not None:
            retry_until = state.retry_after_until
            if retry_until.tzinfo is None:
                retry_until = retry_until.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) < retry_until:
                return "rate_limited"
            state.retry_after_until = None
            if state.status == "rate_limited":
                state.status = "healthy"
        return None

    def _call_single_provider(
        self,
        cfg: QwenProviderConfig,
        image_path: Path,
        extracted_text_hint: str,
    ) -> tuple[str, int, int, int]:
        image_bytes = image_path.read_bytes()
        b64_image = base64.b64encode(image_bytes).decode("ascii")
        endpoint = f"{cfg.base_url.rstrip('/')}/chat/completions"

        user_text = "Extract all text and mathematical equations from this page image as structured JSON."
        if extracted_text_hint.strip():
            user_text += f"\n\nReference local text extraction (verify against image):\n{extracted_text_hint[:1500]}"

        payload = {
            "model": cfg.model,
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_image}"}},
                        {"type": "text", "text": user_text},
                    ],
                },
            ],
            "temperature": 0.1,
        }
        headers = {
            "Authorization": f"Bearer {cfg.api_key}",
            "Content-Type": "application/json",
        }

        try:
            resp = self.http_client.post(endpoint, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise ProviderCallError("Request timed out", error_type="timeout") from exc
        except httpx.RequestError as exc:
            raise ProviderCallError(f"Network error: {type(exc).__name__}", error_type="unavailable") from exc

        retry_after = parse_retry_after(resp.headers.get("Retry-After"))
        if resp.status_code >= 400:
            raise _classify_http_error(resp.status_code, resp.text[:500], retry_after)

        try:
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            prompt_tokens = int(usage.get("prompt_tokens", 0))
            completion_tokens = int(usage.get("completion_tokens", 0))
            total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens))
            return content, prompt_tokens, completion_tokens, total_tokens
        except Exception as exc:
            raise ProviderCallError(
                f"Incompatible response format: {type(exc).__name__}",
                error_type="invalid_response",
                status_code=resp.status_code,
            ) from exc

    def recognize_page(
        self,
        db: Session,
        job_id: str,
        page_number: int,
        image_path: Path,
        extracted_text_hint: str,
        primary_api: Literal[1, 2],
        failover_enabled: bool,
        free_quota_only: bool,
    ) -> QwenRecognitionResult:
        self.ensure_provider_states(db)
        order = self._ordered_api_ids(primary_api, failover_enabled)

        failover_occurred = False
        failover_reason: str | None = None
        last_reason_code = "paused_unavailable"
        errors: list[str] = []

        for idx, api_id in enumerate(order):
            cfg = self.providers[api_id]
            state = db.get(ApiProviderState, api_id)
            assert state is not None

            ineligible = self._check_provider_eligible(cfg, state, free_quota_only)
            if ineligible is not None:
                msg = f"API {api_id} skipped ({ineligible})"
                errors.append(msg)
                if ineligible in ("quota_exhausted", "paid_blocked"):
                    last_reason_code = "paused_quota"
                if idx == 0 and len(order) > 1:
                    failover_occurred = True
                    failover_reason = msg
                db.commit()
                continue

            start_ms = int(time.monotonic() * 1000)
            state.requests_total += 1
            state.last_used_at = datetime.now(timezone.utc)

            try:
                content, p_tok, c_tok, t_tok = self._call_single_provider(cfg, image_path, extracted_text_hint)
                latency_ms = max(1, int(time.monotonic() * 1000) - start_ms)

                state.status = "healthy"
                state.last_error = None
                state.requests_success += 1
                state.prompt_tokens_total += p_tok
                state.completion_tokens_total += c_tok
                state.total_tokens_total += t_tok

                db.add(
                    ApiUsageLog(
                        job_id=job_id,
                        api_id=api_id,
                        page_number=page_number,
                        status_code=200,
                        success=True,
                        failover_triggered=failover_occurred,
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        total_tokens=t_tok,
                        latency_ms=latency_ms,
                    )
                )
                db.commit()

                return QwenRecognitionResult(
                    api_id=api_id,
                    failover_occurred=failover_occurred,
                    failover_reason=failover_reason,
                    content=content,
                    structured_blocks=_extract_json_blocks(content),
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    total_tokens=t_tok,
                )

            except ProviderCallError as err:
                latency_ms = max(1, int(time.monotonic() * 1000) - start_ms)
                state.requests_failed += 1
                state.last_error = str(err)
                state.status = err.error_type
                if err.retry_after_seconds:
                    state.retry_after_until = datetime.now(timezone.utc) + timedelta(
                        seconds=err.retry_after_seconds
                    )
                if err.error_type == "quota_exhausted":
                    last_reason_code = "paused_quota"

                db.add(
                    ApiUsageLog(
                        job_id=job_id,
                        api_id=api_id,
                        page_number=page_number,
                        status_code=err.status_code,
                        success=False,
                        failover_triggered=(idx == 0 and len(order) > 1),
                        error_type=err.error_type,
                        retry_after_seconds=err.retry_after_seconds,
                        latency_ms=latency_ms,
                    )
                )
                db.commit()

                errors.append(f"API {api_id}: {err}")
                if idx == 0 and len(order) > 1:
                    failover_occurred = True
                    failover_reason = f"API {api_id} failed ({err.error_type}): {err}"

        raise AllApisUnavailableError(
            "Both Qwen-VL-OCR APIs are unavailable: " + "; ".join(errors),
            reason_code=last_reason_code,
        )

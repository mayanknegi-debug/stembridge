from pathlib import Path
import httpx
import pytest

from app.models import ApiProviderState
from app.services.qwen_client import AllApisUnavailableError, QwenFailoverClient


def _make_dummy_png(tmp_path: Path) -> Path:
    img = tmp_path / "page.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    return img


def test_failover_from_api1_rate_limit_to_api2(db_session, test_settings, tmp_path: Path):
    img = _make_dummy_png(tmp_path)

    def handler(request: httpx.Request) -> httpx.Response:
        if "api1.example.test" in str(request.url):
            return httpx.Response(429, headers={"Retry-After": "120"}, json={"error": "rate limit"})
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '{"blocks":[{"type":"math_block","content":"x^2","latex":"x^2","uncertain":false,"uncertainty_note":""}]}'
                        }
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 25, "total_tokens": 125},
            },
        )

    client = QwenFailoverClient(test_settings, http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    res = client.recognize_page(
        db=db_session,
        job_id="job-1",
        page_number=1,
        image_path=img,
        extracted_text_hint="x^2",
        primary_api=1,
        failover_enabled=True,
        free_quota_only=True,
    )

    assert res.api_id == 2
    assert res.failover_occurred is True
    assert "rate_limited" in (res.failover_reason or "")
    assert res.total_tokens == 125

    state1 = db_session.get(ApiProviderState, 1)
    state2 = db_session.get(ApiProviderState, 2)
    assert state1.status == "rate_limited"
    assert state1.retry_after_until is not None
    assert state2.status == "healthy"
    assert state2.total_tokens_total == 125


def test_free_quota_only_blocks_paid_provider(db_session, test_settings, tmp_path: Path):
    img = _make_dummy_png(tmp_path)
    paid_settings = test_settings.model_copy(update={"qwen_api_1_is_paid": True})

    def handler(request: httpx.Request) -> httpx.Response:
        if "api1.example.test" in str(request.url):
            raise AssertionError("API 1 is marked paid and must NOT be called when FREE_QUOTA_ONLY=true")
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"blocks":[{"type":"text","content":"ok","latex":"","uncertain":false}]}'}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            },
        )

    client = QwenFailoverClient(paid_settings, http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    res = client.recognize_page(
        db=db_session,
        job_id="job-2",
        page_number=1,
        image_path=img,
        extracted_text_hint="",
        primary_api=1,
        failover_enabled=True,
        free_quota_only=True,
    )
    assert res.api_id == 2
    assert res.failover_occurred is True


def test_both_apis_unavailable_raises_for_pause_and_resume(db_session, test_settings, tmp_path: Path):
    img = _make_dummy_png(tmp_path)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="Service unavailable")

    client = QwenFailoverClient(test_settings, http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    with pytest.raises(AllApisUnavailableError) as exc_info:
        client.recognize_page(
            db=db_session,
            job_id="job-3",
            page_number=1,
            image_path=img,
            extracted_text_hint="",
            primary_api=1,
            failover_enabled=True,
            free_quota_only=True,
        )
    assert exc_info.value.reason_code == "paused_unavailable"

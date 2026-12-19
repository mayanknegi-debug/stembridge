from pathlib import Path
import pymupdf as fitz
import httpx
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import Base, create_db_engine
from app.main import app
from app.models import DocumentJob
from app.services.pipeline import run_document_pipeline
from app.services.qwen_client import QwenFailoverClient


def _create_sample_pdf(path: Path) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Quadratic Formula: x = (-b +- sqrt(b^2 - 4ac)) / 2a")
    doc.save(str(path))
    doc.close()
    return path


def test_api_health_status_and_upload_validation(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'api_test.db'}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("TEMP_DIR", str(tmp_path / "temp"))
    get_settings.cache_clear()

    with TestClient(app) as client:
        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        st = client.get("/api/status")
        assert st.status_code == 200
        data = st.json()
        assert len(data["providers"]) == 2
        assert "shared_quota_notice" in data

        # Reject upload without permission confirmation
        pdf_path = _create_sample_pdf(tmp_path / "sample.pdf")
        with open(pdf_path, "rb") as f:
            resp = client.post(
                "/api/documents/upload",
                files={"file": ("sample.pdf", f, "application/pdf")},
                data={"permission_confirmed": "false"},
            )
        assert resp.status_code == 400

        # Reject invalid non-PDF bytes
        resp_bad = client.post(
            "/api/documents/upload",
            files={"file": ("fake.pdf", b"NOT_A_PDF", "application/pdf")},
            data={"permission_confirmed": "true"},
        )
        assert resp_bad.status_code == 400


def test_pipeline_pause_and_resume_with_real_pdf(db_session, test_settings, tmp_path: Path):
    pdf_path = _create_sample_pdf(tmp_path / "math.pdf")
    job = DocumentJob(
        id="job-resume-1",
        filename="math.pdf",
        document_title="Math Sample",
        file_size_bytes=pdf_path.stat().st_size,
        file_sha256="abc123",
        stored_pdf_path=str(pdf_path),
        status="queued",
        total_pages=1,
        permission_confirmed=True,
    )
    db_session.add(job)
    db_session.commit()

    # First run: both APIs return 503 -> job pauses and preserves extracted page
    fail_client = QwenFailoverClient(
        test_settings,
        http_client=httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(503))),
    )
    paused_job = run_document_pipeline(db_session, "job-resume-1", test_settings, qwen_client=fail_client)
    assert paused_job.status == "paused_unavailable"
    assert paused_job.processed_pages == 0
    assert len(paused_job.pages) == 1

    # Second run (resume): API 1 recovers -> job completes
    ok_client = QwenFailoverClient(
        test_settings,
        http_client=httpx.Client(
            transport=httpx.MockTransport(
                lambda r: httpx.Response(
                    200,
                    json={
                        "choices": [
                            {
                                "message": {
                                    "content": '{"blocks":[{"type":"math_block","content":"Quadratic Formula","latex":"x = \\\\frac{-b \\\\pm \\\\sqrt{b^2 - 4ac}}{2a}","uncertain":false}]}'
                                }
                            }
                        ],
                        "usage": {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
                    },
                )
            )
        ),
    )
    done_job = run_document_pipeline(db_session, "job-resume-1", test_settings, qwen_client=ok_client)
    assert done_job.status == "completed"
    assert done_job.processed_pages == 1
    assert done_job.accessible_html is not None
    assert "<math" in done_job.accessible_html

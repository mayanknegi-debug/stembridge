import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, get_db
from app.models import DocumentJob
from app.schemas import DocumentJobDetail, DocumentJobSummary
from app.services.pdf_inspector import PdfValidationError, inspect_pdf_document, validate_pdf_bytes
from app.services.pipeline import get_effective_runtime_config, run_document_pipeline
from app.services.privacy import cleanup_job_temp_files

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _run_pipeline_in_background(job_id: str) -> None:
    settings = get_settings()
    db = SessionLocal()
    try:
        run_document_pipeline(db=db, job_id=job_id, settings=settings)
    finally:
        db.close()


@router.post("/upload", response_model=DocumentJobSummary, status_code=202)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    document_title: str = Form(default=""),
    permission_confirmed: bool = Form(default=False),
    db: Session = Depends(get_db),
):
    if not permission_confirmed:
        raise HTTPException(
            status_code=400,
            detail="You must confirm that you have permission to upload and process this document.",
        )

    settings = get_settings()
    raw_bytes = await file.read()

    try:
        sha256 = validate_pdf_bytes(raw_bytes, settings.max_upload_size_mb)
    except PdfValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job_id = str(uuid.uuid4())
    safe_name = Path(file.filename or "document.pdf").name
    upload_path = Path(settings.upload_dir) / f"{job_id}.pdf"
    upload_path.write_bytes(raw_bytes)

    try:
        inspection = inspect_pdf_document(
            pdf_path=upload_path,
            max_pages=settings.max_pdf_pages,
            fallback_title=document_title.strip() or Path(safe_name).stem,
        )
    except PdfValidationError as exc:
        upload_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    runtime_cfg = get_effective_runtime_config(db, settings)
    job = DocumentJob(
        id=job_id,
        filename=safe_name,
        document_title=document_title.strip() or inspection.title,
        file_size_bytes=len(raw_bytes),
        file_sha256=sha256,
        stored_pdf_path=str(upload_path),
        status="queued",
        current_stage="queued_for_processing",
        total_pages=inspection.page_count,
        processed_pages=0,
        free_quota_only_enforced=bool(runtime_cfg["free_quota_only"]),
        warnings=inspection.warnings,
        permission_confirmed=True,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(_run_pipeline_in_background, job.id)
    return job


@router.get("", response_model=list[DocumentJobSummary])
def list_documents(db: Session = Depends(get_db)):
    return (
        db.query(DocumentJob)
        .order_by(DocumentJob.created_at.desc())
        .limit(100)
        .all()
    )


@router.get("/{job_id}", response_model=DocumentJobDetail)
def get_document(job_id: str, db: Session = Depends(get_db)):
    job = db.get(DocumentJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Document job not found.")
    return job


@router.get("/{job_id}/html")
def download_accessible_html(job_id: str, download: bool = False, db: Session = Depends(get_db)):
    job = db.get(DocumentJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Document job not found.")
    if not job.accessible_html:
        raise HTTPException(status_code=409, detail="Accessible HTML is not yet available for this job.")

    headers = {}
    if download:
        safe_stem = Path(job.filename).stem.replace('"', "")
        headers["Content-Disposition"] = f'attachment; filename="{safe_stem}_accessible.html"'

    return Response(content=job.accessible_html, media_type="text/html; charset=utf-8", headers=headers)


@router.post("/{job_id}/resume", response_model=DocumentJobSummary, status_code=202)
def resume_document_job(
    job_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    job = db.get(DocumentJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Document job not found.")
    if job.status in ("completed", "completed_with_warnings"):
        raise HTTPException(status_code=400, detail="Job is already completed.")
    if job.status == "processing":
        return job

    job.status = "queued"
    job.error_message = None
    db.commit()
    db.refresh(job)

    background_tasks.add_task(_run_pipeline_in_background, job.id)
    return job


@router.delete("/{job_id}", status_code=204)
def delete_document_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(DocumentJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Document job not found.")
    settings = get_settings()
    if job.stored_pdf_path:
        Path(job.stored_pdf_path).unlink(missing_ok=True)
    cleanup_job_temp_files(Path(settings.temp_dir), job.id, db=None)
    db.delete(job)
    db.commit()
    return Response(status_code=204)

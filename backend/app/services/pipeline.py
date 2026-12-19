import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import AppSetting, DocumentJob, DocumentPage, MathRegion
from app.services.html_generator import generate_accessible_html
from app.services.math_converter import convert_and_verify_math
from app.services.ocr_adapters import detect_math_regions_from_text, run_local_ocr
from app.services.pdf_inspector import extract_and_render_pages, inspect_pdf_document
from app.services.privacy import cleanup_job_temp_files
from app.services.qwen_client import AllApisUnavailableError, QwenFailoverClient


def get_effective_runtime_config(db: Session, settings: Settings) -> dict[str, Any]:
    """Merge .env defaults with non-secret runtime overrides stored in AppSetting."""
    defaults: dict[str, Any] = {
        "ai_primary_api": settings.ai_primary_api,
        "ai_failover_enabled": settings.ai_failover_enabled,
        "free_quota_only": settings.free_quota_only,
        "auto_delete_temp_files": settings.auto_delete_temp_files,
        "temp_file_ttl_minutes": settings.temp_file_ttl_minutes,
    }
    rows = db.query(AppSetting).all()
    for row in rows:
        if row.key in defaults and isinstance(row.value, dict) and "val" in row.value:
            defaults[row.key] = row.value["val"]
    return defaults


def run_document_pipeline(
    db: Session,
    job_id: str,
    settings: Settings,
    qwen_client: QwenFailoverClient | None = None,
) -> DocumentJob:
    """Execute or resume the 10-stage PDF-to-Accessible-HTML pipeline for a job."""
    job = db.get(DocumentJob, job_id)
    if job is None:
        raise ValueError(f"Job {job_id} not found")

    client = qwen_client or QwenFailoverClient(settings=settings)
    runtime_cfg = get_effective_runtime_config(db, settings)
    primary_api: Literal[1, 2] = 2 if runtime_cfg["ai_primary_api"] == 2 else 1
    failover_enabled = bool(runtime_cfg["ai_failover_enabled"])
    free_quota_only = bool(runtime_cfg["free_quota_only"])

    job.status = "processing"
    job.error_message = None
    job.free_quota_only_enforced = free_quota_only
    db.commit()

    pdf_path = Path(job.stored_pdf_path or "")
    if not pdf_path.exists():
        job.status = "failed"
        job.error_message = "Source PDF file is no longer available on disk."
        db.commit()
        return job

    try:
        # Stage 2 & 3: Inspect & extract if pages are not yet persisted
        existing_pages = (
            db.query(DocumentPage)
            .filter(DocumentPage.job_id == job.id)
            .order_by(DocumentPage.page_number)
            .all()
        )
        if not existing_pages:
            job.current_stage = "document_inspection"
            db.commit()
            inspection = inspect_pdf_document(pdf_path, settings.max_pdf_pages, job.document_title)
            job.document_title = inspection.title
            job.total_pages = inspection.page_count
            if inspection.warnings:
                job.warnings = list(dict.fromkeys([*(job.warnings or []), *inspection.warnings]))

            job.current_stage = "digital_extraction_and_rendering"
            db.commit()
            inspected_pages = extract_and_render_pages(
                pdf_path=pdf_path,
                temp_dir=Path(settings.temp_dir),
                job_id=job.id,
            )

            for ip in inspected_pages:
                job.current_stage = "local_ocr_and_region_detection"
                ocr_res = run_local_ocr(ip.rendered_image_path, ip.page_type, ip.original_extracted_text)
                _ = detect_math_regions_from_text(ocr_res.text)

                page_row = DocumentPage(
                    job_id=job.id,
                    page_number=ip.page_number,
                    page_type=ip.page_type,
                    original_extracted_text=ip.original_extracted_text,
                    local_ocr_text=ocr_res.text,
                    ocr_engine_used=ocr_res.engine_used,
                    rendered_image_path=str(ip.rendered_image_path),
                    status="extracted",
                    warnings=list(dict.fromkeys([*ip.warnings, *ocr_res.warnings])),
                )
                db.add(page_row)
            db.commit()
            existing_pages = (
                db.query(DocumentPage)
                .filter(DocumentPage.job_id == job.id)
                .order_by(DocumentPage.page_number)
                .all()
            )

        # Stage 6-9: Qwen-VL-OCR recognition, MathML conversion, structural check, uncertainty
        pages_for_html: list[dict[str, Any]] = []
        total_uncertain = 0
        total_math = 0

        for page_row in existing_pages:
            if not page_row.ai_processed:
                job.current_stage = f"qwen_vl_ocr_page_{page_row.page_number}"
                db.commit()

                img_path = Path(page_row.rendered_image_path or "")
                if not img_path.exists():
                    # Re-render if temp image was cleaned before resume
                    rerendered = extract_and_render_pages(pdf_path, Path(settings.temp_dir), job.id)
                    for rr in rerendered:
                        if rr.page_number == page_row.page_number:
                            img_path = rr.rendered_image_path
                            page_row.rendered_image_path = str(img_path)
                            break

                try:
                    rec = client.recognize_page(
                        db=db,
                        job_id=job.id,
                        page_number=page_row.page_number,
                        image_path=img_path,
                        extracted_text_hint=page_row.local_ocr_text or page_row.original_extracted_text,
                        primary_api=primary_api,
                        failover_enabled=failover_enabled,
                        free_quota_only=free_quota_only,
                    )
                except AllApisUnavailableError as exc:
                    job.status = exc.reason_code
                    job.current_stage = f"paused_at_page_{page_row.page_number}"
                    job.error_message = str(exc)
                    job.active_api_id = None
                    db.commit()
                    return job

                job.active_api_id = rec.api_id
                if rec.failover_occurred:
                    job.failover_occurred = True
                    job.failover_reason = rec.failover_reason
                job.prompt_tokens_used += rec.prompt_tokens
                job.completion_tokens_used += rec.completion_tokens
                job.total_tokens_used += rec.total_tokens

                # Convert math blocks and persist MathRegion records
                processed_blocks: list[dict[str, Any]] = []
                region_idx = 0
                for blk in rec.structured_blocks:
                    btype = str(blk.get("type", "text"))
                    content = str(blk.get("content", ""))
                    latex = str(blk.get("latex", "")).strip()
                    ai_uncertain = bool(blk.get("uncertain", False))
                    uncertainty_note = str(blk.get("uncertainty_note", ""))

                    if btype in ("math_block", "math_inline") or latex:
                        region_idx += 1
                        display_mode = "inline" if btype == "math_inline" else "block"
                        conv = convert_and_verify_math(
                            latex=latex or content,
                            display_mode=display_mode,
                            ai_uncertain=ai_uncertain,
                            ai_uncertainty_note=uncertainty_note,
                            original_extracted_text=page_row.original_extracted_text if len(rec.structured_blocks) == 1 else content,
                        )
                        db.add(
                            MathRegion(
                                job_id=job.id,
                                page_number=page_row.page_number,
                                region_order=region_idx,
                                display_mode=display_mode,
                                original_extracted_text=content or page_row.original_extracted_text,
                                ai_latex=conv.latex,
                                mathml=conv.mathml,
                                structural_valid=conv.structural_valid,
                                is_uncertain=conv.is_uncertain,
                                confidence=conv.confidence,
                                uncertainty_reasons=conv.uncertainty_reasons,
                                api_used=rec.api_id,
                            )
                        )
                        processed_blocks.append(
                            {
                                "type": btype if btype in ("math_block", "math_inline") else "math_block",
                                "content": content,
                                "latex": conv.latex,
                                "mathml": conv.mathml,
                                "is_uncertain": conv.is_uncertain,
                                "uncertainty_reasons": conv.uncertainty_reasons,
                                "original_extracted_text": content or page_row.original_extracted_text,
                            }
                        )
                    else:
                        processed_blocks.append(
                            {
                                "type": btype,
                                "content": content,
                                "latex": "",
                                "mathml": "",
                                "is_uncertain": ai_uncertain,
                                "uncertainty_reasons": [uncertainty_note] if uncertainty_note else [],
                            }
                        )

                page_row.ai_interpreted_text = json.dumps(processed_blocks)
                page_row.ai_processed = True
                page_row.ai_api_used = rec.api_id
                page_row.status = "ai_done"
                job.processed_pages += 1
                db.commit()
            else:
                try:
                    processed_blocks = json.loads(page_row.ai_interpreted_text or "[]")
                except Exception:
                    processed_blocks = [{"type": "text", "content": page_row.ai_interpreted_text or ""}]

            for blk in processed_blocks:
                if blk.get("type") in ("math_block", "math_inline") or blk.get("latex"):
                    total_math += 1
                    if blk.get("is_uncertain"):
                        total_uncertain += 1

            pages_for_html.append(
                {
                    "page_number": page_row.page_number,
                    "page_type": page_row.page_type,
                    "original_extracted_text": page_row.original_extracted_text,
                    "blocks": processed_blocks,
                }
            )

        # Stage 10: Accessible HTML Generation
        job.current_stage = "accessible_html_generation"
        db.commit()
        accessible_html = generate_accessible_html(
            document_title=job.document_title,
            pages_data=pages_for_html,
            total_uncertain=total_uncertain,
            failover_occurred=job.failover_occurred,
        )

        job.accessible_html = accessible_html
        job.math_regions_count = total_math
        job.uncertain_count = total_uncertain
        job.status = "completed_with_warnings" if (total_uncertain > 0 or job.warnings) else "completed"
        job.current_stage = "completed"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

        if runtime_cfg["auto_delete_temp_files"]:
            cleanup_job_temp_files(Path(settings.temp_dir), job.id, db=db)

        return job

    except Exception as exc:
        job.status = "failed"
        job.error_message = f"Pipeline error: {type(exc).__name__}: {exc}"
        db.commit()
        return job

from datetime import datetime, timezone
from typing import Any
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DocumentJob(Base):
    """Represents a PDF-to-Accessible-HTML conversion job with checkpointing."""

    __tablename__ = "document_jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    document_title: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    stored_pdf_path: Mapped[str | None] = mapped_column(String(512), nullable=True)

    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    current_stage: Mapped[str] = mapped_column(String(64), default="upload_validation")
    total_pages: Mapped[int] = mapped_column(Integer, default=0)
    processed_pages: Mapped[int] = mapped_column(Integer, default=0)

    active_api_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    failover_occurred: Mapped[bool] = mapped_column(Boolean, default=False)
    failover_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    free_quota_only_enforced: Mapped[bool] = mapped_column(Boolean, default=True)

    prompt_tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens_used: Mapped[int] = mapped_column(Integer, default=0)

    math_regions_count: Mapped[int] = mapped_column(Integer, default=0)
    uncertain_count: Mapped[int] = mapped_column(Integer, default=0)

    warnings: Mapped[list[str]] = mapped_column(JSON, default=list)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessible_html: Mapped[str | None] = mapped_column(Text, nullable=True)

    temp_cleaned: Mapped[bool] = mapped_column(Boolean, default=False)
    permission_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    pages: Mapped[list["DocumentPage"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="DocumentPage.page_number",
    )
    math_regions: Mapped[list["MathRegion"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="MathRegion.page_number, MathRegion.region_order",
    )


class DocumentPage(Base):
    """Per-page extracted data and AI checkpoint for pause/resume."""

    __tablename__ = "document_pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("document_jobs.id", ondelete="CASCADE"), index=True)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    page_type: Mapped[str] = mapped_column(String(24), default="digital")  # digital | scanned | mixed

    # Original extracted content preserved separately from AI interpretation
    original_extracted_text: Mapped[str] = mapped_column(Text, default="")
    local_ocr_text: Mapped[str] = mapped_column(Text, default="")
    ocr_engine_used: Mapped[str] = mapped_column(String(64), default="pymupdf")

    ai_interpreted_text: Mapped[str] = mapped_column(Text, default="")
    ai_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_api_used: Mapped[int | None] = mapped_column(Integer, nullable=True)

    rendered_image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    warnings: Mapped[list[str]] = mapped_column(JSON, default=list)

    job: Mapped["DocumentJob"] = relationship(back_populates="pages")


class MathRegion(Base):
    """Individual mathematical expression/region with original text, AI LaTeX, MathML, and uncertainty."""

    __tablename__ = "math_regions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("document_jobs.id", ondelete="CASCADE"), index=True)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    region_order: Mapped[int] = mapped_column(Integer, default=0)

    display_mode: Mapped[str] = mapped_column(String(16), default="block")  # inline | block
    original_extracted_text: Mapped[str] = mapped_column(Text, default="")
    ai_latex: Mapped[str] = mapped_column(Text, default="")
    mathml: Mapped[str] = mapped_column(Text, default="")

    structural_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    is_uncertain: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    uncertainty_reasons: Mapped[list[str]] = mapped_column(JSON, default=list)

    api_used: Mapped[int | None] = mapped_column(Integer, nullable=True)

    job: Mapped["DocumentJob"] = relationship(back_populates="math_regions")


class ApiProviderState(Base):
    """Independent health, quota, and usage state for API 1 and API 2."""

    __tablename__ = "api_provider_states"

    api_id: Mapped[int] = mapped_column(Integer, primary_key=True)  # Strictly 1 or 2
    label: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="unconfigured")
    retry_after_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    requests_total: Mapped[int] = mapped_column(Integer, default=0)
    requests_success: Mapped[int] = mapped_column(Integer, default=0)
    requests_failed: Mapped[int] = mapped_column(Integer, default=0)

    prompt_tokens_total: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens_total: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens_total: Mapped[int] = mapped_column(Integer, default=0)

    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ApiUsageLog(Base):
    """Audit trail of every Qwen-VL-OCR API request and failover event."""

    __tablename__ = "api_usage_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    api_id: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 or 2
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)

    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    failover_triggered: Mapped[bool] = mapped_column(Boolean, default=False)
    error_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    retry_after_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AppSetting(Base):
    """Runtime-editable non-secret settings (never stores API keys)."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class MathRegionOut(BaseModel):
    id: int
    page_number: int
    region_order: int
    display_mode: str
    original_extracted_text: str
    ai_latex: str
    mathml: str
    structural_valid: bool
    is_uncertain: bool
    confidence: float
    uncertainty_reasons: list[str]
    api_used: int | None

    model_config = {"from_attributes": True}


class DocumentPageOut(BaseModel):
    id: int
    page_number: int
    page_type: str
    original_extracted_text: str
    local_ocr_text: str
    ocr_engine_used: str
    ai_interpreted_text: str
    ai_processed: bool
    ai_api_used: int | None
    status: str
    warnings: list[str]

    model_config = {"from_attributes": True}


class DocumentJobSummary(BaseModel):
    id: str
    filename: str
    document_title: str
    file_size_bytes: int
    status: str
    current_stage: str
    total_pages: int
    processed_pages: int
    active_api_id: int | None
    failover_occurred: bool
    failover_reason: str | None
    free_quota_only_enforced: bool
    prompt_tokens_used: int
    completion_tokens_used: int
    total_tokens_used: int
    math_regions_count: int
    uncertain_count: int
    warnings: list[str]
    error_message: str | None
    temp_cleaned: bool
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class DocumentJobDetail(DocumentJobSummary):
    accessible_html: str | None
    pages: list[DocumentPageOut] = Field(default_factory=list)
    math_regions: list[MathRegionOut] = Field(default_factory=list)


class ApiProviderStatusOut(BaseModel):
    api_id: Literal[1, 2]
    label: str
    configured: bool
    model_id: str
    base_url_host: str
    is_paid_marked: bool
    free_token_limit: int
    status: str
    retry_after_until: datetime | None
    last_error: str | None
    requests_total: int
    requests_success: int
    requests_failed: int
    prompt_tokens_total: int
    completion_tokens_total: int
    total_tokens_total: int
    last_used_at: datetime | None


class ApiUsageLogOut(BaseModel):
    id: int
    job_id: str | None
    api_id: int
    page_number: int | None
    status_code: int | None
    success: bool
    failover_triggered: bool
    error_type: str | None
    retry_after_seconds: int | None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ApiStatusResponse(BaseModel):
    primary_api: Literal[1, 2]
    failover_enabled: bool
    free_quota_only: bool
    shared_quota_notice: str
    providers: list[ApiProviderStatusOut]
    recent_logs: list[ApiUsageLogOut]


class RuntimeSettingsOut(BaseModel):
    ai_primary_api: Literal[1, 2]
    ai_failover_enabled: bool
    free_quota_only: bool
    auto_delete_temp_files: bool
    temp_file_ttl_minutes: int
    max_upload_size_mb: int
    max_pdf_pages: int
    api_1_configured: bool
    api_2_configured: bool
    api_1_model: str
    api_2_model: str


class RuntimeSettingsUpdate(BaseModel):
    ai_primary_api: Literal[1, 2] | None = None
    ai_failover_enabled: bool | None = None
    free_quota_only: bool | None = None
    auto_delete_temp_files: bool | None = None
    temp_file_ttl_minutes: int | None = Field(default=None, ge=1, le=1440)

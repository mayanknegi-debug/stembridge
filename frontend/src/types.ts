export interface MathRegion {
  id: number;
  page_number: number;
  region_order: number;
  display_mode: string;
  original_extracted_text: string;
  ai_latex: string;
  mathml: string;
  structural_valid: boolean;
  is_uncertain: boolean;
  confidence: number;
  uncertainty_reasons: string[];
  api_used: number | null;
}

export interface DocumentPage {
  id: number;
  page_number: number;
  page_type: string;
  original_extracted_text: string;
  local_ocr_text: string;
  ocr_engine_used: string;
  ai_interpreted_text: string;
  ai_processed: boolean;
  ai_api_used: number | null;
  status: string;
  warnings: string[];
}

export interface DocumentJobSummary {
  id: string;
  filename: string;
  document_title: string;
  file_size_bytes: number;
  status: string;
  current_stage: string;
  total_pages: number;
  processed_pages: number;
  active_api_id: number | null;
  failover_occurred: boolean;
  failover_reason: string | null;
  free_quota_only_enforced: boolean;
  prompt_tokens_used: number;
  completion_tokens_used: number;
  total_tokens_used: number;
  math_regions_count: number;
  uncertain_count: number;
  warnings: string[];
  error_message: string | null;
  temp_cleaned: boolean;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface DocumentJobDetail extends DocumentJobSummary {
  accessible_html: string | null;
  pages: DocumentPage[];
  math_regions: MathRegion[];
}

export interface ApiProviderStatus {
  api_id: 1 | 2;
  label: string;
  configured: boolean;
  model_id: string;
  base_url_host: string;
  is_paid_marked: boolean;
  free_token_limit: number;
  status: string;
  retry_after_until: string | null;
  last_error: string | null;
  requests_total: number;
  requests_success: number;
  requests_failed: number;
  prompt_tokens_total: number;
  completion_tokens_total: number;
  total_tokens_total: number;
  last_used_at: string | null;
}

export interface ApiUsageLog {
  id: number;
  job_id: string | null;
  api_id: number;
  page_number: number | null;
  status_code: number | null;
  success: boolean;
  failover_triggered: boolean;
  error_type: string | null;
  retry_after_seconds: number | null;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  latency_ms: number;
  created_at: string;
}

export interface ApiStatusResponse {
  primary_api: 1 | 2;
  failover_enabled: boolean;
  free_quota_only: boolean;
  shared_quota_notice: string;
  providers: ApiProviderStatus[];
  recent_logs: ApiUsageLog[];
}

export interface RuntimeSettings {
  ai_primary_api: 1 | 2;
  ai_failover_enabled: boolean;
  free_quota_only: boolean;
  auto_delete_temp_files: boolean;
  temp_file_ttl_minutes: number;
  max_upload_size_mb: number;
  max_pdf_pages: number;
  api_1_configured: boolean;
  api_2_configured: boolean;
  api_1_model: string;
  api_2_model: string;
}

export interface RuntimeSettingsUpdate {
  ai_primary_api?: 1 | 2;
  ai_failover_enabled?: boolean;
  free_quota_only?: boolean;
  auto_delete_temp_files?: boolean;
  temp_file_ttl_minutes?: number;
}

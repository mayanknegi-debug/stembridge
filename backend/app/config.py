from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables / .env file.
    
    Enforces the strict two-API Qwen-VL-OCR architecture and privacy controls.
    API keys are NEVER serialized to frontend responses.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_env: str = Field(default="development", alias="APP_ENV")
    database_url: str = Field(
        default="sqlite:///./backend/data/stembridge.db",
        alias="DATABASE_URL",
    )
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    # AI API 1 — Primary Qwen-VL-OCR provider
    qwen_api_1_key: str = Field(default="", alias="QWEN_API_1_KEY")
    qwen_api_1_base_url: str = Field(
        default="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        alias="QWEN_API_1_BASE_URL",
    )
    qwen_api_1_model: str = Field(default="qwen-vl-ocr", alias="QWEN_API_1_MODEL")
    qwen_api_1_free_token_limit: int = Field(default=0, alias="QWEN_API_1_FREE_TOKEN_LIMIT")
    qwen_api_1_is_paid: bool = Field(default=False, alias="QWEN_API_1_IS_PAID")

    # AI API 2 — Secondary Qwen-VL-OCR provider
    qwen_api_2_key: str = Field(default="", alias="QWEN_API_2_KEY")
    qwen_api_2_base_url: str = Field(
        default="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        alias="QWEN_API_2_BASE_URL",
    )
    qwen_api_2_model: str = Field(default="qwen-vl-ocr", alias="QWEN_API_2_MODEL")
    qwen_api_2_free_token_limit: int = Field(default=0, alias="QWEN_API_2_FREE_TOKEN_LIMIT")
    qwen_api_2_is_paid: bool = Field(default=False, alias="QWEN_API_2_IS_PAID")

    # Failover & Quota Controls
    ai_primary_api: Literal[1, 2] = Field(default=1, alias="AI_PRIMARY_API")
    ai_failover_enabled: bool = Field(default=True, alias="AI_FAILOVER_ENABLED")
    free_quota_only: bool = Field(default=True, alias="FREE_QUOTA_ONLY")

    # Privacy, Security & File Limits
    max_upload_size_mb: int = Field(default=25, alias="MAX_UPLOAD_SIZE_MB")
    max_pdf_pages: int = Field(default=50, alias="MAX_PDF_PAGES")
    temp_file_ttl_minutes: int = Field(default=60, alias="TEMP_FILE_TTL_MINUTES")
    auto_delete_temp_files: bool = Field(default=True, alias="AUTO_DELETE_TEMP_FILES")
    upload_dir: str = Field(default="./backend/data/uploads", alias="UPLOAD_DIR")
    temp_dir: str = Field(default="./backend/data/temp", alias="TEMP_DIR")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def ensure_directories(self) -> None:
        Path(self.upload_dir).mkdir(parents=True, exist_ok=True)
        Path(self.temp_dir).mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///"):
            db_path = Path(self.database_url.replace("sqlite:///", ""))
            db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings

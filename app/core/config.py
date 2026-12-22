"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for InterviewAI."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="InterviewAI", alias="APP_NAME")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=False, alias="DEBUG")
    secret_key: str = Field(
        default="dev-only-change-me-to-a-long-random-secret-key",
        alias="SECRET_KEY",
    )
    database_url: str = Field(
        default="sqlite:///./interviewai.db",
        alias="DATABASE_URL",
    )
    cors_origins: str = Field(
        default="http://localhost:8000,http://127.0.0.1:8000",
        alias="CORS_ORIGINS",
    )

    # Groq LLM configuration
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    groq_model: str = Field(default="", alias="GROQ_MODEL")
    groq_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        alias="GROQ_BASE_URL",
    )
    groq_timeout_seconds: float = Field(default=45.0, ge=1.0, le=180.0, alias="GROQ_TIMEOUT_SECONDS")
    groq_max_retries: int = Field(default=2, ge=0, le=5, alias="GROQ_MAX_RETRIES")

    # Beyond Presence video avatar configuration
    beyond_presence_api_key: str = Field(default="", alias="BEYOND_PRESENCE_API_KEY")
    beyond_presence_base_url: str = Field(default="", alias="BEYOND_PRESENCE_BASE_URL")
    beyond_presence_avatar_id: str = Field(default="", alias="BEYOND_PRESENCE_AVATAR_ID")
    beyond_presence_timeout_seconds: float = Field(
        default=20.0, ge=1.0, le=120.0, alias="BEYOND_PRESENCE_TIMEOUT_SECONDS"
    )

    # Resume & interview limits
    max_resume_size_mb: int = Field(default=5, ge=1, le=25, alias="MAX_RESUME_SIZE_MB")
    max_resume_text_chars: int = Field(default=18000, ge=1000, le=100000, alias="MAX_RESUME_TEXT_CHARS")
    max_answer_length: int = Field(default=5000, ge=100, le=20000, alias="MAX_ANSWER_LENGTH")
    default_question_count: int = Field(default=6, ge=3, le=15, alias="DEFAULT_QUESTION_COUNT")
    max_followups_per_session: int = Field(default=3, ge=0, le=10, alias="MAX_FOLLOWUPS_PER_SESSION")
    session_retention_days: int = Field(default=30, ge=1, le=365, alias="SESSION_RETENTION_DAYS")
    delete_upload_after_extraction: bool = Field(
        default=True, alias="DELETE_UPLOAD_AFTER_EXTRACTION"
    )
    upload_dir: str = Field(default="uploads", alias="UPLOAD_DIR")
    rate_limit_requests_per_minute: int = Field(
        default=30, ge=5, le=1000, alias="RATE_LIMIT_REQUESTS_PER_MINUTE"
    )

    @property
    def max_resume_size_bytes(self) -> int:
        return self.max_resume_size_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path.resolve()

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key.strip() and self.groq_model.strip())

    @property
    def beyond_presence_configured(self) -> bool:
        return bool(self.beyond_presence_api_key.strip() and self.beyond_presence_base_url.strip())


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()

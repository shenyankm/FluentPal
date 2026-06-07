from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "FluentPal"
    app_url: str = "http://localhost:3000"
    log_level: str = "INFO"

    backend_cors_origins: str = "http://localhost:3000"
    jwt_secret: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    refresh_token_expire_days: int = 14

    session_cookie_name: str = "fluentpal_access"
    refresh_cookie_name: str = "fluentpal_refresh"
    session_cookie_domain: str | None = None
    session_cookie_secure: bool = False
    session_cookie_samesite: str = "lax"

    database_url: str = "postgresql+psycopg://fluentpal:fluentpal@localhost:5432/fluentpal"
    # Local/dev bootstrap: apply Alembic migrations on startup so the app is
    # runnable without a separate command. Set to false in production, where the
    # schema must be migrated explicitly via ``alembic upgrade head``.
    auto_migrate: bool = True
    redis_url: str | None = None
    rate_limit_per_minute: int = 600

    report_queue_name: str = "fluentpal:reports"
    report_worker_enabled: bool = False
    report_job_max_attempts: int = 3

    dashscope_api_key: str | None = Field(default=None, repr=False)
    aliyun_bailian_endpoint: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    aliyun_bailian_text_model: str = "qwen-plus"
    aliyun_bailian_speech_model: str = "qwen3-asr-flash-realtime"
    # Qwen3-ASR-Flash accepts inline base64 audio over the OpenAI-compatible
    # /chat/completions endpoint when ASR tuning is sent via top-level
    # ``asr_options``.
    aliyun_bailian_asr_model: str = "qwen3-asr-flash"
    aliyun_bailian_realtime_model: str = "qwen3.5-omni-flash-realtime"

    aliyun_oss_endpoint: str | None = None
    aliyun_oss_region: str | None = None
    aliyun_oss_bucket: str | None = None
    aliyun_oss_access_key_id: str | None = Field(default=None, repr=False)
    aliyun_oss_access_key_secret: str | None = Field(default=None, repr=False)
    aliyun_oss_public_base_url: str | None = None

    storage_root: str = "storage"
    max_upload_size_mb: int = 50

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]

    @property
    def bailian_api_key(self) -> str | None:
        return self.dashscope_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()

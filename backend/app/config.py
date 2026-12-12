from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./data/app.db"
    frontend_origin: str = "http://localhost:5173"
    log_level: str = "INFO"
    # Empty by default so the app (and its tests) import without a key. A capture
    # request without one fails with 502 from get_instructor_client.
    openrouter_api_key: str = ""
    openrouter_model: str = "qwen/qwen4-35b-a3b"
    openrouter_provider: str = "alibaba"
    max_video_seconds: int = 120
    # Empty by default so the app (and its tests) run without Langfuse keys.
    # Tracing is disabled until both keys are set; see app.tracing.
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_base_url: str = "https://cloud.langfuse.com"
    langfuse_environment: str = "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()

"""
Application configuration loaded from environment variables.
Uses pydantic-settings for validation and automatic .env loading.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # IBM watsonx.ai
    watsonx_api_key: str = ""
    watsonx_project_id: str = ""
    watsonx_url: str = "https://eu-gb.ml.cloud.ibm.com"
    granite_model_id: str = "meta-llama/llama-3-3-70b-instruct"
    embedding_model_id: str = "ibm/slate-125m-english-rtrvr"
    # Per-request IBM SDK timeout in milliseconds (60 s).  Applied server-side
    # via GenTextParamsMetaNames.TIME_LIMIT so a slow IBM endpoint is bounded
    # independently of the asyncio-level GENERATION_TIMEOUT_SECONDS wrapper.
    granite_time_limit_ms: int = 60_000
    # NOTE: eu-gb.ml.cloud.ibm.com is the London IBM Cloud Runtime endpoint.
    # Change WATSONX_URL in .env if your project is in a different region.

    # Application
    secret_key: str = "dev-secret-key-change-in-production"
    app_env: str = "development"
    frontend_url: str = "http://localhost:5173"

    # Database
    database_url: str = "sqlite+aiosqlite:///./preppilot.db"

    # File storage
    upload_dir: str = "./uploads"
    max_upload_mb: int = 5
    chroma_persist_path: str = "./chroma_db"

    # Dev / AI mock mode
    ai_mock_mode: bool = True

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() == "development"

    @property
    def watsonx_configured(self) -> bool:
        return bool(self.watsonx_api_key and self.watsonx_project_id)


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()

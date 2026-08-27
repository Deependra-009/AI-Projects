from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded exclusively from the environment."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AI Engineering Knowledge Assistant"
    app_env: str = "development"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+asyncpg://assistant:assistant@localhost:5432/knowledge_assistant"
    )
    redis_url: str = "redis://localhost:6379/0"
    storage_path: Path = Path("./uploads")
    cors_origins: str = "http://localhost:8501"
    log_level: str = "INFO"
    max_upload_size_bytes: int = 25 * 1024 * 1024
    embedding_provider: str = "hash"
    embedding_model: str = "text-embedding-3-small"
    vector_dimension: int = 256
    openai_api_key: SecretStr | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

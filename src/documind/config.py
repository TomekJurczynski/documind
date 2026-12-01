"""Application settings read from environment variables and .env."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

Threshold = Annotated[float, Field(ge=0.0, le=1.0)]


class Settings(BaseSettings):
    """Configuration of DocuMind; one field per variable in .env.example."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    anthropic_api_key: SecretStr

    database_url: str = "postgresql+asyncpg://documind:documind@localhost:5432/documind"

    classify_model: str = "claude-haiku-5-5"
    extract_model: str = "claude-sonnet-5-5"
    answer_model: str = "claude-sonnet-5-5"
    local_classifier: str = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
    embedding_model: str = "intfloat/multilingual-e5-base"
    embedding_dim: int = Field(default=768, gt=0)

    local_classifier_threshold: Threshold = 0.80
    ingest_concurrency: int = Field(default=5, gt=0)
    max_file_mb: int = Field(default=20, gt=0)
    chunk_tokens: int = Field(default=400, gt=0)
    chunk_overlap: int = Field(default=60, ge=0)
    retrieval_top_k: int = Field(default=6, gt=0)
    not_found_threshold: Threshold = 0.80
    agent_max_steps: int = Field(default=8, gt=0)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_json: bool = True


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings.

    Returns:
        Settings loaded once per process.
    """
    return Settings()

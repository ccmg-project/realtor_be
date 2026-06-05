"""Application configuration settings."""
from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Any, List, Optional, Union

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


load_dotenv()



def _split_comma(value: Union[str, List[str]]) -> List[str]:
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return []
        if stripped.startswith("["):
            import json
            return json.loads(stripped)
        return [item.strip() for item in stripped.split(",") if item.strip()]
    return value


class Settings(BaseSettings):
    app_name: str = "Realtor AI Copilot"
    app_version: str = "1.0.0"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    allowed_origins: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["*"])

    database_url: str = Field(default="sqlite+pysqlite:///./realtor_ai.db")
    jwt_secret_key: str = Field(...)
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    password_hash_scheme: str = "bcrypt"

    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.5-flash"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    llm_temperature: float = 0.2
    llm_max_retries: int = 3
    llm_retry_backoff_seconds: float = 1.5
    embedding_model: str = "models/gemini-embedding-2"

    qdrant_url: str = ""
    qdrant_api_key: str = ""
    qdrant_collection: str = "memories"
    mem0_llm_model: str = "gemini-2.5-flash"

    mail_user: str | None = None
    mail_password: str | None = None
    mail_host: str = "smtp.gmail.com"
    mail_port: int = 587
    reset_password_base_url: str = "http://localhost:3000"
    password_reset_token_expire_minutes: int = 30

    # Cloudinary Settings
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""

    model_config = SettingsConfigDict(case_sensitive=False)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: Any):
        return _split_comma(value)


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

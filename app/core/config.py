"""Application configuration settings."""
from functools import lru_cache
from typing import Annotated, List

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


load_dotenv()


class Settings(BaseSettings):
    app_name: str = "Realtor AI Copilot"
    app_version: str = "1.0.0"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    allowed_origins: Annotated[List[str], NoDecode] = Field(default_factory=lambda: ["*"])
    database_url: str = Field(default="sqlite+pysqlite:///./realtor_ai.db")
    jwt_secret_key: str = Field(..., description="Must be set via JWT_SECRET_KEY env var — no default allowed.")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    password_hash_scheme: str = "bcrypt"
    mail_user: str | None = None
    mail_password: str | None = None
    mail_host: str = "smtp.gmail.com"
    mail_port: int = 587
    reset_password_base_url: str = "http://localhost:3000"
    password_reset_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(case_sensitive=False)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value):
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

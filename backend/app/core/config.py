"""Application configuration managed via Pydantic Settings."""

import os
from functools import lru_cache
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_database_url() -> str:
    if os.environ.get("VERCEL"):
        return "sqlite:////tmp/preshield.db"
    return "postgresql://postgres:postgres@localhost:5432/preshield"


class Settings(BaseSettings):
    """Central application configuration settings loaded from environment or .env file."""

    APP_NAME: str = "PRE-SHIELD"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Literal["development", "testing", "staging", "production"] = "development"
    DATABASE_URL: str = _default_database_url()
    LOG_LEVEL: str = "INFO"
    API_V1_STR: str = "/api/v1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached instance of application settings."""
    return Settings()

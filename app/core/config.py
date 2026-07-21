"""
Application configuration.

Settings are loaded from environment variables (and a local .env file in
development) via pydantic-settings. Nothing in this module should contain
secrets by default -- see .env.example for the variables that must be set.
"""
from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App ---
    APP_NAME: str = "Todo List API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Database ---
    DATABASE_URL: str = "postgresql+asyncpg://todo_user:todo_password@db:5432/todo_db"
    DATABASE_URL_SYNC: str = "postgresql+asyncpg://todo_user:todo_password@localhost:5432/todo_db"

    # --- Security / JWT ---
    SECRET_KEY: str = "insecure-dev-secret-key-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- CORS ---
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # --- Rate limiting ---
    RATE_LIMIT_PER_MINUTE: int = 60

    @field_validator("CORS_ORIGINS")
    @classmethod
    def _validate_origins(cls, v: str) -> str:
        return v

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor -- avoids re-parsing env vars on every call."""
    return Settings()


settings = get_settings()

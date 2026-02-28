"""
app/core/config.py
Centralised settings loaded from environment / .env file.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ------------------------------------------------------------------ App
    APP_NAME: str = "VirtualBiz API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"          # development | staging | production
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # ------------------------------------------------------------------ Security
    SECRET_KEY: str                           # REQUIRED — set in .env
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    ENCRYPTION_KEY: str                       # REQUIRED — 32-byte Fernet key

    # ------------------------------------------------------------------ Database
    DATABASE_URL: str                         # REQUIRED — asyncpg connection string
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_ECHO: bool = False

    # ------------------------------------------------------------------ Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # ------------------------------------------------------------------ Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # ------------------------------------------------------------------ CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # ------------------------------------------------------------------ Budget
    DEFAULT_MONTHLY_BUDGET_CAP: float = 100.0
    BUDGET_ALERT_THRESHOLD_PCT: float = 80.0

    # ------------------------------------------------------------------ Execution Node
    NODE_HEARTBEAT_TIMEOUT_SECONDS: int = 120
    NODE_TASK_POLL_INTERVAL_SECONDS: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

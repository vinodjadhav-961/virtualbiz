"""
node/core/config.py
All execution node configuration loaded from environment / .env file.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class NodeSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Identity ──────────────────────────────────────────────────────────────
    NODE_ID: str                        # UUID assigned during registration
    NODE_TOKEN: str                     # Raw API token from registration response
    NODE_NAME: str = "vps-node-01"

    # ── Control Plane ─────────────────────────────────────────────────────────
    CONTROL_PLANE_URL: str              # e.g. https://api.virtualbiz.io/api/v1
    POLL_INTERVAL_SECONDS: int = 10     # How often to poll for tasks
    HEARTBEAT_INTERVAL_SECONDS: int = 30

    # ── Ollama ────────────────────────────────────────────────────────────────
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_DEFAULT_MODEL: str = "llama3"
    OLLAMA_TIMEOUT_SECONDS: int = 120

    # ── Cloud Fallback LLM (optional) ─────────────────────────────────────────
    CLOUD_LLM_ENABLED: bool = False
    CLOUD_LLM_API_KEY: str = ""
    CLOUD_LLM_MODEL: str = "claude-3-haiku-20240307"
    CLOUD_LLM_BASE_URL: str = "https://api.anthropic.com/v1"

    # ── Budget ────────────────────────────────────────────────────────────────
    MAX_COST_PER_TASK: float = 5.0      # Hard stop per task in USD

    # ── Rate limiting ─────────────────────────────────────────────────────────
    MAX_CONCURRENT_TASKS: int = 2
    MAX_TOOL_CALLS_PER_TASK: int = 20
    MAX_LLM_CALLS_PER_TASK: int = 10

    # ── Logging ───────────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "/var/log/virtualbiz-node/node.log"


@lru_cache
def get_settings() -> NodeSettings:
    return NodeSettings()


settings = get_settings()

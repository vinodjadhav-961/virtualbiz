"""
node/core/heartbeat.py
Background coroutine that sends CPU/RAM metrics and model list
to the control plane on a regular interval.
"""
from __future__ import annotations

import asyncio

import psutil
import structlog

from node.core.config import settings
from node.core.handshake import get_client

logger = structlog.get_logger()


async def _get_ollama_models() -> list[str]:
    """Query local Ollama for available models."""
    async with get_client() as client:
        try:
            import httpx as _httpx
            async with _httpx.AsyncClient(base_url=settings.OLLAMA_BASE_URL, timeout=5) as oc:
                resp = await oc.get("/api/tags")
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []


async def _send_heartbeat() -> None:
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    models = await _get_ollama_models()

    payload = {
        "cpu_usage": cpu,
        "ram_usage": ram,
        "ollama_models": models,
    }

    async with get_client() as client:
        try:
            resp = await client.post("/execution-node/heartbeat", json=payload)
            resp.raise_for_status()
            logger.debug("heartbeat_sent", cpu=cpu, ram=ram, models=models)
        except Exception as e:
            logger.warning("heartbeat_failed", error=str(e))


async def run_heartbeat_loop() -> None:
    """Continuous heartbeat loop. Run as an asyncio task."""
    logger.info("heartbeat_loop_started", interval=settings.HEARTBEAT_INTERVAL_SECONDS)
    while True:
        try:
            await _send_heartbeat()
        except Exception as e:
            logger.error("heartbeat_loop_error", error=str(e))
        await asyncio.sleep(settings.HEARTBEAT_INTERVAL_SECONDS)

"""
node/main.py
VirtualBiz Execution Node — entry point.

Starts three concurrent async loops:
    1. Task consumer  — polls and runs agent tasks
    2. Heartbeat      — sends health metrics to control plane
    3. Resource monitor — logs system resource usage
"""
from __future__ import annotations

import asyncio
import signal
import sys

import structlog

from node.core.config import settings
from node.core.heartbeat import run_heartbeat_loop
from node.llm.ollama_client import OllamaClient
from node.monitoring.resource_monitor import ResourceMonitor
from node.queue.task_consumer import TaskConsumer

logger = structlog.get_logger()


async def startup_checks() -> bool:
    """Verify the node is ready to operate before starting loops."""
    logger.info("startup_checks_begin")

    # Check Ollama
    ollama = OllamaClient()
    if not await ollama.is_healthy():
        logger.error(
            "startup_ollama_unreachable",
            url=settings.OLLAMA_BASE_URL,
            hint="Run: ollama serve",
        )
        return False

    models = await ollama.list_models()
    if not models:
        logger.warning("startup_no_ollama_models", hint=f"Run: ollama pull {settings.OLLAMA_DEFAULT_MODEL}")
    else:
        logger.info("startup_ollama_ok", models=models)

    # Check control plane reachability
    from node.core.handshake import get_client
    async with get_client() as client:
        try:
            resp = await client.get("/execution-node/status")
            if resp.status_code == 200:
                logger.info("startup_control_plane_ok")
            else:
                logger.error("startup_control_plane_auth_failed", status=resp.status_code)
                return False
        except Exception as e:
            logger.error("startup_control_plane_unreachable", error=str(e))
            return False

    logger.info("startup_checks_passed")
    return True


async def main() -> None:
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ]
    )

    logger.info(
        "virtualbiz_node_starting",
        node_id=settings.NODE_ID,
        node_name=settings.NODE_NAME,
        control_plane=settings.CONTROL_PLANE_URL,
    )

    if not await startup_checks():
        logger.error("startup_failed_aborting")
        sys.exit(1)

    consumer = TaskConsumer()
    monitor = ResourceMonitor()

    # Graceful shutdown
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, consumer.stop)

    logger.info("virtualbiz_node_running")

    await asyncio.gather(
        consumer.run(),
        run_heartbeat_loop(),
        monitor.run_monitor_loop(),
    )

    logger.info("virtualbiz_node_shutdown")


if __name__ == "__main__":
    asyncio.run(main())

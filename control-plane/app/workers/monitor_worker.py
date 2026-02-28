"""
app/workers/monitor_worker.py
Periodic Celery beat task: mark stale nodes as offline.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import structlog

from app.workers.celery_app import celery_app
from app.core.config import settings

logger = structlog.get_logger()


@celery_app.task
def check_node_health() -> dict:
    """Run every minute via Celery Beat. Mark nodes as offline if heartbeat stale."""
    return asyncio.run(_async_check())


async def _async_check() -> dict:
    from sqlalchemy import select
    from app.db.session import async_session_factory
    from app.models.execution_node import ExecutionNode

    cutoff = datetime.now(timezone.utc) - timedelta(
        seconds=settings.NODE_HEARTBEAT_TIMEOUT_SECONDS
    )

    async with async_session_factory() as session:
        result = await session.execute(
            select(ExecutionNode).where(
                ExecutionNode.status == "online",
                ExecutionNode.last_heartbeat < cutoff,
            )
        )
        stale_nodes = result.scalars().all()
        count = 0
        for node in stale_nodes:
            node.status = "offline"
            count += 1
            logger.warning("node_marked_offline", node_id=str(node.id), node_name=node.node_name)

        if stale_nodes:
            await session.commit()

    return {"nodes_marked_offline": count}


# Celery Beat schedule (add to celery_app.conf)
celery_app.conf.beat_schedule = {
    "check-node-health-every-minute": {
        "task": "app.workers.monitor_worker.check_node_health",
        "schedule": 60.0,
    },
}

"""
app/workers/task_dispatcher.py
Celery task: transition a Task to 'queued' so execution nodes can pick it up.
"""
from __future__ import annotations

import asyncio
from uuid import UUID

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def dispatch_task(self, task_id: str, business_id: str) -> dict:
    """
    Mark a task as queued so execution nodes poll and claim it.
    Run DB update in a synchronous context using asyncio.run.
    """
    try:
        result = asyncio.run(_async_dispatch(task_id, business_id))
        return result
    except Exception as exc:
        logger.error("dispatch_failed", task_id=task_id, error=str(exc))
        raise self.retry(exc=exc)


async def _async_dispatch(task_id: str, business_id: str) -> dict:
    from sqlalchemy import select
    from app.db.session import async_session_factory
    from app.models.task import Task

    async with async_session_factory() as session:
        result = await session.execute(
            select(Task).where(Task.id == UUID(task_id))
        )
        task = result.scalar_one_or_none()
        if not task:
            return {"status": "not_found", "task_id": task_id}

        if task.status != "pending":
            return {"status": "skipped", "current_status": task.status}

        # Budget check happens on the execution node itself
        task.status = "queued"
        await session.commit()
        logger.info("task_queued", task_id=task_id)
        return {"status": "queued", "task_id": task_id}

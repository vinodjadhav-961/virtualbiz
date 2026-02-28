"""
node/queue/task_consumer.py
Async polling loop: fetches queued tasks from the control plane
and dispatches them to agent runners with concurrency control.
"""
from __future__ import annotations

import asyncio
from typing import Dict, Any

import structlog

from node.core.config import settings
from node.core import handshake
from node.agent.agent_runner import run_task

logger = structlog.get_logger()


class TaskConsumer:
    """
    Polls the control plane for tasks and runs them concurrently
    up to MAX_CONCURRENT_TASKS.
    """

    def __init__(self):
        self._semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_TASKS)
        self._running: set[str] = set()   # task_ids currently executing
        self._shutdown = False

    async def _run_task_safe(self, task: Dict[str, Any]) -> None:
        """Run a task with semaphore and error isolation."""
        task_id = task["task_id"]
        self._running.add(task_id)
        async with self._semaphore:
            try:
                logger.info("task_consumer_dispatching", task_id=task_id)
                await run_task(task)
            except Exception as e:
                logger.error(
                    "task_consumer_unhandled_error",
                    task_id=task_id,
                    error=str(e),
                    exc_info=True,
                )
            finally:
                self._running.discard(task_id)

    async def run(self) -> None:
        """Main polling loop. Runs until shutdown."""
        logger.info(
            "task_consumer_started",
            poll_interval=settings.POLL_INTERVAL_SECONDS,
            max_concurrent=settings.MAX_CONCURRENT_TASKS,
        )

        while not self._shutdown:
            try:
                tasks = await handshake.poll_tasks()

                for task in tasks:
                    task_id = task.get("task_id")
                    if not task_id:
                        continue
                    if task_id in self._running:
                        # Already in flight
                        continue
                    # Fire and forget — semaphore prevents overload
                    asyncio.create_task(self._run_task_safe(task))

            except Exception as e:
                logger.error("task_consumer_poll_error", error=str(e))

            await asyncio.sleep(settings.POLL_INTERVAL_SECONDS)

        logger.info("task_consumer_stopped")

    def stop(self) -> None:
        self._shutdown = True

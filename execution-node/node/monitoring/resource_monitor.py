"""
node/monitoring/resource_monitor.py
Monitors system resources and pauses task acceptance when limits are hit.
"""
from __future__ import annotations

import asyncio

import psutil
import structlog

logger = structlog.get_logger()

# Thresholds above which the node refuses new tasks
CPU_PAUSE_THRESHOLD_PCT = 90.0
RAM_PAUSE_THRESHOLD_PCT = 85.0


class ResourceMonitor:
    def __init__(self):
        self._paused = False

    def get_current(self) -> dict:
        return {
            "cpu_pct": psutil.cpu_percent(interval=0.5),
            "ram_pct": psutil.virtual_memory().percent,
            "ram_available_mb": psutil.virtual_memory().available // (1024 * 1024),
            "disk_free_gb": psutil.disk_usage("/").free // (1024 ** 3),
        }

    def is_overloaded(self) -> bool:
        metrics = self.get_current()
        overloaded = (
            metrics["cpu_pct"] > CPU_PAUSE_THRESHOLD_PCT
            or metrics["ram_pct"] > RAM_PAUSE_THRESHOLD_PCT
        )
        if overloaded and not self._paused:
            logger.warning("resource_overload_detected", **metrics)
            self._paused = True
        elif not overloaded and self._paused:
            logger.info("resource_recovered", **metrics)
            self._paused = False
        return overloaded

    async def run_monitor_loop(self, interval_seconds: int = 15) -> None:
        """Log resource usage periodically."""
        while True:
            metrics = self.get_current()
            logger.info("resource_metrics", **metrics)
            await asyncio.sleep(interval_seconds)


# ── Rate limiter ──────────────────────────────────────────────────────────────
"""
node/monitoring/rate_limiter.py
Simple token-bucket rate limiter for tool API calls.
"""
import time
from collections import defaultdict
from typing import Dict


class RateLimiter:
    """
    Token bucket per tool_name.
    Default: 60 calls/minute per tool.
    """

    def __init__(self, calls_per_minute: int = 60):
        self.calls_per_minute = calls_per_minute
        self._buckets: Dict[str, list] = defaultdict(list)

    def is_allowed(self, tool_name: str) -> bool:
        now = time.monotonic()
        window = 60.0  # 1 minute window

        # Remove calls outside the window
        self._buckets[tool_name] = [
            t for t in self._buckets[tool_name] if now - t < window
        ]

        if len(self._buckets[tool_name]) >= self.calls_per_minute:
            logger.warning(
                "rate_limit_hit",
                tool=tool_name,
                calls_in_window=len(self._buckets[tool_name]),
            )
            return False

        self._buckets[tool_name].append(now)
        return True

    def remaining(self, tool_name: str) -> int:
        now = time.monotonic()
        recent = [t for t in self._buckets.get(tool_name, []) if now - t < 60]
        return max(0, self.calls_per_minute - len(recent))

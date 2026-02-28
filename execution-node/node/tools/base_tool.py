"""
node/tools/base_tool.py
Abstract base class for all tool adapters.
Every tool must implement: authenticate, validate_input, execute, log_result.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import structlog

logger = structlog.get_logger()


class ToolResult:
    """Standardised result returned by every tool."""

    def __init__(
        self,
        success: bool,
        output: Any,
        error: Optional[str] = None,
        cost: float = 0.0,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.success = success
        self.output = output
        self.error = error
        self.cost = cost
        self.metadata = metadata or {}
        self.duration_ms: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "cost": self.cost,
            "metadata": self.metadata,
            "duration_ms": self.duration_ms,
        }


class BaseTool(ABC):
    """
    All tool adapters inherit from this class.

    Lifecycle per invocation:
        1. authenticate()   — verify credentials are valid
        2. validate_input() — check the input payload conforms to schema
        3. execute()        — perform the actual action
        4. log_result()     — persist result for audit trail
    """

    tool_name: str = "base_tool"
    tool_version: str = "1.0.0"

    def __init__(self, credentials: Dict[str, Any], config: Dict[str, Any]):
        self.credentials = credentials
        self.config = config
        self._authenticated = False

    # ── Abstract interface ────────────────────────────────────────────────────
    @abstractmethod
    async def authenticate(self) -> bool:
        """Validate that the provided credentials work. Return True on success."""
        ...

    @abstractmethod
    def validate_input(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and normalise input_data.
        Return cleaned data or raise ValueError with a descriptive message.
        """
        ...

    @abstractmethod
    async def _run(self, input_data: Dict[str, Any]) -> ToolResult:
        """Core execution logic. Called by execute() after auth + validation."""
        ...

    # ── Orchestration (do not override) ──────────────────────────────────────
    async def execute(self, input_data: Dict[str, Any]) -> ToolResult:
        """Full tool execution pipeline with timing and error handling."""
        start = time.perf_counter()
        result = ToolResult(success=False, output=None)

        try:
            # Step 1: authenticate
            if not self._authenticated:
                ok = await self.authenticate()
                if not ok:
                    result.error = "Authentication failed"
                    return result
                self._authenticated = True

            # Step 2: validate input
            clean_input = self.validate_input(input_data)

            # Step 3: execute
            result = await self._run(clean_input)

        except ValueError as e:
            result.error = f"Validation error: {e}"
            logger.warning("tool_validation_error", tool=self.tool_name, error=str(e))
        except Exception as e:
            result.error = f"Execution error: {e}"
            result.success = False
            logger.error("tool_execution_error", tool=self.tool_name, error=str(e), exc_info=True)
        finally:
            result.duration_ms = int((time.perf_counter() - start) * 1000)
            await self.log_result(input_data, result)

        return result

    async def log_result(self, input_data: Dict[str, Any], result: ToolResult) -> None:
        """Log the tool invocation for audit. Override to persist to external store."""
        logger.info(
            "tool_executed",
            tool=self.tool_name,
            success=result.success,
            cost=result.cost,
            duration_ms=result.duration_ms,
            error=result.error,
        )

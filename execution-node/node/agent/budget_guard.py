"""
node/agent/budget_guard.py
Enforces cost limits at the execution node level.
Acts as a last line of defence before any LLM call or tool execution.
"""
from __future__ import annotations

import structlog

from node.core.config import settings

logger = structlog.get_logger()


class BudgetExhaustedError(Exception):
    """Raised when a cost cap would be exceeded."""
    pass


class BudgetGuard:
    """
    Tracks cumulative cost for a single task execution session.
    Two limits:
        - per_task_cap : absolute ceiling for this task run
        - agent_cap    : agent-level budget from control plane config
    """

    def __init__(
        self,
        task_id: str,
        agent_id: str,
        per_task_cap: float = 0.0,
        agent_cap: float = 0.0,
    ):
        self.task_id = task_id
        self.agent_id = agent_id
        # Use configured max if no explicit cap set
        self.per_task_cap = per_task_cap if per_task_cap > 0 else settings.MAX_COST_PER_TASK
        self.agent_cap = agent_cap
        self.total_spent: float = 0.0
        self.llm_calls: int = 0
        self.tool_calls: int = 0

    def check_llm_call(self, estimated_cost: float = 0.0) -> None:
        """Call before every LLM inference. Raises if limits would be exceeded."""
        if self.llm_calls >= settings.MAX_LLM_CALLS_PER_TASK:
            raise BudgetExhaustedError(
                f"LLM call limit reached ({settings.MAX_LLM_CALLS_PER_TASK} calls/task)"
            )
        self._check_cost(estimated_cost, "LLM call")

    def check_tool_call(self, estimated_cost: float = 0.0) -> None:
        """Call before every tool execution. Raises if limits would be exceeded."""
        if self.tool_calls >= settings.MAX_TOOL_CALLS_PER_TASK:
            raise BudgetExhaustedError(
                f"Tool call limit reached ({settings.MAX_TOOL_CALLS_PER_TASK} calls/task)"
            )
        self._check_cost(estimated_cost, "tool call")

    def record(self, cost: float, call_type: str = "llm") -> None:
        """Record actual cost after a call completes."""
        self.total_spent += cost
        if call_type == "llm":
            self.llm_calls += 1
        elif call_type == "tool":
            self.tool_calls += 1
        logger.debug(
            "budget_record",
            task_id=self.task_id,
            cost=cost,
            total_spent=self.total_spent,
            call_type=call_type,
        )

    def _check_cost(self, estimated_cost: float, label: str) -> None:
        projected = self.total_spent + estimated_cost

        if projected > self.per_task_cap:
            raise BudgetExhaustedError(
                f"{label} would exceed task budget cap "
                f"(${projected:.4f} > ${self.per_task_cap:.4f})"
            )
        if self.agent_cap > 0 and projected > self.agent_cap:
            raise BudgetExhaustedError(
                f"{label} would exceed agent budget cap "
                f"(${projected:.4f} > ${self.agent_cap:.4f})"
            )

    @property
    def summary(self) -> dict:
        return {
            "task_id": self.task_id,
            "total_spent": round(self.total_spent, 6),
            "per_task_cap": self.per_task_cap,
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            "utilization_pct": round((self.total_spent / self.per_task_cap) * 100, 2)
            if self.per_task_cap
            else 0.0,
        }

"""
node/agent/agent_runner.py
Top-level orchestrator for a single task execution.

Workflow:
    1. Load agent config + tool credentials from control plane
    2. Initialise LLM, memory, budget guard
    3. Planner creates subtask list
    4. Executor runs each subtask (tool or LLM)
    5. Reporter generates final summary
    6. Memory is flushed to control plane
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

import structlog

from node.agent.budget_guard import BudgetGuard, BudgetExhaustedError
from node.agent.executor import Executor
from node.agent.memory_manager import MemoryManager
from node.agent.planner import Planner
from node.agent.reporter import Reporter
from node.core import handshake
from node.core.config import settings
from node.llm.fallback_client import get_llm_client

logger = structlog.get_logger()


async def _load_tool_instances(
    agent_config: Dict[str, Any]
) -> Dict[str, Any]:
    """Fetch tool credentials and instantiate tool adapters."""
    from node.tools import get_tool

    tool_instances = {}
    tool_access: List[str] = agent_config.get("tool_access", [])

    for tool_id in tool_access:
        creds_data = await handshake.fetch_tool_credentials(tool_id)
        if not creds_data:
            logger.warning("tool_creds_unavailable", tool_id=tool_id)
            continue
        tool_name = creds_data.get("tool_name", "")
        tool = get_tool(
            tool_name=tool_name,
            credentials=creds_data.get("credentials", {}),
            config=creds_data.get("config", {}),
        )
        if tool:
            tool_instances[tool_name] = tool
            logger.info("tool_loaded", tool_name=tool_name)
        else:
            logger.warning("unknown_tool", tool_name=tool_name)

    return tool_instances


async def run_task(task: Dict[str, Any]) -> None:
    """
    Full agent task execution pipeline.
    Called for each task polled from the control plane.
    """
    task_id = task["task_id"]
    agent_id = task.get("agent_id")
    title = task.get("title", "Unnamed Task")
    description = task.get("description", "")
    input_data = task.get("input_data", {})

    log = logger.bind(task_id=task_id, agent_id=agent_id)
    log.info("agent_task_started", title=title)

    # ── 1. Load agent config ──────────────────────────────────────────────────
    agent_config: Dict[str, Any] = {}
    if agent_id:
        agent_config = await handshake.fetch_agent_config(agent_id) or {}

    # Merge task input_data into agent context
    agent_config.update(input_data)

    # Check emergency stop flag
    if agent_config.get("emergency_stop"):
        log.warning("task_blocked_emergency_stop")
        await handshake.post_result({
            "task_id": task_id,
            "step_number": 1,
            "step_type": "report",
            "status": "cancelled",
            "error_message": "Agent emergency stop is active",
            "output_payload": {},
            "input_payload": {},
            "cost": 0.0,
            "tokens_used": 0,
        })
        return

    # ── 2. Initialise components ──────────────────────────────────────────────
    model_type = agent_config.get("model_type", "local")
    model_name = agent_config.get("model_name", settings.OLLAMA_DEFAULT_MODEL)
    llm = get_llm_client(model_type)

    memory = MemoryManager(agent_id=agent_id or "anon", task_id=task_id)
    budget = BudgetGuard(
        task_id=task_id,
        agent_id=agent_id or "anon",
        per_task_cap=settings.MAX_COST_PER_TASK,
        agent_cap=float(agent_config.get("budget_cap", 0)),
    )

    # ── 3. Load tools ─────────────────────────────────────────────────────────
    tool_instances = await _load_tool_instances(agent_config)
    available_tools = list(tool_instances.keys())

    # ── 4. Plan ───────────────────────────────────────────────────────────────
    planner = Planner(llm, memory)
    try:
        plan = await planner.create_plan(
            task_title=title,
            task_description=description,
            agent_role=agent_config.get("role", "AI Assistant"),
            available_tools=available_tools,
            budget_guard=budget,
        )
        log.info("plan_created", steps=len(plan))
    except Exception as e:
        log.error("planning_failed", error=str(e))
        return

    # ── 5. Execute subtasks ───────────────────────────────────────────────────
    executor = Executor(
        llm_client=llm,
        tool_instances=tool_instances,
        memory=memory,
        budget=budget,
        task_id=task_id,
        agent_config=agent_config,
    )

    step_results = []
    for i, subtask in enumerate(plan, start=1):
        if agent_config.get("emergency_stop"):
            log.warning("emergency_stop_mid_execution", step=i)
            break
        try:
            result = await executor.execute_step(subtask, step_number=i)
            step_results.append(result)
        except BudgetExhaustedError as e:
            log.warning("budget_stop_mid_execution", step=i, error=str(e))
            break

    # ── 6. Report ─────────────────────────────────────────────────────────────
    reporter = Reporter(llm, memory, budget)
    await reporter.generate_and_send(
        task_id=task_id,
        task_title=title,
        step_results=step_results,
        agent_id=agent_id or "anon",
    )

    log.info(
        "agent_task_complete",
        steps_run=len(step_results),
        total_cost=budget.total_spent,
    )

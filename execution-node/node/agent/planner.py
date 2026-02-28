"""
node/agent/planner.py
Uses the LLM to decompose a high-level task into ordered, executable subtasks.
Returns a structured plan that the executor iterates through.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

import structlog

from node.agent.memory_manager import MemoryManager

logger = structlog.get_logger()

PLANNER_SYSTEM_PROMPT = """You are a precise AI task planner. Your job is to break down a given task into a clear, ordered list of concrete subtasks.

Rules:
- Each subtask must be specific and actionable
- Include which tool to use (if any): gmail, stripe, webhook, http, or "none"
- Keep the number of subtasks between 1 and {max_steps}
- Output ONLY valid JSON — no commentary, no markdown fences

Output format (strict JSON array):
[
  {{"step": 1, "description": "...", "tool": "gmail|stripe|webhook|http|none", "input_hints": {{...}}}},
  {{"step": 2, "description": "...", "tool": "none", "input_hints": {{}}}}
]"""


class SubTask:
    def __init__(self, step: int, description: str, tool: str, input_hints: Dict[str, Any]):
        self.step = step
        self.description = description
        self.tool = tool          # "none" means pure LLM step
        self.input_hints = input_hints
        self.completed = False
        self.result: Optional[Any] = None

    def __repr__(self) -> str:
        return f"<SubTask step={self.step} tool={self.tool}: {self.description[:60]}>"


class Planner:
    def __init__(self, llm_client, memory: MemoryManager, max_steps: int = 8):
        self.llm = llm_client
        self.memory = memory
        self.max_steps = max_steps

    async def create_plan(
        self,
        task_title: str,
        task_description: str,
        agent_role: str,
        available_tools: List[str],
        budget_guard=None,
    ) -> List[SubTask]:
        """
        Ask the LLM to decompose the task into subtasks.
        Returns a list of SubTask objects ordered by step number.
        """
        system = PLANNER_SYSTEM_PROMPT.format(max_steps=self.max_steps)

        tools_str = ", ".join(available_tools) if available_tools else "none"
        memory_ctx = self.memory.build_context_block()

        user_content = f"""Agent Role: {agent_role}
Available Tools: {tools_str}
Task Title: {task_title}
Task Description: {task_description or "No additional description provided."}

{memory_ctx}

Create the execution plan now."""

        if budget_guard:
            budget_guard.check_llm_call(estimated_cost=0.001)

        response = await self.llm.chat(
            messages=[{"role": "user", "content": user_content}],
            system_prompt=system,
            temperature=0.2,   # Low temp for structured output
            max_tokens=1024,
        )

        if budget_guard:
            budget_guard.record(response.get("cost", 0), "llm")

        raw = response.get("content", "")
        self.memory.add_working(f"Plan created for: {task_title}")

        return self._parse_plan(raw)

    def _parse_plan(self, raw: str) -> List[SubTask]:
        """Parse JSON plan from LLM output, with fallback for malformed output."""
        try:
            # Strip markdown fences if present
            cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
            steps = json.loads(cleaned)
            return [
                SubTask(
                    step=s["step"],
                    description=s["description"],
                    tool=s.get("tool", "none"),
                    input_hints=s.get("input_hints", {}),
                )
                for s in steps
            ]
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning("planner_parse_failed", error=str(e), raw=raw[:200])
            # Fallback: single generic step
            return [
                SubTask(
                    step=1,
                    description="Execute the task as described",
                    tool="none",
                    input_hints={},
                )
            ]

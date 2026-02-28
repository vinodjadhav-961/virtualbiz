"""
node/agent/tool_selector.py
Determines which tool to use for a subtask and uses the LLM to
generate the exact input payload for that tool.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

import structlog

from node.agent.planner import SubTask

logger = structlog.get_logger()

TOOL_SELECTOR_PROMPT = """You are a tool input generator. Given a task step and available context, generate the exact JSON input payload for the specified tool.

Tool: {tool_name}
Step description: {description}
Input hints: {hints}
Context from previous steps: {context}

Output ONLY valid JSON — the exact payload to pass to the tool. No markdown, no explanation."""


class ToolSelector:
    def __init__(self, llm_client, available_tools: List[str]):
        self.llm = llm_client
        self.available_tools = available_tools

    async def generate_tool_input(
        self,
        subtask: SubTask,
        context: str,
        budget_guard=None,
    ) -> Optional[Dict[str, Any]]:
        """
        Use the LLM to generate the tool input payload for this subtask.
        Returns None if the subtask doesn't require a tool.
        """
        if subtask.tool == "none" or subtask.tool not in self.available_tools:
            return None

        if subtask.input_hints:
            # If hints are complete enough, use them directly
            complete = all(v for v in subtask.input_hints.values())
            if complete:
                logger.debug("tool_selector_using_hints", tool=subtask.tool)
                return subtask.input_hints

        # Ask LLM to generate the payload
        prompt = TOOL_SELECTOR_PROMPT.format(
            tool_name=subtask.tool,
            description=subtask.description,
            hints=json.dumps(subtask.input_hints),
            context=context[:1000],
        )

        if budget_guard:
            budget_guard.check_llm_call(estimated_cost=0.0005)

        response = await self.llm.chat(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=512,
        )

        if budget_guard:
            budget_guard.record(response.get("cost", 0), "llm")

        return self._parse_json_output(response.get("content", ""))

    def _parse_json_output(self, raw: str) -> Optional[Dict[str, Any]]:
        try:
            cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.warning("tool_selector_parse_failed", error=str(e), raw=raw[:200])
            return {}

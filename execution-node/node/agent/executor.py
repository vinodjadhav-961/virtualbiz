"""
node/agent/executor.py
Runs individual subtask steps — either pure LLM inference or tool execution.
Reports each step's result to the control plane.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import structlog

from node.agent.budget_guard import BudgetGuard, BudgetExhaustedError
from node.agent.memory_manager import MemoryManager
from node.agent.planner import SubTask
from node.agent.tool_selector import ToolSelector
from node.core import handshake
from node.core.config import settings

logger = structlog.get_logger()

LLM_STEP_PROMPT = """You are an AI agent with the role: {role}.

Task context:
{memory_context}

Current step ({step_num}):
{description}

{previous_results}

Complete this step thoroughly. Be specific and actionable in your response."""


class Executor:
    def __init__(
        self,
        llm_client,
        tool_instances: Dict[str, Any],   # {tool_name: BaseTool instance}
        memory: MemoryManager,
        budget: BudgetGuard,
        task_id: str,
        agent_config: Dict[str, Any],
    ):
        self.llm = llm_client
        self.tools = tool_instances
        self.memory = memory
        self.budget = budget
        self.task_id = task_id
        self.agent_config = agent_config
        self.role = agent_config.get("role", "AI Assistant")
        self.tool_selector = ToolSelector(llm_client, list(tool_instances.keys()))
        self.step_results: List[Dict[str, Any]] = []

    async def execute_step(self, subtask: SubTask, step_number: int) -> Dict[str, Any]:
        """Execute a single subtask step and report result to control plane."""
        logger.info(
            "executing_step",
            step=step_number,
            tool=subtask.tool,
            description=subtask.description[:80],
        )

        result = {
            "task_id": self.task_id,
            "step_number": step_number,
            "step_type": "tool_call" if subtask.tool != "none" else "llm_call",
            "input_payload": {},
            "output_payload": {},
            "tool_used": subtask.tool if subtask.tool != "none" else None,
            "tokens_used": 0,
            "cost": 0.0,
            "status": "completed",
            "error_message": None,
            "duration_ms": None,
        }

        try:
            if subtask.tool != "none" and subtask.tool in self.tools:
                result = await self._execute_tool_step(subtask, step_number, result)
            else:
                result = await self._execute_llm_step(subtask, step_number, result)

        except BudgetExhaustedError as e:
            logger.warning("budget_exhausted", step=step_number, error=str(e))
            result["status"] = "failed"
            result["error_message"] = f"Budget exhausted: {e}"
        except Exception as e:
            logger.error("step_execution_failed", step=step_number, error=str(e), exc_info=True)
            result["status"] = "failed"
            result["error_message"] = str(e)

        # Report to control plane
        await handshake.post_result(result)
        self.step_results.append(result)
        return result

    async def _execute_tool_step(
        self, subtask: SubTask, step_number: int, result: Dict
    ) -> Dict:
        tool = self.tools[subtask.tool]
        context = self.memory.build_context_block()

        self.budget.check_tool_call(estimated_cost=0.001)

        # Generate input via tool selector
        tool_input = await self.tool_selector.generate_tool_input(
            subtask=subtask,
            context=context,
            budget_guard=self.budget,
        ) or subtask.input_hints

        result["input_payload"] = tool_input
        tool_result = await tool.execute(tool_input)
        self.budget.record(tool_result.cost, "tool")

        result["output_payload"] = tool_result.to_dict()
        result["cost"] = tool_result.cost
        result["duration_ms"] = tool_result.duration_ms
        result["status"] = "completed" if tool_result.success else "failed"
        result["error_message"] = tool_result.error

        if tool_result.success:
            self.memory.add_working(
                f"Step {step_number} ({subtask.tool}): {str(tool_result.output)[:200]}"
            )
            self.memory.add_episodic(
                f"Used {subtask.tool} for: {subtask.description}. Result: success"
            )
        return result

    async def _execute_llm_step(
        self, subtask: SubTask, step_number: int, result: Dict
    ) -> Dict:
        previous = ""
        if self.step_results:
            last = self.step_results[-1]
            previous = f"Previous step output:\n{last.get('output_payload', {})}"

        prompt = LLM_STEP_PROMPT.format(
            role=self.role,
            memory_context=self.memory.build_context_block(),
            step_num=step_number,
            description=subtask.description,
            previous_results=previous,
        )

        self.budget.check_llm_call(estimated_cost=0.001)

        llm_response = await self.llm.chat(
            messages=[{"role": "user", "content": prompt}],
            system_prompt=self.agent_config.get("system_prompt"),
            temperature=self.agent_config.get("temperature", 0.7),
            max_tokens=self.agent_config.get("max_tokens", 1024),
        )
        self.budget.record(llm_response.get("cost", 0), "llm")

        content = llm_response.get("content", "")
        self.memory.add_working(f"Step {step_number}: {content[:300]}")

        result["input_payload"] = {"prompt_length": len(prompt)}
        result["output_payload"] = {"content": content}
        result["tokens_used"] = llm_response.get("tokens_used", 0)
        result["cost"] = llm_response.get("cost", 0)
        result["status"] = "completed"
        return result

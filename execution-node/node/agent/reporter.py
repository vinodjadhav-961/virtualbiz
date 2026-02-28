"""
node/agent/reporter.py
Generates a structured final report for a completed task and
sends it to the control plane as the terminal execution step.
"""
from __future__ import annotations

from typing import Any, Dict, List

import structlog

from node.agent.budget_guard import BudgetGuard
from node.agent.memory_manager import MemoryManager
from node.core import handshake

logger = structlog.get_logger()

REPORTER_PROMPT = """You are a professional business AI. Summarise the completed task execution in a concise, factual report.

Task: {task_title}
Steps completed: {steps_completed}
Total cost: ${total_cost:.4f}

Step results:
{step_summaries}

Write a brief executive summary (3-5 sentences) covering: what was accomplished, key outcomes, and any issues encountered."""


class Reporter:
    def __init__(self, llm_client, memory: MemoryManager, budget: BudgetGuard):
        self.llm = llm_client
        self.memory = memory
        self.budget = budget

    async def generate_and_send(
        self,
        task_id: str,
        task_title: str,
        step_results: List[Dict[str, Any]],
        agent_id: str,
    ) -> Dict[str, Any]:
        """Generate final report and post it to the control plane as step_type='report'."""
        completed = [r for r in step_results if r.get("status") == "completed"]
        failed = [r for r in step_results if r.get("status") == "failed"]
        total_cost = self.budget.total_spent

        step_summaries = "\n".join(
            f"  Step {r['step_number']}: {r.get('step_type', '?')} — "
            f"{'✓' if r['status'] == 'completed' else '✗'} "
            f"(cost: ${r.get('cost', 0):.4f})"
            for r in step_results
        )

        try:
            self.budget.check_llm_call(estimated_cost=0.001)
            llm_response = await self.llm.chat(
                messages=[{
                    "role": "user",
                    "content": REPORTER_PROMPT.format(
                        task_title=task_title,
                        steps_completed=len(completed),
                        total_cost=total_cost,
                        step_summaries=step_summaries,
                    ),
                }],
                temperature=0.4,
                max_tokens=512,
            )
            self.budget.record(llm_response.get("cost", 0), "llm")
            summary = llm_response.get("content", "Task completed.")
        except Exception as e:
            logger.warning("report_generation_failed", error=str(e))
            summary = f"Task completed with {len(completed)} successful steps."

        report = {
            "task_id": task_id,
            "step_number": len(step_results) + 1,
            "step_type": "report",
            "input_payload": {},
            "output_payload": {
                "summary": summary,
                "steps_completed": len(completed),
                "steps_failed": len(failed),
                "total_cost": round(total_cost, 6),
                "budget_summary": self.budget.summary,
            },
            "tool_used": None,
            "tokens_used": 0,
            "cost": 0.0,
            "status": "completed" if not failed else "completed_with_errors",
            "error_message": None,
        }

        await handshake.post_result(report)

        # Flush episodic memory to control plane
        await self.memory.flush_to_control_plane()

        logger.info(
            "task_report_sent",
            task_id=task_id,
            steps_completed=len(completed),
            steps_failed=len(failed),
            total_cost=total_cost,
        )

        return report

"""
tests/test_execution_node.py
Unit tests for execution node core components.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ── BudgetGuard tests ─────────────────────────────────────────────────────────
class TestBudgetGuard:
    def _make_guard(self, per_task_cap=1.0, agent_cap=0.0):
        from node.agent.budget_guard import BudgetGuard
        return BudgetGuard(
            task_id="test-task",
            agent_id="test-agent",
            per_task_cap=per_task_cap,
            agent_cap=agent_cap,
        )

    def test_initial_state(self):
        g = self._make_guard(per_task_cap=5.0)
        assert g.total_spent == 0.0
        assert g.llm_calls == 0

    def test_record_accumulates(self):
        g = self._make_guard(per_task_cap=5.0)
        g.record(0.5, "llm")
        g.record(0.3, "tool")
        assert g.total_spent == pytest.approx(0.8)
        assert g.llm_calls == 1
        assert g.tool_calls == 1

    def test_budget_exhausted_raises(self):
        from node.agent.budget_guard import BudgetExhaustedError
        g = self._make_guard(per_task_cap=0.5)
        g.record(0.4, "llm")
        with pytest.raises(BudgetExhaustedError):
            g.check_llm_call(estimated_cost=0.2)  # 0.4 + 0.2 > 0.5

    def test_within_budget_passes(self):
        g = self._make_guard(per_task_cap=1.0)
        g.record(0.3, "llm")
        g.check_llm_call(estimated_cost=0.1)  # Should not raise

    def test_utilization_pct(self):
        g = self._make_guard(per_task_cap=10.0)
        g.record(5.0, "llm")
        assert g.summary["utilization_pct"] == pytest.approx(50.0)


# ── MemoryManager tests ───────────────────────────────────────────────────────
class TestMemoryManager:
    def _make_memory(self):
        from node.agent.memory_manager import MemoryManager
        return MemoryManager(agent_id="agent-1", task_id="task-1", max_working_entries=3)

    def test_working_memory_rolling_window(self):
        m = self._make_memory()
        for i in range(5):
            m.add_working(f"entry {i}")
        # Only last 3 should be kept
        ctx = m.get_working_context()
        assert "entry 2" in ctx
        assert "entry 3" in ctx
        assert "entry 4" in ctx
        assert "entry 0" not in ctx

    def test_episodic_memory_persists(self):
        m = self._make_memory()
        m.add_episodic("Sent 10 emails via Gmail")
        m.add_episodic("Customer responded positively")
        assert len(m._episodic) == 2

    def test_context_block_format(self):
        m = self._make_memory()
        m.add_working("Working on outreach")
        m.add_episodic("Previously sent 5 emails")
        block = m.build_context_block()
        assert "Working Memory" in block
        assert "Key Memories" in block


# ── Planner parsing tests ─────────────────────────────────────────────────────
class TestPlannerParsing:
    def test_valid_json_plan(self):
        from node.agent.planner import Planner, SubTask
        from node.agent.memory_manager import MemoryManager

        planner = Planner(llm_client=None, memory=MemoryManager("a", "t"))
        raw = '''[
            {"step": 1, "description": "Draft email", "tool": "none", "input_hints": {}},
            {"step": 2, "description": "Send email", "tool": "gmail", "input_hints": {"to": "test@test.com"}}
        ]'''
        plan = planner._parse_plan(raw)
        assert len(plan) == 2
        assert plan[0].tool == "none"
        assert plan[1].tool == "gmail"

    def test_malformed_plan_fallback(self):
        from node.agent.planner import Planner
        from node.agent.memory_manager import MemoryManager

        planner = Planner(llm_client=None, memory=MemoryManager("a", "t"))
        plan = planner._parse_plan("This is not valid JSON at all!!")
        assert len(plan) == 1  # Fallback single step


# ── BaseTool tests ────────────────────────────────────────────────────────────
class TestBaseTool:
    def test_tool_result_to_dict(self):
        from node.tools.base_tool import ToolResult
        r = ToolResult(success=True, output={"key": "value"}, cost=0.001)
        d = r.to_dict()
        assert d["success"] is True
        assert d["cost"] == 0.001
        assert d["output"] == {"key": "value"}

    def test_tool_registry_has_all_tools(self):
        from node.tools import TOOL_REGISTRY
        expected = {"gmail", "stripe", "webhook", "http"}
        assert expected.issubset(set(TOOL_REGISTRY.keys()))

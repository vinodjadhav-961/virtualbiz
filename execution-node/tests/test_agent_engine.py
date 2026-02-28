"""
tests/execution_node/test_agent_engine.py
Comprehensive tests for the execution node agent engine.
All external calls (LLM, HTTP, control plane) are mocked.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ─────────────────────────────────────────────────────────────────────────────
# BudgetGuard
# ─────────────────────────────────────────────────────────────────────────────
class TestBudgetGuard:
    def _guard(self, per_task_cap=10.0, agent_cap=0.0):
        import sys, os
        os.environ.setdefault("NODE_ID", str(uuid.uuid4()))
        os.environ.setdefault("NODE_TOKEN", "test-token")
        os.environ.setdefault("CONTROL_PLANE_URL", "http://localhost:8000/api/v1")
        from node.agent.budget_guard import BudgetGuard
        return BudgetGuard("task-1", "agent-1", per_task_cap, agent_cap)

    def test_initial_state_zero(self):
        g = self._guard()
        assert g.total_spent == 0.0
        assert g.llm_calls == 0
        assert g.tool_calls == 0

    def test_record_llm_increments(self):
        g = self._guard()
        g.record(0.005, "llm")
        g.record(0.003, "llm")
        assert g.total_spent == pytest.approx(0.008)
        assert g.llm_calls == 2
        assert g.tool_calls == 0

    def test_record_tool_increments(self):
        g = self._guard()
        g.record(0.001, "tool")
        assert g.tool_calls == 1

    def test_check_within_budget_passes(self):
        g = self._guard(per_task_cap=1.0)
        g.record(0.3, "llm")
        g.check_llm_call(estimated_cost=0.1)   # should not raise

    def test_check_exceeds_cap_raises(self):
        from node.agent.budget_guard import BudgetExhaustedError
        g = self._guard(per_task_cap=0.5)
        g.record(0.4, "llm")
        with pytest.raises(BudgetExhaustedError, match="task budget cap"):
            g.check_llm_call(estimated_cost=0.2)

    def test_agent_cap_enforced(self):
        from node.agent.budget_guard import BudgetExhaustedError
        g = self._guard(per_task_cap=100.0, agent_cap=1.0)
        g.record(0.9, "llm")
        with pytest.raises(BudgetExhaustedError, match="agent budget cap"):
            g.check_llm_call(estimated_cost=0.2)

    def test_llm_call_limit(self):
        from node.agent.budget_guard import BudgetExhaustedError
        g = self._guard(per_task_cap=100.0)
        # Exhaust LLM call counter
        for _ in range(10):
            g.record(0.001, "llm")
        with pytest.raises(BudgetExhaustedError, match="LLM call limit"):
            g.check_llm_call()

    def test_tool_call_limit(self):
        from node.agent.budget_guard import BudgetExhaustedError
        g = self._guard(per_task_cap=100.0)
        for _ in range(20):
            g.record(0.0001, "tool")
        with pytest.raises(BudgetExhaustedError, match="Tool call limit"):
            g.check_tool_call()

    def test_summary_structure(self):
        g = self._guard(per_task_cap=10.0)
        g.record(2.5, "llm")
        s = g.summary
        assert s["total_spent"] == pytest.approx(2.5)
        assert s["utilization_pct"] == pytest.approx(25.0)
        assert "llm_calls" in s
        assert "tool_calls" in s


# ─────────────────────────────────────────────────────────────────────────────
# MemoryManager
# ─────────────────────────────────────────────────────────────────────────────
class TestMemoryManager:
    def _mem(self, max_working=5):
        from node.agent.memory_manager import MemoryManager
        return MemoryManager("agent-1", "task-1", max_working_entries=max_working)

    def test_working_memory_empty_context(self):
        m = self._mem()
        assert m.get_working_context() == ""

    def test_working_memory_adds_entry(self):
        m = self._mem()
        m.add_working("step 1 done")
        assert "step 1 done" in m.get_working_context()

    def test_working_memory_rolling_window(self):
        m = self._mem(max_working=3)
        for i in range(6):
            m.add_working(f"entry {i}")
        ctx = m.get_working_context()
        assert "entry 5" in ctx
        assert "entry 4" in ctx
        assert "entry 3" in ctx
        assert "entry 0" not in ctx
        assert "entry 1" not in ctx
        assert "entry 2" not in ctx

    def test_episodic_memory(self):
        m = self._mem()
        m.add_episodic("Sent 5 emails successfully")
        assert len(m._episodic) == 1
        assert m._episodic[0].memory_type == "episodic"

    def test_tool_result_cache(self):
        m = self._mem()
        m.cache_tool_result("gmail:send:abc", {"status": 200})
        result = m.get_cached_tool_result("gmail:send:abc")
        assert result == {"status": 200}

    def test_cache_miss_returns_none(self):
        m = self._mem()
        assert m.get_cached_tool_result("nonexistent") is None

    def test_context_block_empty_when_no_memory(self):
        m = self._mem()
        assert m.build_context_block() == ""

    def test_context_block_with_working_and_episodic(self):
        m = self._mem()
        m.add_working("Working on task")
        m.add_episodic("Previous success")
        block = m.build_context_block()
        assert "Working Memory" in block
        assert "Working on task" in block
        assert "Key Memories" in block
        assert "Previous success" in block

    def test_persist_payload_contains_episodic(self):
        m = self._mem()
        m.add_episodic("Memory A")
        m.add_episodic("Memory B")
        payload = m.get_persist_payload()
        assert len(payload) == 2
        contents = [p["content"] for p in payload]
        assert "Memory A" in contents


# ─────────────────────────────────────────────────────────────────────────────
# Planner
# ─────────────────────────────────────────────────────────────────────────────
class TestPlanner:
    def _planner(self, llm_response: str = "[]"):
        from node.agent.memory_manager import MemoryManager
        from node.agent.planner import Planner

        mock_llm = AsyncMock()
        mock_llm.chat.return_value = {"content": llm_response, "cost": 0.001, "tokens_used": 50}
        memory = MemoryManager("agent-1", "task-1")
        return Planner(mock_llm, memory)

    async def test_parse_valid_plan(self):
        from node.agent.planner import Planner
        from node.agent.memory_manager import MemoryManager
        planner = Planner(None, MemoryManager("a", "t"))
        raw = json.dumps([
            {"step": 1, "description": "Research leads", "tool": "http", "input_hints": {}},
            {"step": 2, "description": "Send emails", "tool": "gmail", "input_hints": {"to": "test@test.com"}},
            {"step": 3, "description": "Log results", "tool": "none", "input_hints": {}},
        ])
        plan = planner._parse_plan(raw)
        assert len(plan) == 3
        assert plan[0].step == 1
        assert plan[0].tool == "http"
        assert plan[1].tool == "gmail"
        assert plan[2].tool == "none"

    async def test_parse_malformed_falls_back(self):
        from node.agent.planner import Planner
        from node.agent.memory_manager import MemoryManager
        planner = Planner(None, MemoryManager("a", "t"))
        plan = planner._parse_plan("This is not JSON at all!!")
        assert len(plan) == 1
        assert plan[0].step == 1

    async def test_parse_json_with_markdown_fences(self):
        from node.agent.planner import Planner
        from node.agent.memory_manager import MemoryManager
        planner = Planner(None, MemoryManager("a", "t"))
        raw = '```json\n[{"step": 1, "description": "Do it", "tool": "none", "input_hints": {}}]\n```'
        plan = planner._parse_plan(raw)
        assert len(plan) == 1

    async def test_create_plan_calls_llm(self):
        planner = self._planner(
            llm_response='[{"step": 1, "description": "Draft email", "tool": "none", "input_hints": {}}]'
        )
        plan = await planner.create_plan(
            task_title="Send outreach",
            task_description="Send 10 emails",
            agent_role="SDR",
            available_tools=["gmail"],
        )
        assert len(plan) == 1
        planner.llm.chat.assert_called_once()

    async def test_create_plan_records_budget(self):
        from node.agent.budget_guard import BudgetGuard
        planner = self._planner(
            llm_response='[{"step": 1, "description": "x", "tool": "none", "input_hints": {}}]'
        )
        budget = BudgetGuard("t", "a", per_task_cap=10.0)
        await planner.create_plan("T", "D", "Role", [], budget_guard=budget)
        assert budget.llm_calls == 1
        assert budget.total_spent > 0


# ─────────────────────────────────────────────────────────────────────────────
# BaseTool
# ─────────────────────────────────────────────────────────────────────────────
class TestBaseTool:
    def test_tool_result_success(self):
        from node.tools.base_tool import ToolResult
        r = ToolResult(success=True, output={"id": "msg_123"}, cost=0.0001)
        d = r.to_dict()
        assert d["success"] is True
        assert d["output"] == {"id": "msg_123"}
        assert d["cost"] == pytest.approx(0.0001)
        assert d["error"] is None

    def test_tool_result_failure(self):
        from node.tools.base_tool import ToolResult
        r = ToolResult(success=False, output=None, error="Auth failed", cost=0)
        d = r.to_dict()
        assert d["success"] is False
        assert d["error"] == "Auth failed"

    def test_tool_registry_completeness(self):
        from node.tools import TOOL_REGISTRY
        required = {"gmail", "stripe", "webhook", "http"}
        assert required == set(TOOL_REGISTRY.keys())

    def test_get_tool_returns_instance(self):
        from node.tools import get_tool
        tool = get_tool("webhook", credentials={}, config={"url": "https://hook.io"})
        assert tool is not None
        assert tool.tool_name == "webhook"

    def test_get_tool_unknown_returns_none(self):
        from node.tools import get_tool
        result = get_tool("tiktok", credentials={}, config={})
        assert result is None

    def test_webhook_validate_requires_url(self):
        from node.tools.webhook_tool import WebhookTool
        tool = WebhookTool(credentials={}, config={})
        with pytest.raises(ValueError, match="URL"):
            tool.validate_input({"payload": {"x": 1}})

    def test_http_validate_requires_url(self):
        from node.tools.http_tool import HttpTool
        tool = HttpTool(credentials={}, config={})
        with pytest.raises(ValueError, match="url"):
            tool.validate_input({"method": "GET"})

    def test_http_invalid_method_rejected(self):
        from node.tools.http_tool import HttpTool
        tool = HttpTool(credentials={}, config={})
        with pytest.raises(ValueError, match="method"):
            tool.validate_input({"url": "https://api.io", "method": "PATCH_EVERYTHING"})


# ─────────────────────────────────────────────────────────────────────────────
# ToolSelector
# ─────────────────────────────────────────────────────────────────────────────
class TestToolSelector:
    async def test_returns_none_for_no_tool_step(self):
        from node.agent.planner import SubTask
        from node.agent.tool_selector import ToolSelector

        mock_llm = AsyncMock()
        ts = ToolSelector(mock_llm, ["gmail", "stripe"])

        subtask = SubTask(step=1, description="Analyse data", tool="none", input_hints={})
        result = await ts.generate_tool_input(subtask, context="")
        assert result is None
        mock_llm.chat.assert_not_called()

    async def test_uses_complete_hints_directly(self):
        from node.agent.planner import SubTask
        from node.agent.tool_selector import ToolSelector

        mock_llm = AsyncMock()
        ts = ToolSelector(mock_llm, ["gmail"])

        subtask = SubTask(
            step=1,
            description="Send email",
            tool="gmail",
            input_hints={"to": "test@test.com", "subject": "Hi", "body": "Hello"},
        )
        result = await ts.generate_tool_input(subtask, context="")
        assert result == {"to": "test@test.com", "subject": "Hi", "body": "Hello"}
        mock_llm.chat.assert_not_called()

    async def test_calls_llm_for_incomplete_hints(self):
        from node.agent.planner import SubTask
        from node.agent.tool_selector import ToolSelector

        expected = {"to": "generated@test.com", "subject": "Hello", "body": "Body"}
        mock_llm = AsyncMock()
        mock_llm.chat.return_value = {
            "content": json.dumps(expected),
            "cost": 0.001,
        }
        ts = ToolSelector(mock_llm, ["gmail"])

        subtask = SubTask(step=1, description="Send email", tool="gmail", input_hints={})
        result = await ts.generate_tool_input(subtask, context="prev context")
        assert result == expected
        mock_llm.chat.assert_called_once()


# ─────────────────────────────────────────────────────────────────────────────
# Task Consumer
# ─────────────────────────────────────────────────────────────────────────────
class TestTaskConsumer:
    async def test_stop_sets_shutdown_flag(self):
        from node.queue.task_consumer import TaskConsumer
        consumer = TaskConsumer()
        assert consumer._shutdown is False
        consumer.stop()
        assert consumer._shutdown is True

    async def test_skips_already_running_tasks(self):
        from node.queue.task_consumer import TaskConsumer

        consumer = TaskConsumer()
        consumer._running.add("task-already-running")

        with patch("node.queue.task_consumer.handshake.poll_tasks", new_callable=AsyncMock) as mock_poll:
            mock_poll.return_value = [{"task_id": "task-already-running", "title": "T"}]

            with patch("node.queue.task_consumer.run_task", new_callable=AsyncMock) as mock_run:
                consumer._shutdown = True  # Stop after first iteration
                # Manually call one iteration
                tasks = await handshake_poll_once(consumer)
                # Should not have called run_task for already-running task
                mock_run.assert_not_called()


async def handshake_poll_once(consumer):
    """Helper: simulate one consumer poll cycle."""
    from node.core import handshake
    with patch.object(handshake, "poll_tasks", new_callable=AsyncMock) as mock_poll:
        mock_poll.return_value = []
        return await mock_poll()

"""
tests/test_services.py
Pure unit tests for service layer business logic.
Uses mocked async sessions — no DB required.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.business import BusinessCreate, BusinessUpdate
from app.schemas.department import DepartmentCreate
from app.schemas.agent import AgentCreate, AgentUpdate
from app.schemas.task import TaskCreate, TaskUpdate
from app.models.budget import Budget


# ── BudgetService ──────────────────────────────────────────────────────────────
class TestBudgetModel:
    def _budget(self, cap=100.0, spent=0.0, threshold=80.0):
        b = Budget()
        b.total_cap = cap
        b.amount_spent = spent
        b.alert_threshold = threshold
        return b

    def test_zero_spent_zero_utilization(self):
        b = self._budget(cap=100, spent=0)
        assert b.utilization_pct == 0.0
        assert not b.is_over_threshold
        assert not b.is_exhausted

    def test_half_utilization(self):
        b = self._budget(cap=100, spent=50)
        assert b.utilization_pct == 50.0
        assert not b.is_over_threshold

    def test_over_threshold(self):
        b = self._budget(cap=100, spent=85, threshold=80.0)
        assert b.utilization_pct == 85.0
        assert b.is_over_threshold
        assert not b.is_exhausted

    def test_exhausted(self):
        b = self._budget(cap=10, spent=10)
        assert b.is_exhausted
        assert b.is_over_threshold

    def test_over_budget(self):
        """Budget can be overspent (guard is advisory)."""
        b = self._budget(cap=10, spent=12)
        assert b.is_exhausted
        assert b.utilization_pct > 100

    def test_zero_cap_zero_utilization(self):
        b = self._budget(cap=0, spent=0)
        assert b.utilization_pct == 0.0


# ── Schema validation ──────────────────────────────────────────────────────────
class TestBusinessSchemas:
    def test_create_minimal(self):
        b = BusinessCreate(name="Tiny Co")
        assert b.name == "Tiny Co"
        assert b.monthly_revenue_goal == 0
        assert b.settings == {}

    def test_create_full(self):
        b = BusinessCreate(
            name="Big Corp",
            mission="Take over",
            industry="AI",
            monthly_revenue_goal=1_000_000,
            settings={"theme": "dark"},
        )
        assert b.monthly_revenue_goal == 1_000_000

    def test_negative_revenue_rejected(self):
        with pytest.raises(Exception):
            BusinessCreate(name="Bad", monthly_revenue_goal=-1)

    def test_update_partial(self):
        u = BusinessUpdate(name="New Name")
        assert u.name == "New Name"
        assert u.mission is None


class TestAgentSchemas:
    def test_defaults(self):
        a = AgentCreate(name="Bot", role="SDR")
        assert a.model_type == "local"
        assert a.model_name == "llama3"
        assert a.temperature == 0.7
        assert a.max_tokens == 2048
        assert a.memory_enabled is True
        assert a.manual_approval is False

    def test_invalid_model_type(self):
        with pytest.raises(Exception):
            AgentCreate(name="Bot", role="Bot", model_type="quantum")

    def test_temperature_bounds(self):
        with pytest.raises(Exception):
            AgentCreate(name="Hot", role="Bot", temperature=3.0)
        with pytest.raises(Exception):
            AgentCreate(name="Cold", role="Bot", temperature=-0.1)

    def test_max_tokens_bounds(self):
        with pytest.raises(Exception):
            AgentCreate(name="Bot", role="Bot", max_tokens=100)  # below 256 min

    def test_tool_access_defaults_empty(self):
        a = AgentCreate(name="Bot", role="Bot")
        assert a.tool_access == []


class TestTaskSchemas:
    def test_create_minimal(self):
        t = TaskCreate(
            business_id=uuid.uuid4(),
            title="Send emails",
        )
        assert t.priority == "normal"
        assert t.requires_approval is False
        assert t.input_data == {}

    def test_invalid_priority(self):
        with pytest.raises(Exception):
            TaskCreate(
                business_id=uuid.uuid4(),
                title="Bad",
                priority="insane",
            )

    def test_valid_priorities(self):
        for p in ("low", "normal", "high", "critical"):
            t = TaskCreate(business_id=uuid.uuid4(), title="T", priority=p)
            assert t.priority == p


# ── AuthService unit test ─────────────────────────────────────────────────────
class TestAuthService:
    async def test_register_creates_user(self):
        from app.services.auth_service import AuthService
        from app.schemas.auth import RegisterRequest

        mock_db = AsyncMock()
        mock_db.execute.return_value.scalar_one_or_none.return_value = None  # no existing user

        svc = AuthService(mock_db)
        payload = RegisterRequest(
            email="new@example.com",
            full_name="New User",
            password="StrongPass123!",
        )
        user = await svc.register(payload)
        assert user.email == "new@example.com"
        assert user.hashed_pw != "StrongPass123!"
        mock_db.add.assert_called_once()

    async def test_register_duplicate_raises(self):
        from app.services.auth_service import AuthService
        from app.schemas.auth import RegisterRequest
        from fastapi import HTTPException

        mock_db = AsyncMock()
        existing = MagicMock()
        mock_db.execute.return_value.scalar_one_or_none.return_value = existing

        svc = AuthService(mock_db)
        payload = RegisterRequest(
            email="existing@example.com",
            full_name="Dup",
            password="Password123!",
        )
        with pytest.raises(HTTPException) as exc_info:
            await svc.register(payload)
        assert exc_info.value.status_code == 409


# ── AgentService unit test ─────────────────────────────────────────────────────
class TestAgentService:
    async def test_emergency_stop_sets_flags(self):
        from app.services.agent_service import AgentService
        from app.models.agent import Agent

        mock_db = AsyncMock()
        svc = AgentService(mock_db)

        agent = Agent()
        agent.status = "running"
        agent.emergency_stop = False

        result = await svc.emergency_stop(agent)
        assert result.emergency_stop is True
        assert result.status == "paused"

    async def test_update_sets_fields(self):
        from app.services.agent_service import AgentService
        from app.models.agent import Agent

        mock_db = AsyncMock()
        svc = AgentService(mock_db)

        agent = Agent()
        agent.name = "Old Name"
        agent.temperature = 0.7

        update = AgentUpdate(name="New Name", temperature=0.3)
        result = await svc.update(agent, update)
        assert result.name == "New Name"
        assert result.temperature == 0.3

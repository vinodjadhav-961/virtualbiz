"""
tests/test_business.py
Tests for BusinessService and DepartmentService logic.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from app.schemas.business import BusinessCreate, BusinessUpdate
from app.schemas.department import DepartmentCreate


class TestBudgetModel:
    """Test Budget model computed properties."""

    def test_utilization_pct(self):
        from app.models.budget import Budget
        b = Budget()
        b.total_cap = 100
        b.amount_spent = 75
        b.alert_threshold = 80.0
        assert b.utilization_pct == 75.0
        assert not b.is_over_threshold
        assert not b.is_exhausted

    def test_over_threshold(self):
        from app.models.budget import Budget
        b = Budget()
        b.total_cap = 100
        b.amount_spent = 85
        b.alert_threshold = 80.0
        assert b.is_over_threshold
        assert not b.is_exhausted

    def test_exhausted(self):
        from app.models.budget import Budget
        b = Budget()
        b.total_cap = 100
        b.amount_spent = 100
        b.alert_threshold = 80.0
        assert b.is_exhausted
        assert b.is_over_threshold


class TestBusinessSchema:
    def test_valid_creation(self):
        payload = BusinessCreate(
            name="Acme Corp",
            mission="Dominate the world",
            monthly_revenue_goal=50000,
        )
        assert payload.name == "Acme Corp"
        assert payload.monthly_revenue_goal == 50000

    def test_negative_revenue_goal_rejected(self):
        with pytest.raises(Exception):
            BusinessCreate(name="Bad Corp", monthly_revenue_goal=-1)


class TestAgentSchema:
    def test_valid_agent(self):
        from app.schemas.agent import AgentCreate
        agent = AgentCreate(
            name="Sales Bot",
            role="Sales Representative",
            model_type="local",
            model_name="llama3",
            temperature=0.7,
            max_tokens=2048,
            budget_cap=10.0,
        )
        assert agent.model_type == "local"
        assert agent.temperature == 0.7

    def test_invalid_model_type(self):
        from app.schemas.agent import AgentCreate
        with pytest.raises(Exception):
            AgentCreate(
                name="Bad Bot",
                role="Tester",
                model_type="invalid_type",
            )

    def test_temperature_out_of_range(self):
        from app.schemas.agent import AgentCreate
        with pytest.raises(Exception):
            AgentCreate(name="Bot", role="Bot", temperature=5.0)

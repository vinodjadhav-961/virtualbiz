"""
tests/test_agents_api.py
Integration tests for /agents endpoints.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from conftest import auth_headers


class TestAgentAPI:
    async def test_create_agent(
        self, client: AsyncClient, user, business, department
    ):
        resp = await client.post(
            f"/api/v1/departments/{department.id}/agents",
            json={
                "name": "Outreach Bot",
                "role": "SDR",
                "model_type": "local",
                "model_name": "llama3",
                "temperature": 0.7,
                "max_tokens": 2048,
                "budget_cap": 10.0,
                "memory_enabled": True,
                "manual_approval": False,
            },
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Outreach Bot"
        assert data["status"] == "idle"
        assert data["emergency_stop"] is False

    async def test_invalid_model_type_rejected(
        self, client: AsyncClient, user, business, department
    ):
        resp = await client.post(
            f"/api/v1/departments/{department.id}/agents",
            json={"name": "Bad", "role": "Bot", "model_type": "banana"},
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 422

    async def test_temperature_out_of_range(
        self, client: AsyncClient, user, business, department
    ):
        resp = await client.post(
            f"/api/v1/departments/{department.id}/agents",
            json={"name": "Hot", "role": "Bot", "temperature": 9.9},
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 422

    async def test_list_agents(self, client: AsyncClient, user, business, department, agent):
        resp = await client.get(
            f"/api/v1/departments/{department.id}/agents",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        ids = [a["id"] for a in resp.json()]
        assert str(agent.id) in ids

    async def test_get_agent(self, client: AsyncClient, user, business, agent):
        resp = await client.get(
            f"/api/v1/agents/{agent.id}",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == str(agent.id)

    async def test_update_agent(self, client: AsyncClient, user, business, agent):
        resp = await client.put(
            f"/api/v1/agents/{agent.id}",
            json={"name": "Renamed Bot", "temperature": 0.5},
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Renamed Bot"

    async def test_emergency_stop(self, client: AsyncClient, user, business, agent):
        resp = await client.post(
            f"/api/v1/agents/{agent.id}/stop",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["emergency_stop"] is True
        assert data["status"] == "paused"

    async def test_delete_agent(self, client: AsyncClient, user, business, department, db_session):
        from conftest import make_agent
        a = await make_agent(db_session, department, business)
        resp = await client.delete(
            f"/api/v1/agents/{a.id}",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 204


class TestTaskAPI:
    async def test_create_task(self, client: AsyncClient, user, business, agent):
        resp = await client.post(
            "/api/v1/tasks",
            json={
                "business_id": str(business.id),
                "agent_id": str(agent.id),
                "title": "Send 10 outreach emails",
                "description": "Target SaaS companies",
                "priority": "high",
                "requires_approval": False,
            },
            headers=auth_headers(user),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Send 10 outreach emails"
        assert data["status"] == "pending"
        assert data["priority"] == "high"

    async def test_invalid_priority_rejected(self, client: AsyncClient, user, business):
        resp = await client.post(
            "/api/v1/tasks",
            json={
                "business_id": str(business.id),
                "title": "Bad Task",
                "priority": "ultra_mega_critical",
            },
            headers=auth_headers(user),
        )
        assert resp.status_code == 422

    async def test_list_tasks(self, client: AsyncClient, user, business, task):
        resp = await client.get(
            "/api/v1/tasks",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        ids = [t["id"] for t in resp.json()]
        assert str(task.id) in ids

    async def test_filter_tasks_by_status(self, client: AsyncClient, user, business, task):
        resp = await client.get(
            "/api/v1/tasks",
            params={"business_id": str(business.id), "status": "pending"},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        for t in resp.json():
            assert t["status"] == "pending"

    async def test_approve_task(self, client: AsyncClient, user, business, db_session):
        from conftest import make_task
        t = await make_task(db_session, business)
        resp = await client.post(
            f"/api/v1/tasks/{t.id}/approve",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "queued"
        assert resp.json()["approved_by"] == str(user.id)

    async def test_cancel_task(self, client: AsyncClient, user, business, task):
        resp = await client.post(
            f"/api/v1/tasks/{task.id}/cancel",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "cancelled"

    async def test_cancel_completed_task_fails(self, client: AsyncClient, user, business, db_session):
        from conftest import make_task
        t = await make_task(db_session, business)
        t.status = "completed"
        await db_session.flush()

        resp = await client.post(
            f"/api/v1/tasks/{t.id}/cancel",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 400

    async def test_get_task_executions(self, client: AsyncClient, user, business, task):
        resp = await client.get(
            f"/api/v1/tasks/{task.id}/executions",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

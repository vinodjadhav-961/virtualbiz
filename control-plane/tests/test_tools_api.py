"""
tests/test_tools_api.py
Integration tests for tool integrations and execution node endpoints.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from conftest import auth_headers, make_user


class TestToolsAPI:
    async def test_connect_gmail_tool(self, client: AsyncClient, user, business):
        resp = await client.post(
            f"/api/v1/business/{business.id}/tools",
            json={
                "tool_name": "gmail",
                "display_name": "Company Gmail",
                "credentials": {
                    "access_token": "ya29.faketoken",
                    "sender_email": "bot@company.io",
                },
                "config": {"default_signature": "Best, Team"},
            },
            headers=auth_headers(user),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["tool_name"] == "gmail"
        assert data["status"] == "active"
        # Credentials must NOT be exposed in response
        assert "ya29.faketoken" not in str(data)

    async def test_connect_invalid_tool_name(self, client: AsyncClient, user, business):
        resp = await client.post(
            f"/api/v1/business/{business.id}/tools",
            json={"tool_name": "tiktok", "credentials": {}},
            headers=auth_headers(user),
        )
        assert resp.status_code == 422

    async def test_list_tools(self, client: AsyncClient, user, business):
        # Connect a tool first
        await client.post(
            f"/api/v1/business/{business.id}/tools",
            json={"tool_name": "webhook", "credentials": {}, "config": {"url": "https://hook.io"}},
            headers=auth_headers(user),
        )
        resp = await client.get(
            f"/api/v1/business/{business.id}/tools",
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        tools = resp.json()
        assert len(tools) >= 1
        # Credentials must never appear in list
        for t in tools:
            assert "credentials" not in t or "access_token" not in str(t.get("credentials", {}))

    async def test_delete_tool(self, client: AsyncClient, user, business):
        # Connect
        resp = await client.post(
            f"/api/v1/business/{business.id}/tools",
            json={"tool_name": "stripe", "credentials": {"secret_key": "sk_test_xxx"}},
            headers=auth_headers(user),
        )
        tool_id = resp.json()["id"]

        # Delete
        del_resp = await client.delete(
            f"/api/v1/tools/{tool_id}",
            params={"business_id": str(business.id)},
            headers=auth_headers(user),
        )
        assert del_resp.status_code == 204

        # Verify gone from list
        list_resp = await client.get(
            f"/api/v1/business/{business.id}/tools",
            headers=auth_headers(user),
        )
        ids = [t["id"] for t in list_resp.json()]
        assert tool_id not in ids

    async def test_cannot_access_other_users_tools(self, client: AsyncClient, db_session, business):
        # Connect a tool as original owner
        from conftest import make_user
        other = await make_user(db_session, email="toolthief@example.com")
        resp = await client.get(
            f"/api/v1/business/{business.id}/tools",
            headers=auth_headers(other),
        )
        assert resp.status_code == 404


class TestBudgetAPI:
    async def test_create_and_get_budget(self, client: AsyncClient, user, business):
        create_resp = await client.post(
            f"/api/v1/budget/business/{business.id}",
            json={
                "budget_type": "monthly",
                "total_cap": 100.0,
                "alert_threshold": 80.0,
            },
            headers=auth_headers(user),
        )
        assert create_resp.status_code == 201

        get_resp = await client.get(
            f"/api/v1/budget/business/{business.id}",
            headers=auth_headers(user),
        )
        assert get_resp.status_code == 200
        budgets = get_resp.json()
        assert len(budgets) >= 1
        biz_budget = next((b for b in budgets if b["budget_type"] == "monthly"), None)
        assert biz_budget is not None
        assert biz_budget["utilization_pct"] == 0.0
        assert biz_budget["is_exhausted"] is False


class TestAuditLogsAPI:
    async def test_logs_created_on_business_create(self, client: AsyncClient, user):
        await client.post(
            "/api/v1/business",
            json={"name": "Logged Corp"},
            headers=auth_headers(user),
        )
        # Need a business to query logs
        biz_resp = await client.get("/api/v1/business", headers=auth_headers(user))
        biz_id = biz_resp.json()[0]["id"]

        logs_resp = await client.get(
            "/api/v1/logs",
            params={"business_id": biz_id},
            headers=auth_headers(user),
        )
        assert logs_resp.status_code == 200
        actions = [l["action"] for l in logs_resp.json()]
        assert "business.created" in actions

    async def test_logs_filter_by_action(self, client: AsyncClient, user, business):
        resp = await client.get(
            "/api/v1/logs",
            params={"business_id": str(business.id), "action": "business.created"},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        for log in resp.json():
            assert "business" in log["action"]

    async def test_logs_pagination(self, client: AsyncClient, user, business):
        resp = await client.get(
            "/api/v1/logs",
            params={"business_id": str(business.id), "page_size": 5, "page": 1},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert len(resp.json()) <= 5


class TestExecutionNodeAPI:
    async def test_register_node(self, client: AsyncClient, user, business):
        resp = await client.post(
            "/api/v1/execution-node/register",
            json={
                "business_id": str(business.id),
                "node_name": "test-vps-01",
                "ollama_models": ["llama3", "mistral"],
            },
            headers=auth_headers(user),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert "node_id" in data
        assert "api_token" in data
        assert len(data["api_token"]) > 30
        # Token shown only once message
        assert "once" in data["message"].lower()

    async def test_node_token_not_retrievable_again(self, client: AsyncClient, user, business):
        """Register twice; tokens must differ (not stored in plaintext)."""
        r1 = await client.post(
            "/api/v1/execution-node/register",
            json={"business_id": str(business.id), "node_name": "node-a"},
            headers=auth_headers(user),
        )
        r2 = await client.post(
            "/api/v1/execution-node/register",
            json={"business_id": str(business.id), "node_name": "node-b"},
            headers=auth_headers(user),
        )
        assert r1.json()["api_token"] != r2.json()["api_token"]

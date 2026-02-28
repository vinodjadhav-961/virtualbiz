"""
tests/test_business_api.py
Integration tests for /business and /departments endpoints.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from conftest import auth_headers, make_user, make_business


class TestBusinessCRUD:
    async def test_create_business(self, client: AsyncClient, user):
        resp = await client.post(
            "/api/v1/business",
            json={
                "name": "Acme Corp",
                "mission": "Automate the world",
                "industry": "SaaS",
                "monthly_revenue_goal": 100000,
            },
            headers=auth_headers(user),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Acme Corp"
        assert data["owner_id"] == str(user.id)
        assert data["status"] == "active"

    async def test_create_requires_auth(self, client: AsyncClient):
        resp = await client.post("/api/v1/business", json={"name": "Ghost"})
        assert resp.status_code == 401

    async def test_list_businesses(self, client: AsyncClient, user, business):
        resp = await client.get("/api/v1/business", headers=auth_headers(user))
        assert resp.status_code == 200
        ids = [b["id"] for b in resp.json()]
        assert str(business.id) in ids

    async def test_list_only_own_businesses(self, client: AsyncClient, db_session, business):
        """User B must not see User A's businesses."""
        user_b = await make_user(db_session, email="userb@example.com")
        resp = await client.get("/api/v1/business", headers=auth_headers(user_b))
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_get_business(self, client: AsyncClient, user, business):
        resp = await client.get(
            f"/api/v1/business/{business.id}",
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == str(business.id)

    async def test_get_other_users_business_returns_404(
        self, client: AsyncClient, db_session, business
    ):
        other = await make_user(db_session, email="other@example.com")
        resp = await client.get(
            f"/api/v1/business/{business.id}",
            headers=auth_headers(other),
        )
        assert resp.status_code == 404

    async def test_update_business(self, client: AsyncClient, user, business):
        resp = await client.put(
            f"/api/v1/business/{business.id}",
            json={"name": "Updated Corp", "status": "active"},
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Corp"

    async def test_delete_business(self, client: AsyncClient, user, db_session):
        biz = await make_business(db_session, user)
        resp = await client.delete(
            f"/api/v1/business/{biz.id}",
            headers=auth_headers(user),
        )
        assert resp.status_code == 204

        # Verify soft-deleted — no longer in list
        list_resp = await client.get("/api/v1/business", headers=auth_headers(user))
        ids = [b["id"] for b in list_resp.json()]
        assert str(biz.id) not in ids

    async def test_negative_revenue_goal_rejected(self, client: AsyncClient, user):
        resp = await client.post(
            "/api/v1/business",
            json={"name": "Bad", "monthly_revenue_goal": -500},
            headers=auth_headers(user),
        )
        assert resp.status_code == 422


class TestDepartmentAPI:
    async def test_create_department(self, client: AsyncClient, user, business):
        resp = await client.post(
            f"/api/v1/business/{business.id}/departments",
            json={"name": "Marketing", "objective": "Drive leads", "budget_cap": 500},
            headers=auth_headers(user),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Marketing"
        assert data["business_id"] == str(business.id)

    async def test_list_departments(self, client: AsyncClient, user, business, department):
        resp = await client.get(
            f"/api/v1/business/{business.id}/departments",
            headers=auth_headers(user),
        )
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    async def test_department_in_wrong_business_404(
        self, client: AsyncClient, db_session, department
    ):
        other_user = await make_user(db_session, email="dep_other@example.com")
        other_biz = await make_business(db_session, other_user)
        resp = await client.get(
            f"/api/v1/departments/{department.id}",
            params={"business_id": str(other_biz.id)},
            headers=auth_headers(other_user),
        )
        assert resp.status_code == 404

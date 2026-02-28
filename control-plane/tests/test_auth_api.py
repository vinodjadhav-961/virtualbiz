"""
tests/test_auth_api.py
Full integration tests for the /auth/* endpoints.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from conftest import auth_headers, make_user


class TestRegister:
    async def test_register_success(self, client: AsyncClient, db_session: AsyncSession):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "newuser@example.com",
            "full_name": "New User",
            "password": "SecurePass123!",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "newuser@example.com"
        assert data["full_name"] == "New User"
        assert "hashed_pw" not in data   # never expose hash

    async def test_register_duplicate_email(self, client: AsyncClient, user):
        resp = await client.post("/api/v1/auth/register", json={
            "email": user.email,
            "full_name": "Duplicate",
            "password": "Password123!",
        })
        assert resp.status_code == 409
        assert "already registered" in resp.json()["detail"].lower()

    async def test_register_short_password(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "short@example.com",
            "full_name": "Short Pass",
            "password": "abc",
        })
        assert resp.status_code == 422  # Pydantic validation

    async def test_register_invalid_email(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "not-an-email",
            "full_name": "Bad Email",
            "password": "Password123!",
        })
        assert resp.status_code == 422


class TestLogin:
    async def test_login_success(self, client: AsyncClient, user):
        resp = await client.post("/api/v1/auth/login", json={
            "email": user.email,
            "password": "Password123!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient, user):
        resp = await client.post("/api/v1/auth/login", json={
            "email": user.email,
            "password": "WrongPassword!",
        })
        assert resp.status_code == 401

    async def test_login_nonexistent_email(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "nobody@example.com",
            "password": "Password123!",
        })
        assert resp.status_code == 401

    async def test_me_endpoint(self, client: AsyncClient, user):
        resp = await client.get(
            "/api/v1/auth/me",
            headers=auth_headers(user)
        )
        assert resp.status_code == 200
        assert resp.json()["email"] == user.email

    async def test_me_without_token(self, client: AsyncClient):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    async def test_me_with_invalid_token(self, client: AsyncClient):
        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        assert resp.status_code == 401

    async def test_refresh_token(self, client: AsyncClient, user):
        # First get tokens via login
        login_resp = await client.post("/api/v1/auth/login", json={
            "email": user.email, "password": "Password123!"
        })
        refresh_token = login_resp.json()["refresh_token"]

        # Now refresh
        resp = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh_token
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_refresh_with_access_token_fails(self, client: AsyncClient, user):
        """Access tokens must not work as refresh tokens."""
        login_resp = await client.post("/api/v1/auth/login", json={
            "email": user.email, "password": "Password123!"
        })
        access_token = login_resp.json()["access_token"]

        resp = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": access_token
        })
        assert resp.status_code == 401

"""
tests/conftest.py
Shared pytest fixtures for the VirtualBiz control-plane test suite.

Strategy:
  - Uses SQLite in-memory via aiosqlite for speed (no Postgres required)
  - Overrides the app's DB and Redis dependencies with test doubles
  - Provides ready-made User, Business, Department, Agent, Task factories
"""
from __future__ import annotations

import asyncio
import uuid
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

# ── Minimal env so Settings doesn't blow up ────────────────────────────────────
import os
os.environ.setdefault("SECRET_KEY", "test-secret-key-32-bytes-minimum!!")
os.environ.setdefault("ENCRYPTION_KEY", "Oy_yiQjVygHRCvZBzL3FPDXHKU9Ei0qqsW1kDAzgDR4=")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

from app.db.base import Base
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.user import User
from app.models.business import Business
from app.models.department import Department
from app.models.agent import Agent
from app.models.task import Task

# ── In-memory SQLite engine ────────────────────────────────────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False,
)
TestSessionFactory = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def create_tables():
    """Create all tables once per test session."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield a fresh transactional session, rolled back after each test."""
    async with TestSessionFactory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """AsyncClient wired to the FastAPI app with overridden DB session."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ── Helper factories ───────────────────────────────────────────────────────────
async def make_user(
    db: AsyncSession,
    email: str = "test@example.com",
    password: str = "Password123!",
    full_name: str = "Test User",
) -> User:
    user = User(
        email=email,
        full_name=full_name,
        hashed_pw=hash_password(password),
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    await db.flush()
    return user


async def make_business(db: AsyncSession, owner: User) -> Business:
    biz = Business(
        owner_id=owner.id,
        name="Test Corp",
        mission="Automate everything",
        monthly_revenue_goal=50000,
        status="active",
    )
    db.add(biz)
    await db.flush()
    return biz


async def make_department(db: AsyncSession, business: Business) -> Department:
    dept = Department(
        business_id=business.id,
        name="Sales",
        objective="Close deals",
        budget_cap=100.0,
        status="active",
    )
    db.add(dept)
    await db.flush()
    return dept


async def make_agent(db: AsyncSession, dept: Department, business: Business) -> Agent:
    agent = Agent(
        department_id=dept.id,
        business_id=business.id,
        name="Sales Bot",
        role="SDR",
        model_type="local",
        model_name="llama3",
        temperature=0.7,
        max_tokens=2048,
        budget_cap=5.0,
        status="idle",
        memory_enabled=True,
    )
    db.add(agent)
    await db.flush()
    return agent


async def make_task(db: AsyncSession, business: Business, agent: Agent = None) -> Task:
    task = Task(
        business_id=business.id,
        agent_id=agent.id if agent else None,
        title="Send outreach emails",
        description="Draft and send 10 personalized emails",
        priority="high",
        status="pending",
        input_data={"target_count": 10},
    )
    db.add(task)
    await db.flush()
    return task


def auth_headers(user: User) -> dict:
    """Return Authorization header dict for a given user."""
    token = create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}


# ── Fixtures wrapping factories ────────────────────────────────────────────────
@pytest_asyncio.fixture
async def user(db_session):
    return await make_user(db_session)


@pytest_asyncio.fixture
async def business(db_session, user):
    return await make_business(db_session, user)


@pytest_asyncio.fixture
async def department(db_session, business):
    return await make_department(db_session, business)


@pytest_asyncio.fixture
async def agent(db_session, department, business):
    return await make_agent(db_session, department, business)


@pytest_asyncio.fixture
async def task(db_session, business, agent):
    return await make_task(db_session, business, agent)

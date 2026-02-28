"""
scripts/seed_demo.py
Creates a complete demo workspace for development and testing.
Run: docker exec -it virtualbiz-api-1 python scripts/seed_demo.py
"""
from __future__ import annotations

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.core.config import settings
from app.core.security import hash_password, encrypt_credentials
from app.models.user import User
from app.models.business import Business
from app.models.department import Department
from app.models.agent import Agent
from app.models.tool_integration import ToolIntegration
from app.models.budget import Budget
from app.db.base import Base

DEMO_EMAIL = "demo@virtualbiz.io"
DEMO_PASSWORD = "DemoPass123!"


async def seed():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with Session() as db:
        # Check if already seeded
        from sqlalchemy import select
        existing = await db.execute(select(User).where(User.email == DEMO_EMAIL))
        if existing.scalar_one_or_none():
            print("⚡ Demo data already exists. Skipping.")
            return

        print("🌱 Seeding demo workspace...")

        # ── User ──────────────────────────────────────────────────────────────
        user = User(
            email=DEMO_EMAIL,
            full_name="Demo User",
            hashed_pw=hash_password(DEMO_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        await db.flush()
        print(f"  ✓ User: {DEMO_EMAIL} / {DEMO_PASSWORD}")

        # ── Business ──────────────────────────────────────────────────────────
        business = Business(
            owner_id=user.id,
            name="Acme AI Startup",
            mission="Automate B2B sales and operations with AI agents",
            industry="SaaS",
            monthly_revenue_goal=50000,
            status="active",
        )
        db.add(business)
        await db.flush()
        print(f"  ✓ Business: {business.name} ({business.id})")

        # ── Budget ────────────────────────────────────────────────────────────
        budget = Budget(
            business_id=business.id,
            budget_type="monthly",
            total_cap=100.0,
            alert_threshold=80.0,
            amount_spent=12.45,
            status="active",
        )
        db.add(budget)

        # ── Departments ───────────────────────────────────────────────────────
        depts = []
        for name, objective, cap in [
            ("Sales", "Generate and qualify leads, close deals", 30.0),
            ("Marketing", "Create content and run campaigns", 20.0),
            ("Operations", "Handle logistics and customer success", 20.0),
        ]:
            dept = Department(
                business_id=business.id,
                name=name,
                objective=objective,
                budget_cap=cap,
                status="active",
            )
            db.add(dept)
            depts.append(dept)
        await db.flush()
        print(f"  ✓ {len(depts)} departments created")

        # ── Tool integrations ─────────────────────────────────────────────────
        webhook_tool = ToolIntegration(
            business_id=business.id,
            tool_name="webhook",
            display_name="Zapier Webhook",
            credentials=encrypt_credentials({"bearer_token": "demo-webhook-token"}),
            config={"url": "https://hooks.zapier.com/hooks/catch/demo/"},
            status="active",
            created_by=user.id,
        )
        http_tool = ToolIntegration(
            business_id=business.id,
            tool_name="http",
            display_name="CRM REST API",
            credentials=encrypt_credentials({
                "auth_type": "api_key",
                "api_key": "demo-crm-key",
                "header_name": "X-Api-Key",
            }),
            config={},
            status="active",
            created_by=user.id,
        )
        db.add(webhook_tool)
        db.add(http_tool)
        await db.flush()
        print("  ✓ 2 tool integrations connected")

        # ── Agents ────────────────────────────────────────────────────────────
        agents_data = [
            {
                "name": "Sarah — SDR",
                "role": "Sales Development Representative",
                "dept": depts[0],
                "system_prompt": (
                    "You are Sarah, a professional SDR. "
                    "Your goal is to research prospects and send personalized outreach. "
                    "Always be helpful, concise, and focused on value."
                ),
                "tool_access": [str(webhook_tool.id), str(http_tool.id)],
                "budget_cap": 10.0,
            },
            {
                "name": "Marcus — Closer",
                "role": "Account Executive",
                "dept": depts[0],
                "system_prompt": (
                    "You are Marcus, a senior Account Executive. "
                    "You handle qualified leads and drive deals to close. "
                    "Be persuasive, data-driven, and always propose clear next steps."
                ),
                "tool_access": [],
                "budget_cap": 15.0,
            },
            {
                "name": "Luna — Content",
                "role": "Content Marketing Specialist",
                "dept": depts[1],
                "system_prompt": (
                    "You are Luna, a creative content marketer. "
                    "You write blog posts, social content, and email campaigns. "
                    "Match the brand voice: professional yet approachable."
                ),
                "tool_access": [str(webhook_tool.id)],
                "budget_cap": 8.0,
            },
            {
                "name": "Max — Ops",
                "role": "Operations Coordinator",
                "dept": depts[2],
                "system_prompt": (
                    "You are Max, the operations coordinator. "
                    "You track deliverables, coordinate between teams, and resolve blockers. "
                    "Be systematic, proactive, and detail-oriented."
                ),
                "tool_access": [str(http_tool.id)],
                "budget_cap": 5.0,
            },
        ]

        for a_data in agents_data:
            agent = Agent(
                department_id=a_data["dept"].id,
                business_id=business.id,
                name=a_data["name"],
                role=a_data["role"],
                model_type="local",
                model_name="llama3",
                temperature=0.7,
                max_tokens=2048,
                system_prompt=a_data["system_prompt"],
                tool_access=a_data["tool_access"],
                budget_cap=a_data["budget_cap"],
                budget_spent=0.0,
                status="idle",
                memory_enabled=True,
                manual_approval=False,
                emergency_stop=False,
            )
            db.add(agent)

        await db.flush()
        print(f"  ✓ {len(agents_data)} agents deployed")

        await db.commit()

    print("")
    print("🎉 Demo workspace ready!")
    print(f"   Login:    {DEMO_EMAIL}")
    print(f"   Password: {DEMO_PASSWORD}")
    print(f"   URL:      http://localhost:3000")
    print("")


if __name__ == "__main__":
    asyncio.run(seed())

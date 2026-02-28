"""
app/services/budget_service.py
Budget tracking with enforcement and alerting.
"""
from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import structlog

from app.models.budget import Budget
from app.schemas.task import BudgetCreate, BudgetUpdate  # type: ignore[attr-defined]

logger = structlog.get_logger()


class BudgetService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, business_id: UUID, payload) -> Budget:
        budget = Budget(business_id=business_id, **payload.model_dump())
        self.db.add(budget)
        await self.db.flush()
        return budget

    async def get_for_business(self, business_id: UUID) -> List[Budget]:
        result = await self.db.execute(
            select(Budget).where(
                Budget.business_id == business_id,
                Budget.status == "active",
            )
        )
        return list(result.scalars().all())

    async def get_for_agent(self, agent_id: UUID, business_id: UUID) -> Optional[Budget]:
        result = await self.db.execute(
            select(Budget).where(
                Budget.agent_id == agent_id,
                Budget.business_id == business_id,
                Budget.status == "active",
            )
        )
        return result.scalar_one_or_none()

    async def charge(
        self,
        business_id: UUID,
        amount: float,
        agent_id: Optional[UUID] = None,
    ) -> None:
        """
        Deduct amount from relevant budgets.
        Raises HTTP 402 if any budget is exhausted.
        """
        budgets_q = select(Budget).where(
            Budget.business_id == business_id,
            Budget.status == "active",
        )
        if agent_id:
            # Enforce both agent-level and business-level
            agent_budget_q = budgets_q.where(Budget.agent_id == agent_id)
            agent_result = await self.db.execute(agent_budget_q)
            agent_budget = agent_result.scalar_one_or_none()
            if agent_budget:
                if agent_budget.is_exhausted:
                    raise HTTPException(402, detail="Agent budget exhausted")
                agent_budget.amount_spent = float(agent_budget.amount_spent) + amount
                if agent_budget.is_over_threshold:
                    logger.warning(
                        "budget_threshold_alert",
                        budget_id=str(agent_budget.id),
                        utilization=agent_budget.utilization_pct,
                    )

        # Business-level budget
        biz_q = budgets_q.where(Budget.agent_id.is_(None), Budget.department_id.is_(None))
        biz_result = await self.db.execute(biz_q)
        biz_budget = biz_result.scalar_one_or_none()
        if biz_budget:
            if biz_budget.is_exhausted:
                raise HTTPException(402, detail="Business budget exhausted")
            biz_budget.amount_spent = float(biz_budget.amount_spent) + amount

    async def update(self, budget: Budget, payload) -> Budget:
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(budget, field, value)
        return budget

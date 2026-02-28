"""
app/api/v1/budget.py
"""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db
from app.models.user import User
from app.services.business_service import BusinessService
from app.services.budget_service import BudgetService

router = APIRouter(prefix="/budget", tags=["Budget"])


@router.get("/business/{business_id}")
async def get_business_budgets(
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    budgets = await BudgetService(db).get_for_business(business_id)
    return [
        {
            "id": str(b.id), "budget_type": b.budget_type,
            "total_cap": float(b.total_cap), "amount_spent": float(b.amount_spent),
            "utilization_pct": b.utilization_pct, "is_over_threshold": b.is_over_threshold,
            "is_exhausted": b.is_exhausted, "status": b.status,
        }
        for b in budgets
    ]


@router.post("/business/{business_id}", status_code=201)
async def create_budget(
    business_id: UUID,
    payload: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.budget import Budget
    await BusinessService(db).get(business_id, current_user.id)
    budget = Budget(business_id=business_id, **payload)
    db.add(budget)
    await db.flush()
    return {"id": str(budget.id), "status": "created"}

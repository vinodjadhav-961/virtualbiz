"""
app/services/business_service.py
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.user import User
from app.schemas.business import BusinessCreate, BusinessUpdate


class BusinessService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, payload: BusinessCreate, owner: User) -> Business:
        biz = Business(
            owner_id=owner.id,
            **payload.model_dump(),
        )
        self.db.add(biz)
        await self.db.flush()
        return biz

    async def list_for_user(self, owner_id: UUID) -> List[Business]:
        result = await self.db.execute(
            select(Business).where(
                Business.owner_id == owner_id,
                Business.deleted_at.is_(None),
            )
        )
        return list(result.scalars().all())

    async def get(self, business_id: UUID, owner_id: UUID) -> Business:
        result = await self.db.execute(
            select(Business).where(
                Business.id == business_id,
                Business.owner_id == owner_id,
                Business.deleted_at.is_(None),
            )
        )
        biz = result.scalar_one_or_none()
        if not biz:
            raise HTTPException(status_code=404, detail="Business not found")
        return biz

    async def update(self, biz: Business, payload: BusinessUpdate) -> Business:
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(biz, field, value)
        return biz

    async def delete(self, biz: Business) -> None:
        biz.deleted_at = datetime.now(timezone.utc)

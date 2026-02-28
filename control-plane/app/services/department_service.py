"""
app/services/department_service.py
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.department import Department
from app.schemas.department import DepartmentCreate, DepartmentUpdate


class DepartmentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, business_id: UUID, payload: DepartmentCreate) -> Department:
        data = payload.model_dump()
        metadata = data.pop("metadata", {})
        dept = Department(business_id=business_id, metadata_=metadata, **data)
        self.db.add(dept)
        await self.db.flush()
        return dept

    async def list_for_business(self, business_id: UUID) -> List[Department]:
        result = await self.db.execute(
            select(Department).where(
                Department.business_id == business_id,
                Department.deleted_at.is_(None),
            )
        )
        return list(result.scalars().all())

    async def get(self, dept_id: UUID, business_id: UUID) -> Department:
        result = await self.db.execute(
            select(Department).where(
                Department.id == dept_id,
                Department.business_id == business_id,
                Department.deleted_at.is_(None),
            )
        )
        dept = result.scalar_one_or_none()
        if not dept:
            raise HTTPException(status_code=404, detail="Department not found")
        return dept

    async def update(self, dept: Department, payload: DepartmentUpdate) -> Department:
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(dept, field, value)
        return dept

    async def delete(self, dept: Department) -> None:
        dept.deleted_at = datetime.now(timezone.utc)

"""
app/api/v1/departments.py
"""
from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db
from app.models.user import User
from app.schemas.department import DepartmentCreate, DepartmentResponse, DepartmentUpdate
from app.services.business_service import BusinessService
from app.services.department_service import DepartmentService
from app.services.audit_service import AuditService

router = APIRouter(tags=["Departments"])


@router.post("/business/{business_id}/departments", response_model=DepartmentResponse, status_code=201)
async def create_department(
    business_id: UUID,
    payload: DepartmentCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)  # ownership check
    svc = DepartmentService(db)
    dept = await svc.create(business_id, payload)
    await AuditService(db).log(
        "department.created", business_id=business_id,
        user_id=current_user.id, resource="department", resource_id=dept.id,
    )
    return dept


@router.get("/business/{business_id}/departments", response_model=List[DepartmentResponse])
async def list_departments(
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    return await DepartmentService(db).list_for_business(business_id)


@router.get("/departments/{dept_id}", response_model=DepartmentResponse)
async def get_department(
    dept_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    return await DepartmentService(db).get(dept_id, business_id)


@router.put("/departments/{dept_id}", response_model=DepartmentResponse)
async def update_department(
    dept_id: UUID,
    business_id: UUID,
    payload: DepartmentUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = DepartmentService(db)
    dept = await svc.get(dept_id, business_id)
    return await svc.update(dept, payload)


@router.delete("/departments/{dept_id}", status_code=204)
async def delete_department(
    dept_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = DepartmentService(db)
    dept = await svc.get(dept_id, business_id)
    await svc.delete(dept)

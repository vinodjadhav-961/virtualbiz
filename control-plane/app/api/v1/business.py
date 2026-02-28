"""
app/api/v1/business.py
"""
from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db
from app.models.user import User
from app.schemas.business import BusinessCreate, BusinessResponse, BusinessUpdate
from app.services.business_service import BusinessService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/business", tags=["Business"])


@router.post("", response_model=BusinessResponse, status_code=201)
async def create_business(
    payload: BusinessCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    svc = BusinessService(db)
    biz = await svc.create(payload, current_user)
    await AuditService(db).log(
        "business.created", business_id=biz.id,
        user_id=current_user.id, resource="business", resource_id=biz.id,
    )
    return biz


@router.get("", response_model=List[BusinessResponse])
async def list_businesses(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    svc = BusinessService(db)
    return await svc.list_for_user(current_user.id)


@router.get("/{business_id}", response_model=BusinessResponse)
async def get_business(
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    svc = BusinessService(db)
    return await svc.get(business_id, current_user.id)


@router.put("/{business_id}", response_model=BusinessResponse)
async def update_business(
    business_id: UUID,
    payload: BusinessUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    svc = BusinessService(db)
    biz = await svc.get(business_id, current_user.id)
    updated = await svc.update(biz, payload)
    await AuditService(db).log(
        "business.updated", business_id=biz.id, user_id=current_user.id,
        resource="business", resource_id=biz.id,
    )
    return updated


@router.delete("/{business_id}", status_code=204)
async def delete_business(
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    svc = BusinessService(db)
    biz = await svc.get(business_id, current_user.id)
    await svc.delete(biz)
    await AuditService(db).log(
        "business.deleted", business_id=biz.id, user_id=current_user.id,
    )

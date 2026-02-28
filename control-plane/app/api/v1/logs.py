"""
app/api/v1/logs.py
"""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db, PaginationParams
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.business_service import BusinessService

router = APIRouter(prefix="/logs", tags=["Audit Logs"])


@router.get("")
async def get_logs(
    business_id: UUID,
    action: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    pagination: PaginationParams = Depends(),
):
    await BusinessService(db).get(business_id, current_user.id)
    logs = await AuditService(db).list_logs(
        business_id,
        action=action,
        limit=pagination.page_size,
        offset=pagination.offset,
    )
    return [
        {
            "id": str(log.id), "action": log.action,
            "resource": log.resource, "resource_id": str(log.resource_id) if log.resource_id else None,
            "user_id": str(log.user_id) if log.user_id else None,
            "agent_id": str(log.agent_id) if log.agent_id else None,
            "metadata": log.metadata_,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]

"""
app/api/v1/tools.py
"""
from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db
from app.models.user import User
from app.services.business_service import BusinessService
from app.services.tool_service import ToolService
from app.services.audit_service import AuditService

router = APIRouter(tags=["Tools"])


@router.post("/business/{business_id}/tools", status_code=201)
async def connect_tool(
    business_id: UUID,
    payload: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = ToolService(db)
    tool = await svc.create(
        business_id=business_id,
        tool_name=payload["tool_name"],
        display_name=payload.get("display_name"),
        credentials=payload.get("credentials", {}),
        config=payload.get("config", {}),
        created_by=current_user,
    )
    await AuditService(db).log(
        "tool.connected", business_id=business_id,
        user_id=current_user.id, resource="tool", resource_id=tool.id,
        metadata={"tool_name": tool.tool_name},
    )
    return {"id": str(tool.id), "tool_name": tool.tool_name, "status": tool.status}


@router.get("/business/{business_id}/tools")
async def list_tools(
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    tools = await ToolService(db).list_for_business(business_id)
    # Never expose raw credentials in list response
    return [
        {"id": str(t.id), "tool_name": t.tool_name, "display_name": t.display_name,
         "status": t.status, "config": t.config, "last_used_at": t.last_used_at}
        for t in tools
    ]


@router.delete("/tools/{tool_id}", status_code=204)
async def delete_tool(
    tool_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = ToolService(db)
    tool = await svc.get(tool_id, business_id)
    await svc.delete(tool)

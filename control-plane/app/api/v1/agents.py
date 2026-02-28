"""
app/api/v1/agents.py
"""
from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db
from app.models.user import User
from app.schemas.agent import AgentCreate, AgentResponse, AgentUpdate
from app.services.agent_service import AgentService
from app.services.business_service import BusinessService
from app.services.department_service import DepartmentService
from app.services.audit_service import AuditService

router = APIRouter(tags=["Agents"])


@router.post("/departments/{dept_id}/agents", response_model=AgentResponse, status_code=201)
async def create_agent(
    dept_id: UUID,
    business_id: UUID,
    payload: AgentCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    await DepartmentService(db).get(dept_id, business_id)
    agent = await AgentService(db).create(dept_id, business_id, payload)
    await AuditService(db).log(
        "agent.created", business_id=business_id,
        user_id=current_user.id, resource="agent", resource_id=agent.id,
    )
    return agent


@router.get("/departments/{dept_id}/agents", response_model=List[AgentResponse])
async def list_agents(
    dept_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    return await AgentService(db).list_for_department(dept_id)


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    return await AgentService(db).get(agent_id, business_id)


@router.put("/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID,
    business_id: UUID,
    payload: AgentUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = AgentService(db)
    agent = await svc.get(agent_id, business_id)
    updated = await svc.update(agent, payload)
    await AuditService(db).log(
        "agent.updated", business_id=business_id,
        user_id=current_user.id, resource="agent", resource_id=agent.id,
    )
    return updated


@router.post("/agents/{agent_id}/stop", response_model=AgentResponse)
async def emergency_stop(
    agent_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Immediately halt agent execution."""
    await BusinessService(db).get(business_id, current_user.id)
    svc = AgentService(db)
    agent = await svc.get(agent_id, business_id)
    stopped = await svc.emergency_stop(agent)
    await AuditService(db).log(
        "agent.emergency_stop", business_id=business_id,
        user_id=current_user.id, resource="agent", resource_id=agent.id,
    )
    return stopped


@router.delete("/agents/{agent_id}", status_code=204)
async def delete_agent(
    agent_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = AgentService(db)
    agent = await svc.get(agent_id, business_id)
    await svc.delete(agent)

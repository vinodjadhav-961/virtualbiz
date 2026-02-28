"""
app/services/agent_service.py
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import Agent
from app.schemas.agent import AgentCreate, AgentUpdate


class AgentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self, department_id: UUID, business_id: UUID, payload: AgentCreate
    ) -> Agent:
        agent = Agent(
            department_id=department_id,
            business_id=business_id,
            **payload.model_dump(),
        )
        self.db.add(agent)
        await self.db.flush()
        return agent

    async def list_for_department(self, department_id: UUID) -> List[Agent]:
        result = await self.db.execute(
            select(Agent).where(
                Agent.department_id == department_id,
                Agent.deleted_at.is_(None),
            )
        )
        return list(result.scalars().all())

    async def get(self, agent_id: UUID, business_id: UUID) -> Agent:
        result = await self.db.execute(
            select(Agent).where(
                Agent.id == agent_id,
                Agent.business_id == business_id,
                Agent.deleted_at.is_(None),
            )
        )
        agent = result.scalar_one_or_none()
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        return agent

    async def update(self, agent: Agent, payload: AgentUpdate) -> Agent:
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(agent, field, value)
        return agent

    async def emergency_stop(self, agent: Agent) -> Agent:
        agent.emergency_stop = True
        agent.status = "paused"
        return agent

    async def delete(self, agent: Agent) -> None:
        agent.deleted_at = datetime.now(timezone.utc)

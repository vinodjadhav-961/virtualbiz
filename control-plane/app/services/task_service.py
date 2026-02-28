"""
app/services/task_service.py
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.models.task_execution import TaskExecution
from app.schemas.task import TaskCreate, TaskUpdate


class TaskService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, payload: TaskCreate) -> Task:
        task = Task(**payload.model_dump())
        self.db.add(task)
        await self.db.flush()
        return task

    async def list_tasks(
        self,
        business_id: UUID,
        agent_id: Optional[UUID] = None,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Task]:
        q = select(Task).where(
            Task.business_id == business_id,
            Task.deleted_at.is_(None),
        )
        if agent_id:
            q = q.where(Task.agent_id == agent_id)
        if status:
            q = q.where(Task.status == status)
        q = q.order_by(Task.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(q)
        return list(result.scalars().all())

    async def get(self, task_id: UUID, business_id: UUID) -> Task:
        result = await self.db.execute(
            select(Task).where(
                Task.id == task_id,
                Task.business_id == business_id,
                Task.deleted_at.is_(None),
            )
        )
        task = result.scalar_one_or_none()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    async def update(self, task: Task, payload: TaskUpdate) -> Task:
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(task, field, value)
        return task

    async def approve(self, task: Task, approver_id: UUID) -> Task:
        task.approved_by = approver_id
        task.status = "queued"
        return task

    async def cancel(self, task: Task) -> Task:
        if task.status in ("completed", "cancelled"):
            raise HTTPException(400, detail="Task cannot be cancelled")
        task.status = "cancelled"
        return task

    async def get_executions(self, task_id: UUID) -> List[TaskExecution]:
        result = await self.db.execute(
            select(TaskExecution)
            .where(TaskExecution.task_id == task_id)
            .order_by(TaskExecution.step_number)
        )
        return list(result.scalars().all())

"""
app/api/v1/tasks.py
"""
from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db, PaginationParams
from app.models.user import User
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.services.business_service import BusinessService
from app.services.task_service import TaskService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(
    payload: TaskCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(payload.business_id, current_user.id)
    svc = TaskService(db)
    task = await svc.create(payload)
    await AuditService(db).log(
        "task.created", business_id=payload.business_id,
        user_id=current_user.id, resource="task", resource_id=task.id,
    )
    return task


@router.get("", response_model=List[TaskResponse])
async def list_tasks(
    business_id: UUID,
    agent_id: Optional[UUID] = Query(None),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    pagination: PaginationParams = Depends(),
):
    await BusinessService(db).get(business_id, current_user.id)
    return await TaskService(db).list_tasks(
        business_id,
        agent_id=agent_id,
        status=status,
        limit=pagination.page_size,
        offset=pagination.offset,
    )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    return await TaskService(db).get(task_id, business_id)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    business_id: UUID,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = TaskService(db)
    task = await svc.get(task_id, business_id)
    return await svc.update(task, payload)


@router.post("/{task_id}/approve", response_model=TaskResponse)
async def approve_task(
    task_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually approve a task requiring human sign-off."""
    await BusinessService(db).get(business_id, current_user.id)
    svc = TaskService(db)
    task = await svc.get(task_id, business_id)
    approved = await svc.approve(task, current_user.id)
    await AuditService(db).log(
        "task.approved", business_id=business_id,
        user_id=current_user.id, resource="task", resource_id=task.id,
    )
    return approved


@router.post("/{task_id}/cancel", response_model=TaskResponse)
async def cancel_task(
    task_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    svc = TaskService(db)
    task = await svc.get(task_id, business_id)
    return await svc.cancel(task)


@router.get("/{task_id}/executions")
async def get_task_executions(
    task_id: UUID,
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await BusinessService(db).get(business_id, current_user.id)
    await TaskService(db).get(task_id, business_id)
    executions = await TaskService(db).get_executions(task_id)
    return executions

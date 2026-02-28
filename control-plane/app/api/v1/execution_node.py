"""
app/api/v1/execution_node.py
Handles VPS node registration, heartbeat, task polling, and result ingestion.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db, get_node
from app.core.security import generate_node_token
from app.models.execution_node import ExecutionNode
from app.models.task import Task
from app.models.task_execution import TaskExecution
from app.models.user import User
from app.services.business_service import BusinessService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/execution-node", tags=["Execution Node"])


class NodeRegisterRequest(BaseModel):
    business_id: UUID
    node_name: str
    ollama_models: List[str] = []


class HeartbeatRequest(BaseModel):
    cpu_usage: float
    ram_usage: float
    ollama_models: List[str] = []


class TaskResultRequest(BaseModel):
    task_id: UUID
    step_number: int
    step_type: str
    input_payload: dict = {}
    output_payload: dict = {}
    tool_used: str | None = None
    tokens_used: int = 0
    cost: float = 0.0
    status: str = "completed"
    error_message: str | None = None
    duration_ms: int | None = None


@router.post("/register", status_code=201)
async def register_node(
    payload: NodeRegisterRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Register a VPS execution node. Returns a one-time API token."""
    await BusinessService(db).get(payload.business_id, current_user.id)

    raw_token, hashed_token = generate_node_token()
    node = ExecutionNode(
        business_id=payload.business_id,
        node_name=payload.node_name,
        api_token_hash=hashed_token,
        ollama_models=payload.ollama_models,
        status="offline",
    )
    db.add(node)
    await db.flush()

    await AuditService(db).log(
        "node.registered", business_id=payload.business_id,
        user_id=current_user.id, resource="execution_node", resource_id=node.id,
    )

    return {
        "node_id": str(node.id),
        "api_token": raw_token,   # shown ONCE — store securely on VPS
        "message": "Store the api_token securely. It will not be shown again.",
    }


@router.post("/heartbeat")
async def heartbeat(
    payload: HeartbeatRequest,
    node: ExecutionNode = Depends(get_node),
    db: AsyncSession = Depends(get_db),
):
    """VPS node sends periodic heartbeats with resource metrics."""
    node.status = "online"
    node.cpu_usage = payload.cpu_usage
    node.ram_usage = payload.ram_usage
    node.ollama_models = payload.ollama_models
    node.last_heartbeat = datetime.now(timezone.utc)
    return {"status": "ok"}


@router.get("/tasks")
async def poll_tasks(
    node: ExecutionNode = Depends(get_node),
    db: AsyncSession = Depends(get_db),
):
    """Node polls for queued tasks assigned to its business."""
    result = await db.execute(
        select(Task).where(
            Task.business_id == node.business_id,
            Task.status == "queued",
            Task.deleted_at.is_(None),
        ).limit(10)
    )
    tasks = result.scalars().all()

    return [
        {
            "task_id": str(t.id),
            "title": t.title,
            "description": t.description,
            "agent_id": str(t.agent_id) if t.agent_id else None,
            "input_data": t.input_data,
            "priority": t.priority,
        }
        for t in tasks
    ]


@router.post("/result")
async def post_result(
    payload: TaskResultRequest,
    node: ExecutionNode = Depends(get_node),
    db: AsyncSession = Depends(get_db),
):
    """Node reports step-level execution results back to control plane."""
    # Verify task belongs to this node's business
    result = await db.execute(
        select(Task).where(
            Task.id == payload.task_id,
            Task.business_id == node.business_id,
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")

    execution = TaskExecution(
        task_id=payload.task_id,
        agent_id=task.agent_id,
        node_id=str(node.id),
        step_number=payload.step_number,
        step_type=payload.step_type,
        input_payload=payload.input_payload,
        output_payload=payload.output_payload,
        tool_used=payload.tool_used,
        tokens_used=payload.tokens_used,
        cost=payload.cost,
        status=payload.status,
        error_message=payload.error_message,
        duration_ms=payload.duration_ms,
    )
    db.add(execution)

    # Update task status from terminal step
    if payload.status == "completed" and payload.step_type == "report":
        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        task.actual_cost = float(task.actual_cost or 0) + payload.cost
    elif payload.status == "failed":
        task.status = "failed"

    await db.flush()
    return {"status": "accepted", "execution_id": str(execution.id)}


@router.get("/status")
async def node_status(
    node: ExecutionNode = Depends(get_node),
):
    return {
        "node_id": str(node.id),
        "status": node.status,
        "cpu_usage": node.cpu_usage,
        "ram_usage": node.ram_usage,
        "ollama_models": node.ollama_models,
        "last_heartbeat": node.last_heartbeat.isoformat() if node.last_heartbeat else None,
    }

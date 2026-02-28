"""
app/models/task_execution.py
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Dict

from sqlalchemy import Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.task import Task


class TaskExecution(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "task_executions"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=False, index=True
    )
    agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True, index=True
    )
    node_id: Mapped[str | None] = mapped_column(String(255))
    step_number: Mapped[int] = mapped_column(Integer, default=1)
    step_type: Mapped[str | None] = mapped_column(String(100))
    # plan | tool_call | llm_call | report

    input_payload: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict)
    output_payload: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict)
    tool_used: Mapped[str | None] = mapped_column(String(100))
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    cost: Mapped[float] = mapped_column(Numeric(10, 6), default=0)
    status: Mapped[str] = mapped_column(String(50), default="running")
    error_message: Mapped[str | None] = mapped_column(Text)
    duration_ms: Mapped[int | None] = mapped_column(Integer)

    task: Mapped["Task"] = relationship("Task", back_populates="executions")

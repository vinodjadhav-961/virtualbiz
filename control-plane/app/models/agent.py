"""
app/models/agent.py
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Dict, List

from sqlalchemy import Boolean, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.department import Department
    from app.models.business import Business
    from app.models.agent_memory import AgentMemory
    from app.models.task import Task


class Agent(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "agents"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False, index=True
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("businesses.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(255), nullable=False)

    # LLM config
    model_type: Mapped[str] = mapped_column(String(50), default="local")   # local | cloud
    model_name: Mapped[str] = mapped_column(String(100), default="llama3")
    temperature: Mapped[float] = mapped_column(Float, default=0.7)
    max_tokens: Mapped[int] = mapped_column(Integer, default=2048)
    system_prompt: Mapped[str | None] = mapped_column(Text)

    # Tool & budget
    tool_access: Mapped[List[Any]] = mapped_column(JSONB, default=list)    # list of tool integration IDs
    budget_cap: Mapped[float] = mapped_column(Numeric(15, 2), default=0)
    budget_spent: Mapped[float] = mapped_column(Numeric(15, 2), default=0)

    # Hierarchy
    reporting_manager: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True
    )

    # Control flags
    status: Mapped[str] = mapped_column(String(50), default="idle", index=True)
    # idle | running | paused | error
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    manual_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    emergency_stop: Mapped[bool] = mapped_column(Boolean, default=False)
    config: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict)

    # relationships
    department: Mapped["Department"] = relationship("Department", back_populates="agents")
    business: Mapped["Business"] = relationship("Business")
    memories: Mapped[List["AgentMemory"]] = relationship(
        "AgentMemory", back_populates="agent", cascade="all, delete-orphan"
    )
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="agent")
    subordinates: Mapped[List["Agent"]] = relationship(
        "Agent", foreign_keys=[reporting_manager]
    )

    def __repr__(self) -> str:
        return f"<Agent {self.name} [{self.role}]>"

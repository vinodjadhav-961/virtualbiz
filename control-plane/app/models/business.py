"""
app/models/business.py
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Dict, List

from sqlalchemy import ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.department import Department
    from app.models.tool_integration import ToolIntegration
    from app.models.execution_node import ExecutionNode


class Business(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "businesses"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    mission: Mapped[str | None] = mapped_column(Text)
    industry: Mapped[str | None] = mapped_column(String(100))
    monthly_revenue_goal: Mapped[float] = mapped_column(Numeric(15, 2), default=0)
    status: Mapped[str] = mapped_column(String(50), default="active")  # active | paused | archived
    settings: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict)

    # relationships
    owner: Mapped["User"] = relationship("User", back_populates="businesses")
    departments: Mapped[List["Department"]] = relationship("Department", back_populates="business")
    tool_integrations: Mapped[List["ToolIntegration"]] = relationship(
        "ToolIntegration", back_populates="business"
    )
    execution_nodes: Mapped[List["ExecutionNode"]] = relationship(
        "ExecutionNode", back_populates="business"
    )

    def __repr__(self) -> str:
        return f"<Business {self.name}>"

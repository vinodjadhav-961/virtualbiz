"""
app/models/execution_node.py
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, List

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ExecutionNode(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "execution_nodes"

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("businesses.id"), nullable=False, index=True
    )
    node_name: Mapped[str] = mapped_column(String(255), nullable=False)
    api_token_hash: Mapped[str] = mapped_column(String, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    status: Mapped[str] = mapped_column(String(50), default="offline")
    # online | offline | degraded
    ollama_models: Mapped[List[Any]] = mapped_column(JSONB, default=list)
    cpu_usage: Mapped[float | None] = mapped_column(Float)
    ram_usage: Mapped[float | None] = mapped_column(Float)
    last_heartbeat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    business: Mapped["Business"] = relationship(  # type: ignore[name-defined]
        "Business", back_populates="execution_nodes"
    )

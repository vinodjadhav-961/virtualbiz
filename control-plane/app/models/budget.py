"""
app/models/budget.py
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Float, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Budget(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "budgets"

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("businesses.id"), nullable=False, index=True
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )
    agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True
    )
    budget_type: Mapped[str] = mapped_column(String(50), default="monthly")
    # monthly | task | agent
    total_cap: Mapped[float] = mapped_column(Numeric(15, 2), nullable=False)
    amount_spent: Mapped[float] = mapped_column(Numeric(15, 2), default=0)
    alert_threshold: Mapped[float] = mapped_column(Float, default=80.0)
    period_start: Mapped[date | None] = mapped_column(Date)
    period_end: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(50), default="active")

    @property
    def utilization_pct(self) -> float:
        if not self.total_cap:
            return 0.0
        return round((float(self.amount_spent) / float(self.total_cap)) * 100, 2)

    @property
    def is_over_threshold(self) -> bool:
        return self.utilization_pct >= self.alert_threshold

    @property
    def is_exhausted(self) -> bool:
        return float(self.amount_spent) >= float(self.total_cap)

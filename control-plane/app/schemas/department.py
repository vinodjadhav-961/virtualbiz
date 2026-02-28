"""
app/schemas/department.py
"""
from __future__ import annotations

from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    objective: Optional[str] = None
    budget_cap: float = Field(0, ge=0)
    metadata: Dict[str, Any] = {}


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    objective: Optional[str] = None
    budget_cap: Optional[float] = None
    status: Optional[str] = None


class DepartmentResponse(BaseModel):
    id: UUID
    business_id: UUID
    name: str
    objective: Optional[str]
    budget_cap: float
    status: str

    model_config = {"from_attributes": True}

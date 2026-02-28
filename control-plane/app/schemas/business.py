"""
app/schemas/business.py
"""
from __future__ import annotations

from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class BusinessCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    mission: Optional[str] = None
    industry: Optional[str] = None
    monthly_revenue_goal: float = Field(0, ge=0)
    settings: Dict[str, Any] = {}


class BusinessUpdate(BaseModel):
    name: Optional[str] = None
    mission: Optional[str] = None
    industry: Optional[str] = None
    monthly_revenue_goal: Optional[float] = None
    status: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


class BusinessResponse(BaseModel):
    id: UUID
    owner_id: UUID
    name: str
    mission: Optional[str]
    industry: Optional[str]
    monthly_revenue_goal: float
    status: str
    settings: Dict[str, Any]

    model_config = {"from_attributes": True}

"""
app/schemas/agent.py
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    role: str = Field(..., min_length=2, max_length=255)
    model_type: str = Field("local", pattern="^(local|cloud)$")
    model_name: str = "llama3"
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(2048, ge=256, le=32768)
    system_prompt: Optional[str] = None
    tool_access: List[str] = []          # list of ToolIntegration UUIDs
    budget_cap: float = Field(0, ge=0)
    reporting_manager: Optional[UUID] = None
    memory_enabled: bool = True
    manual_approval: bool = False
    config: Dict[str, Any] = {}


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    model_type: Optional[str] = None
    model_name: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    system_prompt: Optional[str] = None
    tool_access: Optional[List[str]] = None
    budget_cap: Optional[float] = None
    reporting_manager: Optional[UUID] = None
    memory_enabled: Optional[bool] = None
    manual_approval: Optional[bool] = None
    emergency_stop: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None


class AgentResponse(BaseModel):
    id: UUID
    department_id: UUID
    business_id: UUID
    name: str
    role: str
    model_type: str
    model_name: str
    temperature: float
    max_tokens: int
    tool_access: List[Any]
    budget_cap: float
    budget_spent: float
    status: str
    memory_enabled: bool
    manual_approval: bool
    emergency_stop: bool

    model_config = {"from_attributes": True}

"""
app/schemas/task.py
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    business_id: UUID
    department_id: Optional[UUID] = None
    agent_id: Optional[UUID] = None
    parent_task_id: Optional[UUID] = None
    title: str = Field(..., min_length=2, max_length=500)
    description: Optional[str] = None
    priority: str = Field("normal", pattern="^(low|normal|high|critical)$")
    input_data: Dict[str, Any] = {}
    estimated_cost: float = 0
    requires_approval: bool = False
    scheduled_at: Optional[datetime] = None
    deadline: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    agent_id: Optional[UUID] = None
    output_data: Optional[Dict[str, Any]] = None
    actual_cost: Optional[float] = None


class TaskResponse(BaseModel):
    id: UUID
    business_id: UUID
    department_id: Optional[UUID]
    agent_id: Optional[UUID]
    parent_task_id: Optional[UUID]
    title: str
    description: Optional[str]
    priority: str
    status: str
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    estimated_cost: float
    actual_cost: float
    requires_approval: bool
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    deadline: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


"""
app/schemas/tool.py
"""
from typing import Any, Dict, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class ToolCreate(BaseModel):
    tool_name: str = Field(..., pattern="^(gmail|stripe|webhook|http)$")
    display_name: Optional[str] = None
    credentials: Dict[str, Any] = {}
    config: Dict[str, Any] = {}


class ToolUpdate(BaseModel):
    display_name: Optional[str] = None
    credentials: Optional[Dict[str, Any]] = None
    config: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class ToolResponse(BaseModel):
    id: UUID
    business_id: UUID
    tool_name: str
    display_name: Optional[str]
    config: Dict[str, Any]
    status: str

    model_config = {"from_attributes": True}


"""
app/schemas/budget.py
"""
from datetime import date
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class BudgetCreate(BaseModel):
    budget_type: str = Field("monthly", pattern="^(monthly|task|agent)$")
    total_cap: float = Field(..., gt=0)
    alert_threshold: float = Field(80.0, ge=0, le=100)
    department_id: Optional[UUID] = None
    agent_id: Optional[UUID] = None
    period_start: Optional[date] = None
    period_end: Optional[date] = None


class BudgetUpdate(BaseModel):
    total_cap: Optional[float] = None
    alert_threshold: Optional[float] = None
    status: Optional[str] = None


class BudgetResponse(BaseModel):
    id: UUID
    business_id: UUID
    department_id: Optional[UUID]
    agent_id: Optional[UUID]
    budget_type: str
    total_cap: float
    amount_spent: float
    alert_threshold: float
    utilization_pct: float
    is_over_threshold: bool
    is_exhausted: bool
    status: str

    model_config = {"from_attributes": True}

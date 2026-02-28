"""
app/api/v1/__init__.py
Aggregate all route modules into one router.
"""
from fastapi import APIRouter

from app.api.v1 import (
    auth,
    business,
    departments,
    agents,
    tasks,
    tools,
    budget,
    logs,
    execution_node,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(business.router)
api_router.include_router(departments.router)
api_router.include_router(agents.router)
api_router.include_router(tasks.router)
api_router.include_router(tools.router)
api_router.include_router(budget.router)
api_router.include_router(logs.router)
api_router.include_router(execution_node.router)

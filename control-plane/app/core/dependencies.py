"""
app/core/dependencies.py
Reusable FastAPI dependency injectors.
"""
from __future__ import annotations

from typing import AsyncGenerator, Optional
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_access_token
from app.db.session import async_session_factory
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


# ── Database session ──────────────────────────────────────────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Current user ──────────────────────────────────────────────────────────────
async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    from sqlalchemy import select

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not credentials:
        raise credentials_exception

    user_id = verify_access_token(credentials.credentials)
    if not user_id:
        raise credentials_exception

    result = await db.execute(
        select(User).where(User.id == UUID(user_id), User.deleted_at.is_(None))
    )
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


# ── Node authentication ───────────────────────────────────────────────────────
async def get_node(
    x_node_token: str = Header(..., alias="X-Node-Token"),
    x_node_id: str = Header(..., alias="X-Node-Id"),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.models.execution_node import ExecutionNode
    from app.core.security import verify_node_token

    result = await db.execute(
        select(ExecutionNode).where(ExecutionNode.id == UUID(x_node_id))
    )
    node = result.scalar_one_or_none()
    if not node or not verify_node_token(x_node_token, node.api_token_hash):
        raise HTTPException(status_code=401, detail="Invalid node credentials")
    return node


# ── Business ownership guard ──────────────────────────────────────────────────
async def get_business_for_user(
    business_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.models.business import Business

    result = await db.execute(
        select(Business).where(
            Business.id == business_id,
            Business.owner_id == current_user.id,
            Business.deleted_at.is_(None),
        )
    )
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    return business


# ── Pagination ────────────────────────────────────────────────────────────────
class PaginationParams:
    def __init__(
        self,
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
    ):
        self.page = page
        self.page_size = page_size
        self.offset = (page - 1) * page_size

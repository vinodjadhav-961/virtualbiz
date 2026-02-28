"""
app/services/tool_service.py
Manages tool integrations; encrypts credentials at rest.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_credentials, encrypt_credentials
from app.models.tool_integration import ToolIntegration
from app.models.user import User


class ToolService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        business_id: UUID,
        tool_name: str,
        display_name: str | None,
        credentials: Dict[str, Any],
        config: Dict[str, Any],
        created_by: User,
    ) -> ToolIntegration:
        encrypted = encrypt_credentials(credentials)
        tool = ToolIntegration(
            business_id=business_id,
            tool_name=tool_name,
            display_name=display_name or tool_name,
            credentials={"_enc": encrypted},
            config=config,
            created_by=created_by.id,
        )
        self.db.add(tool)
        await self.db.flush()
        return tool

    async def list_for_business(self, business_id: UUID) -> List[ToolIntegration]:
        result = await self.db.execute(
            select(ToolIntegration).where(
                ToolIntegration.business_id == business_id,
                ToolIntegration.deleted_at.is_(None),
            )
        )
        return list(result.scalars().all())

    async def get(self, tool_id: UUID, business_id: UUID) -> ToolIntegration:
        result = await self.db.execute(
            select(ToolIntegration).where(
                ToolIntegration.id == tool_id,
                ToolIntegration.business_id == business_id,
                ToolIntegration.deleted_at.is_(None),
            )
        )
        tool = result.scalar_one_or_none()
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")
        return tool

    def get_decrypted_credentials(self, tool: ToolIntegration) -> Dict[str, Any]:
        enc_value = tool.credentials.get("_enc")
        if not enc_value:
            return tool.credentials
        return decrypt_credentials(enc_value)

    async def update_credentials(
        self, tool: ToolIntegration, credentials: Dict[str, Any]
    ) -> ToolIntegration:
        encrypted = encrypt_credentials(credentials)
        tool.credentials = {"_enc": encrypted}
        return tool

    async def delete(self, tool: ToolIntegration) -> None:
        tool.deleted_at = datetime.now(timezone.utc)

    async def mark_used(self, tool: ToolIntegration) -> None:
        tool.last_used_at = datetime.now(timezone.utc)

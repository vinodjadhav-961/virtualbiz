"""
node/core/handshake.py
Handles secure communication with the control plane.
Injects the node token into every outbound request.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

import httpx
import structlog

from node.core.config import settings

logger = structlog.get_logger()


def _auth_headers() -> Dict[str, str]:
    """Return authentication headers required by every control plane request."""
    return {
        "X-Node-Token": settings.NODE_TOKEN,
        "X-Node-Id": settings.NODE_ID,
        "Content-Type": "application/json",
    }


def get_client() -> httpx.AsyncClient:
    """Return a pre-configured async HTTP client for the control plane."""
    return httpx.AsyncClient(
        base_url=settings.CONTROL_PLANE_URL,
        headers=_auth_headers(),
        timeout=30.0,
    )


async def poll_tasks() -> list[dict]:
    """Fetch queued tasks assigned to this node's business."""
    async with get_client() as client:
        try:
            resp = await client.get("/execution-node/tasks")
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            logger.error("task_poll_failed", status=e.response.status_code)
            return []
        except Exception as e:
            logger.error("task_poll_error", error=str(e))
            return []


async def post_result(payload: Dict[str, Any]) -> bool:
    """Send a step result back to the control plane."""
    async with get_client() as client:
        try:
            resp = await client.post("/execution-node/result", json=payload)
            resp.raise_for_status()
            return True
        except httpx.HTTPStatusError as e:
            logger.error("result_post_failed", status=e.response.status_code, body=e.response.text)
            return False
        except Exception as e:
            logger.error("result_post_error", error=str(e))
            return False


async def fetch_agent_config(agent_id: str) -> Optional[Dict[str, Any]]:
    """Fetch the full agent configuration from control plane."""
    async with get_client() as client:
        try:
            resp = await client.get(f"/agents/{agent_id}", params={"business_id": "self"})
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error("agent_fetch_failed", agent_id=agent_id, error=str(e))
            return None


async def fetch_tool_credentials(tool_id: str) -> Optional[Dict[str, Any]]:
    """Fetch decrypted tool credentials for execution (node-to-plane secure call)."""
    async with get_client() as client:
        try:
            resp = await client.get(f"/tools/{tool_id}/credentials")
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error("tool_creds_fetch_failed", tool_id=tool_id, error=str(e))
            return None

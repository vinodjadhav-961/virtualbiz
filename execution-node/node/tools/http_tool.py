"""
node/tools/http_tool.py
Generic HTTP tool — makes arbitrary authenticated HTTP requests.
Useful for any REST API that doesn't have a dedicated adapter.

Supported auth types (set credentials["auth_type"]):
    bearer     — Authorization: Bearer <token>
    api_key    — X-Api-Key: <key>  (or custom header via credentials["header_name"])
    basic      — HTTP Basic Auth
    none       — no authentication
"""
from __future__ import annotations

from typing import Any, Dict

import httpx
import structlog

from node.tools.base_tool import BaseTool, ToolResult

logger = structlog.get_logger()


class HttpTool(BaseTool):
    tool_name = "http"
    tool_version = "1.0.0"

    async def authenticate(self) -> bool:
        return True

    def validate_input(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        if not input_data.get("url"):
            raise ValueError("url is required")
        method = input_data.get("method", "GET").upper()
        if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            raise ValueError(f"Unsupported HTTP method: {method}")
        return {
            "url": input_data["url"],
            "method": method,
            "headers": input_data.get("headers", {}),
            "params": input_data.get("params", {}),
            "body": input_data.get("body"),
            "timeout": input_data.get("timeout", 20),
        }

    def _build_auth_headers(self) -> Dict[str, str]:
        auth_type = self.credentials.get("auth_type", "none")
        if auth_type == "bearer":
            return {"Authorization": f"Bearer {self.credentials.get('token', '')}"}
        if auth_type == "api_key":
            header = self.credentials.get("header_name", "X-Api-Key")
            return {header: self.credentials.get("api_key", "")}
        return {}

    def _build_auth_tuple(self):
        auth_type = self.credentials.get("auth_type", "none")
        if auth_type == "basic":
            return (self.credentials.get("username", ""), self.credentials.get("password", ""))
        return None

    async def _run(self, input_data: Dict[str, Any]) -> ToolResult:
        headers = {**self._build_auth_headers(), **input_data["headers"]}
        auth = self._build_auth_tuple()

        async with httpx.AsyncClient(timeout=input_data["timeout"]) as client:
            resp = await client.request(
                method=input_data["method"],
                url=input_data["url"],
                headers=headers,
                params=input_data["params"],
                json=input_data["body"] if input_data["body"] else None,
                auth=auth,
            )

        try:
            output = resp.json()
        except Exception:
            output = resp.text[:5000]

        success = resp.status_code < 400
        return ToolResult(
            success=success,
            output={"status_code": resp.status_code, "data": output},
            error=None if success else f"HTTP {resp.status_code}",
            cost=0.0,
        )

"""
node/tools/webhook_tool.py
Sends an HTTP POST to a configured webhook URL with a JSON payload.

Required config:
    url             — the webhook endpoint
    secret_header   — optional HMAC header name (e.g. "X-Hub-Signature-256")
    secret_value    — optional secret for signing

Optional credentials:
    bearer_token    — added as Authorization: Bearer <token>
"""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict

import httpx
import structlog

from node.tools.base_tool import BaseTool, ToolResult

logger = structlog.get_logger()


class WebhookTool(BaseTool):
    tool_name = "webhook"
    tool_version = "1.0.0"

    async def authenticate(self) -> bool:
        # Webhooks don't require pre-auth — validate at execute time
        if not self.config.get("url"):
            logger.error("webhook_missing_url")
            return False
        return True

    def validate_input(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        url = input_data.get("url") or self.config.get("url")
        if not url:
            raise ValueError("Webhook URL is required (in config or input_data)")
        return {
            "url": url,
            "payload": input_data.get("payload", {}),
            "method": input_data.get("method", "POST").upper(),
            "headers": input_data.get("extra_headers", {}),
        }

    def _sign_payload(self, body: bytes) -> Dict[str, str]:
        """Return HMAC signature headers if secret is configured."""
        secret = self.config.get("secret_value", "")
        header_name = self.config.get("secret_header", "")
        if not secret or not header_name:
            return {}
        sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return {header_name: f"sha256={sig}"}

    async def _run(self, input_data: Dict[str, Any]) -> ToolResult:
        url = input_data["url"]
        body = json.dumps(input_data["payload"]).encode()

        headers = {"Content-Type": "application/json"}
        if self.credentials.get("bearer_token"):
            headers["Authorization"] = f"Bearer {self.credentials['bearer_token']}"
        headers.update(self._sign_payload(body))
        headers.update(input_data.get("headers", {}))

        async with httpx.AsyncClient(timeout=20) as client:
            if input_data["method"] == "POST":
                resp = await client.post(url, content=body, headers=headers)
            elif input_data["method"] == "PUT":
                resp = await client.put(url, content=body, headers=headers)
            else:
                resp = await client.get(url, headers=headers)

            success = resp.status_code < 400
            return ToolResult(
                success=success,
                output={"status_code": resp.status_code, "response": resp.text[:2000]},
                error=None if success else f"HTTP {resp.status_code}",
                cost=0.0,
                metadata={"url": url, "method": input_data["method"]},
            )

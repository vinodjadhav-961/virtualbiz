"""
node/tools/gmail_tool.py
Gmail tool adapter — sends email via Gmail REST API using OAuth2 access token.

Required credentials:
    access_token  — OAuth2 access token
    sender_email  — authenticated sender address

Optional config:
    default_signature — appended to every email body
"""
from __future__ import annotations

import base64
import email as email_lib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict

import httpx
import structlog

from node.tools.base_tool import BaseTool, ToolResult

logger = structlog.get_logger()

GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1"


class GmailTool(BaseTool):
    tool_name = "gmail"
    tool_version = "1.0.0"

    # Estimated cost per email send (API call overhead)
    COST_PER_EMAIL = 0.0001

    async def authenticate(self) -> bool:
        token = self.credentials.get("access_token")
        if not token:
            logger.error("gmail_auth_missing_token")
            return False

        # Light validation: fetch profile to confirm token works
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                f"{GMAIL_API_BASE}/users/me/profile",
                headers={"Authorization": f"Bearer {token}"},
            )
            if resp.status_code == 200:
                profile = resp.json()
                logger.info("gmail_authenticated", email=profile.get("emailAddress"))
                return True
            logger.error("gmail_auth_failed", status=resp.status_code)
            return False

    def validate_input(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        required = ["to", "subject", "body"]
        for field in required:
            if not input_data.get(field):
                raise ValueError(f"Missing required field: {field}")

        to = input_data["to"]
        if isinstance(to, str):
            to = [to]

        return {
            "to": to,
            "subject": str(input_data["subject"]),
            "body": str(input_data["body"]),
            "cc": input_data.get("cc", []),
            "html": input_data.get("html", False),
        }

    async def _run(self, input_data: Dict[str, Any]) -> ToolResult:
        token = self.credentials["access_token"]
        sender = self.credentials.get("sender_email", "me")
        signature = self.config.get("default_signature", "")

        body = input_data["body"]
        if signature:
            body = f"{body}\n\n{signature}"

        # Build MIME message
        msg = MIMEMultipart("alternative")
        msg["To"] = ", ".join(input_data["to"])
        msg["From"] = sender
        msg["Subject"] = input_data["subject"]
        if input_data["cc"]:
            msg["Cc"] = ", ".join(input_data["cc"])

        if input_data["html"]:
            msg.attach(MIMEText(body, "html"))
        else:
            msg.attach(MIMEText(body, "plain"))

        raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{GMAIL_API_BASE}/users/me/messages/send",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                json={"raw": raw_message},
            )
            resp.raise_for_status()
            data = resp.json()

        logger.info("gmail_email_sent", message_id=data.get("id"), to=input_data["to"])
        return ToolResult(
            success=True,
            output={"message_id": data.get("id"), "thread_id": data.get("threadId")},
            cost=self.COST_PER_EMAIL * len(input_data["to"]),
            metadata={"recipients": input_data["to"]},
        )

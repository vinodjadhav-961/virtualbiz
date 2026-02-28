"""
node/tools/stripe_tool.py
Stripe tool adapter — create invoices, customers, and payment links.

Required credentials:
    secret_key  — Stripe secret key (sk_live_... or sk_test_...)

Supported actions (set input_data["action"]):
    create_invoice        — create a draft invoice
    create_customer       — create a Stripe customer
    create_payment_link   — create a one-time payment link
    list_invoices         — list recent invoices
"""
from __future__ import annotations

from typing import Any, Dict

import httpx
import structlog

from node.tools.base_tool import BaseTool, ToolResult

logger = structlog.get_logger()

STRIPE_API_BASE = "https://api.stripe.com/v1"

# Cost estimation (Stripe processing fee approximation — informational only)
COST_PER_API_CALL = 0.0001


class StripeTool(BaseTool):
    tool_name = "stripe"
    tool_version = "1.0.0"

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self.credentials['secret_key']}"}

    async def authenticate(self) -> bool:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                f"{STRIPE_API_BASE}/balance",
                headers=self._headers(),
            )
            if resp.status_code == 200:
                logger.info("stripe_authenticated")
                return True
            logger.error("stripe_auth_failed", status=resp.status_code)
            return False

    def validate_input(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        action = input_data.get("action")
        if not action:
            raise ValueError("Missing required field: action")
        valid_actions = {"create_invoice", "create_customer", "create_payment_link", "list_invoices"}
        if action not in valid_actions:
            raise ValueError(f"Unknown action '{action}'. Valid: {valid_actions}")
        return input_data

    async def _run(self, input_data: Dict[str, Any]) -> ToolResult:
        action = input_data["action"]
        dispatch = {
            "create_invoice": self._create_invoice,
            "create_customer": self._create_customer,
            "create_payment_link": self._create_payment_link,
            "list_invoices": self._list_invoices,
        }
        return await dispatch[action](input_data)

    async def _create_customer(self, data: Dict[str, Any]) -> ToolResult:
        payload = {
            "email": data.get("email", ""),
            "name": data.get("name", ""),
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{STRIPE_API_BASE}/customers",
                headers=self._headers(),
                data=payload,
            )
            resp.raise_for_status()
            customer = resp.json()

        return ToolResult(
            success=True,
            output={"customer_id": customer["id"], "email": customer.get("email")},
            cost=COST_PER_API_CALL,
        )

    async def _create_invoice(self, data: Dict[str, Any]) -> ToolResult:
        customer_id = data.get("customer_id")
        if not customer_id:
            raise ValueError("create_invoice requires customer_id")

        async with httpx.AsyncClient(timeout=15) as client:
            # Create invoice
            inv_resp = await client.post(
                f"{STRIPE_API_BASE}/invoices",
                headers=self._headers(),
                data={
                    "customer": customer_id,
                    "collection_method": data.get("collection_method", "send_invoice"),
                    "days_until_due": str(data.get("days_until_due", 30)),
                },
            )
            inv_resp.raise_for_status()
            invoice = inv_resp.json()

            # Add line items if provided
            for item in data.get("items", []):
                await client.post(
                    f"{STRIPE_API_BASE}/invoiceitems",
                    headers=self._headers(),
                    data={
                        "customer": customer_id,
                        "invoice": invoice["id"],
                        "description": item.get("description", "Service"),
                        "amount": str(int(float(item.get("amount", 0)) * 100)),  # cents
                        "currency": item.get("currency", "usd"),
                    },
                )

        return ToolResult(
            success=True,
            output={"invoice_id": invoice["id"], "status": invoice["status"]},
            cost=COST_PER_API_CALL,
        )

    async def _create_payment_link(self, data: Dict[str, Any]) -> ToolResult:
        price_id = data.get("price_id")
        if not price_id:
            raise ValueError("create_payment_link requires price_id")

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{STRIPE_API_BASE}/payment_links",
                headers=self._headers(),
                data={"line_items[0][price]": price_id, "line_items[0][quantity]": "1"},
            )
            resp.raise_for_status()
            link = resp.json()

        return ToolResult(
            success=True,
            output={"payment_link_id": link["id"], "url": link["url"]},
            cost=COST_PER_API_CALL,
        )

    async def _list_invoices(self, data: Dict[str, Any]) -> ToolResult:
        params = {"limit": str(data.get("limit", 10))}
        if data.get("customer_id"):
            params["customer"] = data["customer_id"]

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{STRIPE_API_BASE}/invoices",
                headers=self._headers(),
                params=params,
            )
            resp.raise_for_status()
            invoices = resp.json()

        return ToolResult(
            success=True,
            output={"invoices": invoices.get("data", []), "count": len(invoices.get("data", []))},
            cost=COST_PER_API_CALL,
        )

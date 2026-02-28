"""
node/tools/__init__.py
Tool registry: maps tool_name strings to their adapter classes.
Adding a new tool: just import it here and add to TOOL_REGISTRY.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Type

from node.tools.base_tool import BaseTool
from node.tools.gmail_tool import GmailTool
from node.tools.stripe_tool import StripeTool
from node.tools.webhook_tool import WebhookTool
from node.tools.http_tool import HttpTool

TOOL_REGISTRY: Dict[str, Type[BaseTool]] = {
    "gmail": GmailTool,
    "stripe": StripeTool,
    "webhook": WebhookTool,
    "http": HttpTool,
}


def get_tool(
    tool_name: str,
    credentials: Dict[str, Any],
    config: Dict[str, Any],
) -> Optional[BaseTool]:
    """Instantiate and return a tool adapter by name."""
    cls = TOOL_REGISTRY.get(tool_name)
    if not cls:
        return None
    return cls(credentials=credentials, config=config)

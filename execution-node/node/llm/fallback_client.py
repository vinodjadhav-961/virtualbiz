"""
node/llm/fallback_client.py
Cloud LLM fallback (Anthropic-compatible API).
Only used when model_type='cloud' or Ollama is unavailable.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx
import structlog

from node.core.config import settings

logger = structlog.get_logger()

CLOUD_COST_PER_1K_INPUT_TOKENS = 0.00025
CLOUD_COST_PER_1K_OUTPUT_TOKENS = 0.00125


class CloudFallbackClient:
    def __init__(self):
        if not settings.CLOUD_LLM_ENABLED:
            raise RuntimeError("Cloud LLM fallback is disabled. Set CLOUD_LLM_ENABLED=true")
        if not settings.CLOUD_LLM_API_KEY:
            raise RuntimeError("CLOUD_LLM_API_KEY is not set")

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        system_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        target_model = model or settings.CLOUD_LLM_MODEL

        payload = {
            "model": target_model,
            "max_tokens": max_tokens,
            "messages": messages,
        }
        if system_prompt:
            payload["system"] = system_prompt

        headers = {
            "x-api-key": settings.CLOUD_LLM_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

        async with httpx.AsyncClient(
            base_url=settings.CLOUD_LLM_BASE_URL,
            headers=headers,
            timeout=60,
        ) as client:
            try:
                resp = await client.post("/messages", json=payload)
                resp.raise_for_status()
                data = resp.json()

                content = data["content"][0]["text"]
                input_tokens = data["usage"]["input_tokens"]
                output_tokens = data["usage"]["output_tokens"]
                cost = (
                    (input_tokens / 1000) * CLOUD_COST_PER_1K_INPUT_TOKENS
                    + (output_tokens / 1000) * CLOUD_COST_PER_1K_OUTPUT_TOKENS
                )

                logger.info(
                    "cloud_llm_inference_complete",
                    model=target_model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost=cost,
                )

                return {
                    "content": content,
                    "tokens_used": input_tokens + output_tokens,
                    "cost": cost,
                    "model": target_model,
                }

            except httpx.HTTPStatusError as e:
                logger.error("cloud_llm_error", status=e.response.status_code)
                raise


def get_llm_client(model_type: str = "local"):
    """Factory: return the correct LLM client based on model_type."""
    if model_type == "cloud":
        return CloudFallbackClient()
    from node.llm.ollama_client import OllamaClient
    return OllamaClient()

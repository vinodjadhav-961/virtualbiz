"""
node/llm/ollama_client.py
Async wrapper around the Ollama HTTP API for local LLM inference.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx
import structlog

from node.core.config import settings

logger = structlog.get_logger()

# Cost estimate for local models: essentially zero, but we track token count
LOCAL_COST_PER_1K_TOKENS = 0.0001   # nominal cost for budget tracking


class OllamaClient:
    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = base_url or settings.OLLAMA_BASE_URL
        self.default_model = model or settings.OLLAMA_DEFAULT_MODEL

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send a chat completion request to Ollama.
        Returns: { "content": str, "tokens_used": int, "cost": float, "model": str }
        """
        target_model = model or self.default_model

        # Prepend system prompt as a system message if provided
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        payload = {
            "model": target_model,
            "messages": full_messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=settings.OLLAMA_TIMEOUT_SECONDS,
        ) as client:
            try:
                resp = await client.post("/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()

                content = data.get("message", {}).get("content", "")
                prompt_tokens = data.get("prompt_eval_count", 0)
                completion_tokens = data.get("eval_count", 0)
                total_tokens = prompt_tokens + completion_tokens
                cost = (total_tokens / 1000) * LOCAL_COST_PER_1K_TOKENS

                logger.info(
                    "ollama_inference_complete",
                    model=target_model,
                    tokens=total_tokens,
                    cost=cost,
                )
                return {
                    "content": content,
                    "tokens_used": total_tokens,
                    "cost": cost,
                    "model": target_model,
                    "raw": data,
                }

            except httpx.HTTPStatusError as e:
                logger.error("ollama_http_error", status=e.response.status_code, body=e.response.text)
                raise
            except httpx.ConnectError:
                logger.error("ollama_connection_failed", url=self.base_url)
                raise RuntimeError(
                    f"Cannot connect to Ollama at {self.base_url}. "
                    "Ensure Ollama is running: `ollama serve`"
                )

    async def is_healthy(self) -> bool:
        """Check if Ollama is reachable."""
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5) as client:
            try:
                resp = await client.get("/api/tags")
                return resp.status_code == 200
            except Exception:
                return False

    async def list_models(self) -> List[str]:
        """Return available local model names."""
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5) as client:
            try:
                resp = await client.get("/api/tags")
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
            except Exception:
                return []

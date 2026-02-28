"""
node/agent/memory_manager.py
Manages agent working memory within a task session.
Persists episode summaries back to the control plane after task completion.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import structlog

logger = structlog.get_logger()


class MemoryEntry:
    def __init__(
        self,
        content: str,
        memory_type: str = "episodic",
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.content = content
        self.memory_type = memory_type
        self.metadata = metadata or {}
        self.created_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "memory_type": self.memory_type,
            "metadata": self.metadata,
            "created_at": self.created_at,
        }


class MemoryManager:
    """
    In-session memory storage for an agent task run.

    Stores:
        - working memory    : scratchpad for the current task
        - episodic memory   : key observations from this run
        - tool results      : cached outputs to avoid re-running tools

    After task completes, episodic memories are sent to control plane
    to be persisted in the AgentMemory table.
    """

    def __init__(self, agent_id: str, task_id: str, max_working_entries: int = 20):
        self.agent_id = agent_id
        self.task_id = task_id
        self.max_working_entries = max_working_entries

        self._working: List[MemoryEntry] = []
        self._episodic: List[MemoryEntry] = []
        self._tool_cache: Dict[str, Any] = {}

    # ── Working memory (short-term, capped) ──────────────────────────────────
    def add_working(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        entry = MemoryEntry(content, "working", metadata)
        self._working.append(entry)
        # Rolling window — drop oldest if over cap
        if len(self._working) > self.max_working_entries:
            self._working = self._working[-self.max_working_entries:]

    def get_working_context(self) -> str:
        """Return all working memory as a single formatted string for LLM context."""
        if not self._working:
            return ""
        lines = [f"[{e.created_at}] {e.content}" for e in self._working]
        return "\n".join(lines)

    # ── Episodic memory (long-term, persisted) ────────────────────────────────
    def add_episodic(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        entry = MemoryEntry(content, "episodic", metadata)
        self._episodic.append(entry)
        logger.debug("memory_episodic_added", agent_id=self.agent_id, content=content[:80])

    # ── Tool result cache ─────────────────────────────────────────────────────
    def cache_tool_result(self, cache_key: str, result: Any) -> None:
        self._tool_cache[cache_key] = result

    def get_cached_tool_result(self, cache_key: str) -> Optional[Any]:
        return self._tool_cache.get(cache_key)

    # ── Context builder for LLM prompts ──────────────────────────────────────
    def build_context_block(self) -> str:
        """Build a formatted memory context block to inject into LLM prompts."""
        parts = []
        if self._working:
            parts.append("## Working Memory (recent observations)\n" + self.get_working_context())
        if self._episodic:
            ep_text = "\n".join(f"- {e.content}" for e in self._episodic[-5:])
            parts.append(f"## Key Memories\n{ep_text}")
        return "\n\n".join(parts)

    # ── Persistence payload ───────────────────────────────────────────────────
    def get_persist_payload(self) -> List[Dict[str, Any]]:
        """Return episodic memories formatted for the control plane AgentMemory API."""
        return [e.to_dict() for e in self._episodic]

    async def flush_to_control_plane(self) -> None:
        """Send episodic memories to the control plane for long-term storage."""
        from node.core.handshake import get_client
        payload = self.get_persist_payload()
        if not payload:
            return
        async with get_client() as client:
            try:
                await client.post(
                    f"/agents/{self.agent_id}/memories",
                    json={"task_id": self.task_id, "memories": payload},
                )
                logger.info("memory_flushed", count=len(payload), agent_id=self.agent_id)
            except Exception as e:
                logger.warning("memory_flush_failed", error=str(e))

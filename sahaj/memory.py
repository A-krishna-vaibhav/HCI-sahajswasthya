"""STEP 6 - Add memory and long-term context.

Two kinds of memory:
  * Short-term (conversational): the LangGraph checkpointer keeps every message
    of a conversation thread, so "yes" or "tomorrow" is understood in context.
    SQLite keeps it across restarts; a summary middleware shortens long chats.
  * Long-term (profile): a small JSON store per user - preferred language,
    name, saved appointments and reminders - that survives new conversations.
    Swap this for Zep, Chroma or FAISS when you need semantic recall.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import DATA_DIR


@dataclass
class Context:
    """Per-request context passed to the agent and visible to tools (not to the LLM)."""

    user_id: str = "demo-user"
    language: str = "en"


class ProfileStore:
    """Long-term memory: one JSON document per user."""

    def __init__(self, path: Path | None = None):
        self.path = path or DATA_DIR / "profiles.json"
        self._lock = threading.Lock()
        if not self.path.exists():
            self.path.write_text("{}", encoding="utf-8")

    def _load(self) -> dict[str, Any]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            return {}

    def get(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            return self._load().get(user_id, {"appointments": [], "reminders": [], "facts": {}})

    def update(self, user_id: str, fn) -> dict[str, Any]:
        with self._lock:
            data = self._load()
            profile = data.get(user_id, {"appointments": [], "reminders": [], "facts": {}})
            fn(profile)
            profile["updated"] = datetime.now().isoformat(timespec="seconds")
            data[user_id] = profile
            self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            return profile

    def remember(self, user_id: str, key: str, value: str) -> None:
        self.update(user_id, lambda p: p.setdefault("facts", {}).__setitem__(key, value))

    def summary(self, user_id: str) -> str:
        """A short text the agent sees at the start of each turn."""
        p = self.get(user_id)
        parts = []
        if p.get("facts"):
            parts.append("Known facts: " + ", ".join(f"{k}={v}" for k, v in p["facts"].items()))
        if p.get("appointments"):
            a = p["appointments"][-1]
            parts.append(f"Latest appointment: {a['doctor']} {a['day']} {a['slot']} token {a['token']}")
        if p.get("reminders"):
            parts.append("Reminders: " + "; ".join(f"{r['medicine']} ({', '.join(r['times'])})" for r in p["reminders"]))
        return " | ".join(parts) or "New user, nothing saved yet."


PROFILES = ProfileStore()


def _serde():
    from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

    # Allow our own Pydantic output type to be stored in checkpoints.
    return JsonPlusSerializer(allowed_msgpack_modules=[("sahaj.schemas", "AgentReply"), ("sahaj.schemas", "Choice")])


def make_checkpointer(persistent: bool = True):
    """Short-term memory. SQLite file if available, else in-memory."""
    if persistent:
        try:
            from langgraph.checkpoint.sqlite import SqliteSaver

            conn = sqlite3.connect(DATA_DIR / "conversations.sqlite", check_same_thread=False)
            return SqliteSaver(conn, serde=_serde())
        except ImportError:
            pass
    from langgraph.checkpoint.memory import InMemorySaver

    return InMemorySaver(serde=_serde())

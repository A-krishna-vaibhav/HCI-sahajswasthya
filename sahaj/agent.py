"""STEP 3 + 4 - Put the prompt, the tools and the model together as a ReAct agent.

`create_agent` runs the loop: model reasons -> calls a tool -> reads the result
-> calls another tool or answers. `response_format=ToolStrategy(AgentReply)`
forces the final answer into the step-2 schema. Memory (step 6) plugs in as
a checkpointer (this conversation) plus a middleware that injects the user's
long-term profile into the system prompt on every turn.
"""
from __future__ import annotations

import time
import uuid
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain.agents.structured_output import ToolStrategy
from langchain_core.messages import AIMessage, ToolMessage

from .config import SETTINGS, Settings, get_chat_model
from .memory import PROFILES, Context, make_checkpointer
from .prompts import SYSTEM_PROMPT
from .schemas import AgentReply
from .tools import ALL_TOOLS


@dynamic_prompt
def prompt_with_profile(request: ModelRequest) -> str:
    """Step 6: long-term memory goes into the prompt every turn."""
    ctx = getattr(request.runtime, "context", None) or Context()
    return (SYSTEM_PROMPT
            + f"\n\nUSER PROFILE (long-term memory): {PROFILES.summary(ctx.user_id)}"
            + f"\nApp language setting: {ctx.language}")


def _middleware(model, offline: bool):
    mw = [prompt_with_profile]
    if not offline:
        # Step 6: keep long chats short by summarising old turns.
        from langchain.agents.middleware import SummarizationMiddleware

        mw.append(SummarizationMiddleware(model=model, trigger=("messages", 40), keep=("messages", 12)))
    return mw


def build_agent(settings: Settings | None = None, checkpointer=None, model=None):
    s = settings or SETTINGS
    if s.multi_agent:
        from .multi_agent import build_supervisor

        return build_supervisor(s, checkpointer=checkpointer, model=model)
    model = model or get_chat_model(s)
    offline = s.resolved_provider() == "offline" and model.__class__.__name__ == "OfflineToolModel"
    return create_agent(
        model=model,
        tools=ALL_TOOLS,
        response_format=ToolStrategy(AgentReply),
        middleware=_middleware(model, offline),
        context_schema=Context,
        checkpointer=checkpointer if checkpointer is not None else make_checkpointer(),
        name="sahajswasthya",
    )


def trace_of(messages, start_index: int = 0) -> list[dict[str, Any]]:
    """Readable list of tool calls and results for this turn (for the UI / logs)."""
    steps = []
    for m in messages[start_index:]:
        if isinstance(m, AIMessage):
            for tc in m.tool_calls or []:
                if tc["name"] != "AgentReply":
                    steps.append({"type": "tool_call", "tool": tc["name"], "args": tc["args"]})
        elif isinstance(m, ToolMessage) and m.name != "AgentReply":
            steps.append({"type": "tool_result", "tool": m.name, "result": str(m.content)[:400]})
    return steps


class SahajAgent:
    """Small wrapper used by the CLI, Gradio UI and FastAPI."""

    def __init__(self, settings: Settings | None = None, checkpointer=None, model=None):
        self.settings = settings or SETTINGS
        self.graph = build_agent(self.settings, checkpointer=checkpointer, model=model)

    def ask(self, text: str, user_id: str = "demo-user", thread_id: str | None = None,
            language: str = "en") -> dict[str, Any]:
        thread_id = thread_id or f"{user_id}-{uuid.uuid4().hex[:6]}"
        config = {"configurable": {"thread_id": thread_id}}
        before = len(self.graph.get_state(config).values.get("messages", []))
        t0 = time.perf_counter()
        out = self.graph.invoke({"messages": [{"role": "user", "content": text}]}, config=config,
                                context=Context(user_id=user_id, language=language))
        ms = round((time.perf_counter() - t0) * 1000)
        reply = out.get("structured_response")
        if reply is None:  # model answered in plain text
            last = out["messages"][-1]
            reply = AgentReply(say=str(last.content), language=language, intent="other", status="info")
        if isinstance(reply, dict):
            reply = AgentReply(**reply)
        return {"reply": reply, "trace": trace_of(out["messages"], before), "thread_id": thread_id,
                "latency_ms": ms, "provider": self.settings.resolved_provider()}

"""STEP 5 (if needed) - Structure multi-agent logic.

Pattern: supervisor + specialists ("agents as tools").
  * Care agent      - symptoms, doctors, appointments, emergencies
  * Benefits agent  - medicine reminders, schemes, health-service questions
  * Supervisor      - talks to the user, sends each request to the right
                      specialist, and writes the final AgentReply.

Each specialist has its own prompt and its own small tool set, so each one
is easier to test and harder to confuse. Turn it on with MULTI_AGENT=1.
For one small service the single agent is enough; this shows how to grow.
"""
from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain.agents.structured_output import ToolStrategy
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from .config import Settings, get_chat_model
from .memory import PROFILES, Context, make_checkpointer
from .prompts import BENEFITS_AGENT_PROMPT, CARE_AGENT_PROMPT, SUPERVISOR_PROMPT
from .schemas import AgentReply
from .tools import BENEFIT_TOOLS, CARE_TOOLS


class SpecialistRequest(BaseModel):
    request: str = Field(description="The user's full request in English, with every detail they gave "
                                     "(who, symptoms, day, time, whether they said yes)")


def _text(result) -> str:
    msgs = result.get("messages", [])
    return str(msgs[-1].content) if msgs else ""


def build_supervisor(settings: Settings, checkpointer=None, model=None):
    model = model or get_chat_model(settings)

    care_agent = create_agent(model=model, tools=CARE_TOOLS, system_prompt=CARE_AGENT_PROMPT,
                              context_schema=Context, name="care_agent")
    benefits_agent = create_agent(model=model, tools=BENEFIT_TOOLS, system_prompt=BENEFITS_AGENT_PROMPT,
                                  context_schema=Context, name="benefits_agent")

    @tool(args_schema=SpecialistRequest)
    def ask_care_agent(request: str, runtime: ToolRuntime[Context] = None) -> str:
        """Send symptoms, doctor-appointment and emergency requests to the Care specialist."""
        ctx = getattr(runtime, "context", None) or Context()
        return _text(care_agent.invoke({"messages": [{"role": "user", "content": request}]}, context=ctx))

    @tool(args_schema=SpecialistRequest)
    def ask_benefits_agent(request: str, runtime: ToolRuntime[Context] = None) -> str:
        """Send medicine-reminder, scheme-eligibility and health-information requests to the Benefits specialist."""
        ctx = getattr(runtime, "context", None) or Context()
        return _text(benefits_agent.invoke({"messages": [{"role": "user", "content": request}]}, context=ctx))

    @dynamic_prompt
    def supervisor_prompt(request: ModelRequest) -> str:
        ctx = getattr(request.runtime, "context", None) or Context()
        return SUPERVISOR_PROMPT + f"\n\nUSER PROFILE (long-term memory): {PROFILES.summary(ctx.user_id)}"

    return create_agent(
        model=model,
        tools=[ask_care_agent, ask_benefits_agent],
        response_format=ToolStrategy(AgentReply),
        middleware=[supervisor_prompt],
        context_schema=Context,
        checkpointer=checkpointer if checkpointer is not None else make_checkpointer(),
        name="supervisor",
    )

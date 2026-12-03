"""STEP 2 - Design structured input and output.

"Think like an API": every tool takes a Pydantic model as input, and the
agent's final answer is an AgentReply object, not loose text. The app reads
the JSON; the user hears `say`.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Department = Literal["general", "children", "women", "eye", "dental"]
Day = Literal["today", "tomorrow", "dayafter"]
TimeOfDay = Literal["morning", "afternoon", "night"]
Language = Literal["te", "hi", "en"]


# ---------- Tool inputs (what goes IN) ----------
class TriageInput(BaseModel):
    symptoms: str = Field(description="The user's symptoms in short English, e.g. 'cough and cold for 2 days'")
    patient: Literal["self", "child", "elderly", "pregnant"] = Field(
        default="self", description="Who is unwell. Grandchild/baby -> child; pregnancy -> pregnant."
    )


class SlotQuery(BaseModel):
    department: Department = Field(description="PHC department")
    day: Day = Field(description="Which day the user wants")


class BookingInput(BaseModel):
    department: Department
    day: Day
    slot: str = Field(description="Exact slot text returned by find_slots, e.g. '09:30'")
    patient_name: Optional[str] = Field(default=None, description="Only if the user said a name")
    confirmed: bool = Field(
        default=False,
        description="True ONLY after the booking was read back and the user clearly said yes",
    )


class ReminderInput(BaseModel):
    medicine: str = Field(description="Medicine name as the user said it, e.g. 'BP tablet'")
    times: list[TimeOfDay] = Field(description="When to remind")
    food: Literal["before", "after", "any"] = Field(default="any", description="Before or after food")
    confirmed: bool = Field(default=False, description="True ONLY after read-back and a clear yes")


class SchemeInput(BaseModel):
    age: Optional[int] = Field(default=None, description="Age in years if the user said it")
    has_ration_card: Optional[bool] = Field(default=None, description="Food-security / ration card")


class HelpInput(BaseModel):
    who: Literal["ambulance", "asha", "phc"] = Field(description="Who to contact")


class ItemsInput(BaseModel):
    kind: Literal["appointments", "reminders"]


class InfoQuery(BaseModel):
    query: str = Field(description="What the user wants to know, in short English")


# ---------- Agent output (what comes OUT) ----------
class Choice(BaseModel):
    label: str = Field(description="Short button text in the user's language")
    value: str = Field(description="What the app sends back if the user taps it")


class AgentReply(BaseModel):
    """The agent's final answer. Readable for people, parsable for machines."""

    say: str = Field(description="1-3 short sentences to speak to the user, in their language")
    language: Language = Field(description="Language of `say`")
    intent: Literal[
        "triage", "book_appointment", "set_reminder", "check_scheme",
        "call_help", "show_items", "health_info", "clarify", "other",
    ]
    status: Literal["done", "needs_input", "needs_confirmation", "emergency", "info"]
    question: Optional[str] = Field(default=None, description="The ONE question to ask next, if any")
    choices: list[Choice] = Field(default_factory=list, description="At most 4 tap-able choices")
    details: dict[str, str] = Field(default_factory=dict, description="Key facts, e.g. token, slot, doctor")

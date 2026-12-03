"""STEP 4 - Add reasoning and tool use.

Each tool is a plain, deterministic Python function with a Pydantic input
schema (step 2). The LLM decides WHICH tool to call and WITH WHAT arguments
(ReAct: reason -> act -> observe -> repeat); the tool does the real work.
Safety rules (red flags, confirmation before saving) live in code, not only
in the prompt, so a wrong LLM guess cannot book anything by itself.
"""
from __future__ import annotations

import re
from typing import Any

from langchain.tools import ToolRuntime, tool
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from . import data
from .memory import PROFILES, Context
from .schemas import (BookingInput, HelpInput, InfoQuery, ItemsInput, ReminderInput,
                      SchemeInput, SlotQuery, TriageInput)

DAY_WORDS = {"today": "today", "tomorrow": "tomorrow", "dayafter": "day after tomorrow"}


def _uid(runtime: ToolRuntime | None) -> str:
    try:
        return runtime.context.user_id  # type: ignore[union-attr]
    except AttributeError:
        return "demo-user"


# ---------------- Service tools ----------------
@tool(args_schema=TriageInput)
def triage_symptoms(symptoms: str, patient: str = "self") -> dict[str, Any]:
    """Suggest which PHC department to visit for the symptoms and flag emergencies.
    Use whenever the user describes feeling unwell. Never a diagnosis."""
    s = symptoms.lower()
    red = [f for f in data.RED_FLAGS if f in s]
    if red:
        return {"red_flag": True, "matched": red, "action": "Call 108 ambulance now",
                "note": "Emergency signs found. Do not wait for an appointment."}
    if patient == "child" or re.search(r"\b(child|baby|son|daughter|grandson|granddaughter|kid)\b", s):
        dept = "children"
    elif patient == "pregnant" or "pregnan" in s or "period" in s:
        dept = "women"
    elif re.search(r"\b(eye|vision|see|sight)\b", s):
        dept = "eye"
    elif re.search(r"\b(tooth|teeth|gum)\b", s):
        dept = "dental"
    else:
        dept = "general"
    return {"red_flag": False, "department": dept, "doctor": data.DOCTORS[dept],
            "note": "This is guidance, not a diagnosis."}


@tool(args_schema=SlotQuery)
def find_slots(department: str, day: str) -> dict[str, Any]:
    """List free appointment slots at the PHC for a department and day."""
    return {"department": department, "doctor": data.DOCTORS[department],
            "day": day, "slots": data.SLOTS.get(day, [])}


@tool(args_schema=BookingInput)
def book_appointment(department: str, day: str, slot: str, patient_name: str | None = None,
                     confirmed: bool = False, runtime: ToolRuntime[Context] = None) -> dict[str, Any]:
    """Book a PHC appointment. First call with confirmed=false to get the read-back
    text; call again with confirmed=true only after the user clearly says yes."""
    if slot not in data.SLOTS.get(day, []):
        return {"status": "error", "message": f"Slot {slot} is not free {DAY_WORDS[day]}.",
                "free_slots": data.SLOTS.get(day, [])}
    readback = f"{data.DOCTORS[department]}, {DAY_WORDS[day]} at {slot}, PHC Shankarpally (demo)."
    if not confirmed:
        return {"status": "needs_confirmation", "read_back": readback}
    profile = PROFILES.get(_uid(runtime))
    token = f"A-{14 + len(profile['appointments'])}"
    appt = {"token": token, "doctor": data.DOCTORS[department], "department": department,
            "day": DAY_WORDS[day], "slot": slot, "patient": patient_name or "self",
            "bring": "Aadhaar card, old prescriptions"}
    PROFILES.update(_uid(runtime), lambda p: p["appointments"].append(appt))
    return {"status": "booked", **appt}


@tool(args_schema=ReminderInput)
def set_medicine_reminder(medicine: str, times: list[str], food: str = "any",
                          confirmed: bool = False, runtime: ToolRuntime[Context] = None) -> dict[str, Any]:
    """Save a spoken medicine reminder. Read back first (confirmed=false), then
    save with confirmed=true after the user says yes."""
    if not times:
        return {"status": "error", "message": "Need at least one time: morning, afternoon or night."}
    readback = f"{medicine}: {', '.join(times)}" + ("" if food == "any" else f", {food} food")
    if not confirmed:
        return {"status": "needs_confirmation", "read_back": readback}
    rem = {"medicine": medicine, "times": times, "food": food}
    PROFILES.update(_uid(runtime), lambda p: p["reminders"].append(rem))
    return {"status": "saved", **rem}


@tool(args_schema=SchemeInput)
def check_scheme_eligibility(age: int | None = None, has_ration_card: bool | None = None) -> dict[str, Any]:
    """Check likely Ayushman Bharat (PM-JAY / Vay Vandana) eligibility with simple demo rules.
    Ask for missing facts one at a time if the result says needs."""
    if age is None:
        return {"status": "needs", "missing": "age"}
    if age >= 70:
        return {"status": "likely_eligible", "scheme": "Ayushman Vay Vandana card (PM-JAY, age 70+)",
                "cover": "up to Rs 5 lakh per year", "next": "Enrol with Aadhaar via ASHA worker or CSC"}
    if has_ration_card is None:
        return {"status": "needs", "missing": "has_ration_card"}
    if has_ration_card:
        return {"status": "possibly_eligible", "scheme": "Ayushman Bharat PM-JAY",
                "next": "ASHA worker or PHC checks the family in the beneficiary list"}
    return {"status": "unlikely", "next": "Ask the ASHA worker about state schemes"}


@tool(args_schema=HelpInput)
def get_help_contact(who: str) -> dict[str, Any]:
    """Get the phone number for the ambulance (108), the ASHA worker or the PHC."""
    return data.CONTACTS[who]


@tool(args_schema=ItemsInput)
def list_my_items(kind: str, runtime: ToolRuntime[Context] = None) -> dict[str, Any]:
    """List the user's saved appointments or medicine reminders (long-term memory)."""
    return {kind: PROFILES.get(_uid(runtime)).get(kind, [])}


# ---------------- Retriever tool ----------------
class KeywordRetriever(BaseRetriever):
    """A tiny retriever over data.HEALTH_DOCS (no API key needed).
    Swap for Chroma/FAISS + embeddings when the knowledge base grows."""

    docs: list[Document]
    k: int = 2

    def _get_relevant_documents(self, query: str, *, run_manager=None) -> list[Document]:
        stop = {"the", "what", "which", "when", "where", "how", "can", "should", "does", "for", "and",
                "are", "you", "your", "with", "from", "this", "that", "have", "has", "will", "about", "tell"}
        words = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2 and w not in stop}
        scored = []
        for d in self.docs:
            text = (d.page_content + " " + d.metadata["id"]).lower()
            score = sum(1 for w in words if w in text)
            if score:
                scored.append((score, d))
        scored.sort(key=lambda x: -x[0])
        return [d for _, d in scored[: self.k]]


RETRIEVER = KeywordRetriever(docs=[Document(page_content=t, metadata={"id": i}) for i, t in data.HEALTH_DOCS])


@tool(args_schema=InfoQuery)
def search_health_info(query: str) -> list[dict[str, str]]:
    """Look up facts about PHC timings, documents to bring, Ayushman Bharat, vaccination,
    free medicines and teleconsultation. Use for questions, not for actions."""
    docs = RETRIEVER.invoke(query)
    return [{"id": d.metadata["id"], "text": d.page_content} for d in docs] or [
        {"id": "none", "text": "No matching information. Suggest asking the ASHA worker."}]


CARE_TOOLS = [triage_symptoms, find_slots, book_appointment, get_help_contact, list_my_items]
BENEFIT_TOOLS = [set_medicine_reminder, check_scheme_eligibility, search_health_info, list_my_items]
ALL_TOOLS = [triage_symptoms, find_slots, book_appointment, set_medicine_reminder,
             check_scheme_eligibility, get_help_contact, list_my_items, search_health_info]

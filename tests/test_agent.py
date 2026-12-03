"""Run:  python -m pytest -q      (no API key or internet needed)"""
from __future__ import annotations

import os
import uuid

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

os.environ.setdefault("LLM_PROVIDER", "offline")

from sahaj.agent import SahajAgent  # noqa: E402
from sahaj.config import Settings  # noqa: E402
from sahaj.memory import PROFILES  # noqa: E402
from sahaj.memory import make_checkpointer  # noqa: E402
from sahaj.output import make_slip_pdf  # noqa: E402
from sahaj.schemas import AgentReply, BookingInput  # noqa: E402
from sahaj.tools import (book_appointment, check_scheme_eligibility, search_health_info,  # noqa: E402
                         triage_symptoms)


def uid():
    return "test-" + uuid.uuid4().hex[:6]


@pytest.fixture(scope="module")
def agent():
    return SahajAgent(Settings(provider="offline"), checkpointer=make_checkpointer(persistent=False))


# ---------- Step 2/4: tools and schemas ----------
def test_red_flag_is_decided_in_code():
    assert triage_symptoms.invoke({"symptoms": "chest pain, cannot breathe"})["red_flag"] is True


def test_child_goes_to_children_doctor():
    assert triage_symptoms.invoke({"symptoms": "cough", "patient": "child"})["department"] == "children"


def test_booking_needs_confirmation():
    r = book_appointment.invoke({"department": "general", "day": "tomorrow", "slot": "09:30"})
    assert r["status"] == "needs_confirmation"


def test_booking_rejects_unknown_slot():
    assert book_appointment.invoke({"department": "general", "day": "today", "slot": "09:30"})["status"] == "error"


def test_schema_rejects_bad_day():
    with pytest.raises(Exception):
        BookingInput(department="general", day="next week", slot="09:30")


def test_scheme_70_plus():
    assert check_scheme_eligibility.invoke({"age": 75})["status"] == "likely_eligible"


def test_retriever_finds_documents():
    assert search_health_info.invoke({"query": "documents to bring to the PHC"})[0]["id"] == "phc_documents"


# ---------- Step 4 + 6: ReAct loop with short-term and long-term memory ----------
def test_full_booking_flow_and_long_term_memory(agent):
    u = uid()
    steps = ["My grandson has cough and cold", "tomorrow", "10:15", "yes"]
    replies = [agent.ask(s, user_id=u, thread_id="flow")["reply"] for s in steps]
    assert replies[0].intent == "triage" and replies[2].status == "needs_confirmation"
    assert replies[3].status == "done" and replies[3].details["token"].startswith("A-")
    assert PROFILES.get(u)["appointments"][0]["department"] == "children"
    later = agent.ask("show my appointments", user_id=u, thread_id="another-thread")["reply"]
    assert "Srinivas" in later.say


def test_emergency_uses_two_tools(agent):
    out = agent.ask("My mother fainted and is not breathing", user_id=uid(), thread_id="e")
    tools = [s["tool"] for s in out["trace"] if s["type"] == "tool_call"]
    assert out["reply"].status == "emergency" and tools == ["triage_symptoms", "get_help_contact"]


def test_unclear_request_gets_four_choices(agent):
    r = agent.ask("what is the weather", user_id=uid(), thread_id="c")["reply"]
    assert r.intent == "clarify" and len(r.choices) == 4


# ---------- Step 5: multi-agent ----------
def test_supervisor_routes_to_specialists():
    a = SahajAgent(Settings(provider="offline", multi_agent=True), checkpointer=make_checkpointer(False))
    care = a.ask("My father has chest pain", user_id=uid(), thread_id="s1")
    ben = a.ask("When is the PHC open?", user_id=uid(), thread_id="s2")
    assert care["trace"][0]["tool"] == "ask_care_agent" and "108" in care["reply"].say
    assert ben["trace"][0]["tool"] == "ask_benefits_agent"


# ---------- Any tool-calling LLM: scripted model speaking the real protocol ----------
class ScriptedLLM(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def test_agent_with_scripted_llm_tool_calls():
    script = iter([
        AIMessage(content="", tool_calls=[{"name": "check_scheme_eligibility", "args": {"age": 72}, "id": "c1"}]),
        AIMessage(content="", tool_calls=[{"name": "AgentReply", "id": "c2", "args": {
            "say": "మీరు ఆయుష్మాన్ వయ వందన కార్డుకు అర్హులు కావచ్చు.", "language": "te",
            "intent": "check_scheme", "status": "info", "choices": [], "details": {"scheme": "Vay Vandana"}}}]),
    ])
    a = SahajAgent(Settings(provider="gemini"), checkpointer=make_checkpointer(False), model=ScriptedLLM(messages=script))
    out = a.ask("నాకు 72 ఏళ్ళు, ఆయుష్మాన్ కార్డు వస్తుందా?", user_id=uid(), thread_id="llm")
    assert isinstance(out["reply"], AgentReply) and out["reply"].language == "te"
    assert out["trace"][0]["tool"] == "check_scheme_eligibility"
    assert "likely_eligible" in out["trace"][1]["result"]


# ---------- Step 8 + 9: output and API ----------
def test_pdf_slip(agent):
    u = uid()
    for s in ["Book an eye doctor tomorrow", "11:00", "yes"]:
        agent.ask(s, user_id=u, thread_id="pdf")
    path = make_slip_pdf(u)
    assert open(path, "rb").read(4) == b"%PDF"


def test_api_chat():
    from fastapi.testclient import TestClient

    import api

    c = TestClient(api.app)
    r = c.post("/chat", json={"message": "Am I eligible for Ayushman Bharat? I am 72", "user_id": uid()})
    assert r.status_code == 200 and r.json()["reply"]["intent"] == "check_scheme"
    assert c.get("/health").json()["ok"] is True


# ---------- Beta app (web + API + study logging) ----------
def test_beta_server_endpoints(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    import beta_server as bs

    monkeypatch.setattr(bs, "LOG_CSV", tmp_path / "log.csv")
    monkeypatch.setattr(bs, "SUS_CSV", tmp_path / "sus.csv")
    monkeypatch.setattr(bs, "EVAL_CSV", tmp_path / "eval.csv")
    c = TestClient(bs.app)
    assert "SahajSwasthya" in c.get("/").text
    r = c.post("/api/chat", json={"message": "Call the ambulance", "user_id": uid()}).json()
    assert r["reply"]["status"] == "emergency"
    assert c.post("/api/route/9").json()["correct"] is True
    assert c.post("/api/feedback", json={"participant": "P1", "answers": [5, 1, 5, 1, 5, 1, 5, 1, 5, 1]}).json()["sus"] == 100
    assert c.post("/api/log", json={"participant": "P1", "task": "T4", "mode": "voice", "seconds": 9.8, "turns": 1,
                                    "taps": 0, "errors": 0, "completed": True}).json()["saved"]
    assert (tmp_path / "log.csv").read_text().count("\n") == 2


def test_sus_formula():
    from beta_server import sus_score

    assert sus_score([3] * 10) == 50 and sus_score([4, 2, 5, 2, 4, 1, 5, 2, 4, 2]) == 82.5

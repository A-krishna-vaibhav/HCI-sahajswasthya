"""A rule-based stand-in for the LLM, so the whole agent runs with no key and
no internet (demo backup, unit tests). It speaks LangChain's tool-calling
protocol exactly like Gemini or Llama would: it returns AIMessages with
tool_calls, reads ToolMessages, and finishes by calling the AgentReply tool.

It understands English plus a few Telugu/Hindi keywords and replies in
English. Use Gemini or Ollama for real multilingual understanding.
"""
from __future__ import annotations

import ast
import json
import re
import uuid
from typing import Any, ClassVar

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from .data import RED_FLAGS

DAY = [("dayafter", r"day after|ఎల్లుండి|परसों"), ("tomorrow", r"tomorrow|రేపు|कल"), ("today", r"today|ఈరోజు|आज")]
TIMES = [("morning", r"morning|ఉదయం|सुबह"), ("afternoon", r"afternoon|noon|మధ్యాహ్నం|दोपहर"), ("night", r"night|evening|రాత్రి|रात")]
YES = r"^\s*(yes|y|ok|okay|correct|confirm|sure|haan|ha|అవును|సరే|हाँ|हां|ठीक)"
NO = r"^\s*(no|change|wrong|cancel|వద్దు|లేదు|नहीं|बदल)"


def _find(pairs, text):
    for key, rx in pairs:
        if re.search(rx, text, re.I):
            return key
    return None


def _parse(content: Any) -> Any:
    if isinstance(content, (dict, list)):
        return content
    for loader in (json.loads, ast.literal_eval):
        try:
            return loader(content)
        except Exception:  # noqa: BLE001
            pass
    return {"text": str(content)}


class OfflineToolModel(BaseChatModel):
    tool_names: list[str] = []

    @property
    def _llm_type(self) -> str:
        return "sahaj-offline-rules"

    def bind_tools(self, tools, **kwargs):  # noqa: D401
        names = []
        for t in tools:
            names.append(getattr(t, "name", None) or (t.get("name") if isinstance(t, dict) else None)
                         or getattr(t, "__name__", str(t)))
        return self.model_copy(update={"tool_names": names})

    # ---- helpers -------------------------------------------------------
    @staticmethod
    def _call(name: str, args: dict) -> AIMessage:
        return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "call_" + uuid.uuid4().hex[:8], "type": "tool_call"}])

    def _reply(self, say, intent, status, question=None, choices=None, details=None) -> AIMessage:
        args = {"say": say, "language": "en", "intent": intent, "status": status,
                "question": question, "choices": [{"label": c, "value": v} for c, v in (choices or [])],
                "details": {k: str(v) for k, v in (details or {}).items()}}
        if "AgentReply" in self.tool_names:
            return self._call("AgentReply", args)
        return AIMessage(content=say)  # used as a plain sub-agent (step 5)

    @staticmethod
    def _last_human(msgs) -> str:
        for m in reversed(msgs):
            if isinstance(m, HumanMessage):
                return m.content if isinstance(m.content, str) else str(m.content)
        return ""

    @staticmethod
    def _pending(msgs) -> dict:
        """Details of the previous AgentReply in this thread (short-term memory)."""
        for m in reversed(msgs[:-1]):
            if isinstance(m, AIMessage):
                for tc in m.tool_calls or []:
                    if tc["name"] == "AgentReply":
                        return tc["args"].get("details", {}) or {}
        return {}

    # ---- the policy ----------------------------------------------------
    def _decide(self, text: str, p: dict) -> AIMessage:
        t = text.lower()
        pend = p.get("_pending")
        if pend == "book_day" and _find(DAY, t):
            return self._call("find_slots", {"department": p["department"], "day": _find(DAY, t)})
        if pend == "book_slot":
            m = re.search(r"\b(\d{1,2})[:.](\d{2})\b", t)
            if m:
                return self._call("book_appointment", {"department": p["department"], "day": p["day"], "slot": f"{int(m.group(1)):02d}:{m.group(2)}"})
        if pend == "book_confirm":
            if re.search(YES, t):
                return self._call("book_appointment", {"department": p["department"], "day": p["day"], "slot": p["slot"], "confirmed": True})
            if re.search(NO, t):
                return self._ask_day(p["department"])
        if pend in ("rem_times", "rem_food", "rem_confirm"):
            times = p.get("times", "").split(",") if p.get("times") else []
            if pend == "rem_times":
                times = [k for k, rx in TIMES if re.search(rx, t)]
                if times:
                    return self._reminder(p["medicine"], times, None)
            if pend == "rem_food":
                food = "before" if re.search(r"before|ముందు|पहले", t) else "after" if re.search(r"after|తర్వాత|बाद", t) else None
                if food:
                    return self._call("set_medicine_reminder", {"medicine": p["medicine"], "times": times, "food": food})
            if pend == "rem_confirm" and re.search(YES, t):
                return self._call("set_medicine_reminder", {"medicine": p["medicine"], "times": times, "food": p["food"], "confirmed": True})
        if pend == "scheme_age":
            m = re.search(r"\b(\d{2,3})\b", t)
            if m:
                return self._call("check_scheme_eligibility", {"age": int(m.group(1))})
        if pend == "scheme_ration":
            if re.search(YES, t):
                return self._call("check_scheme_eligibility", {"age": int(p["age"]), "has_ration_card": True})
            if re.search(NO, t):
                return self._call("check_scheme_eligibility", {"age": int(p["age"]), "has_ration_card": False})

        # ---- fresh request: route it --------------------------------
        if any(f in t for f in RED_FLAGS):
            return self._call("triage_symptoms", {"symptoms": text})
        if re.search(r"ambulance|108|emergency|అంబులెన్స్|एम्बुलेंस|एंबुलेंस", t):
            return self._call("get_help_contact", {"who": "ambulance"})
        if re.search(r"\basha\b|ఆశా|आशा", t):
            return self._call("get_help_contact", {"who": "asha"})
        if re.search(r"\bphc\b|health cent|ఆరోగ్య కేంద్రం|स्वास्थ्य केंद्र", t) and re.search(r"call|phone|contact|కాల్|फोन|कॉल", t):
            return self._call("get_help_contact", {"who": "phc"})
        if re.search(r"show|list|my appointments|my reminders|my medicines|నా ", t) and re.search(r"appointment|reminder|medicine|మందు|అపాయింట్", t):
            return self._call("list_my_items", {"kind": "reminders" if re.search(r"reminder|medicine|మందు|दवा", t) else "appointments"})
        if re.search(r"remind|tablet|pill|medicine|forget|మందు|మాత్ర|दवा|गोली", t):
            med = "BP tablet" if re.search(r"\bbp\b|pressure|బీపీ|बीपी", t) else "Sugar tablet" if re.search(r"sugar|diabet|షుగర్|शुगर", t) else "Tablet"
            times = [k for k, rx in TIMES if re.search(rx, t)]
            food = "before" if re.search(r"before food|ముందు|पहले", t) else "after" if re.search(r"after food|తర్వాత|बाद", t) else None
            return self._reminder(med, times, food)
        if re.search(r"ayushman|scheme|card|eligib|yojana|పథకం|ఆయుష్మాన్|योजना|आयुष्मान", t) and not re.search(r"document|bring|how to get|enrol", t):
            m = re.search(r"\b(\d{2,3})\b", t)
            return self._call("check_scheme_eligibility", {"age": int(m.group(1))} if m else {})
        if re.search(r"\b(what|when|which|where|how|timing|time|open|document|bring|vaccin|free)\b", t):
            return self._call("search_health_info", {"query": text})
        if re.search(r"book|appointment|doctor|checkup|check-up|డాక్టర్|అపాయింట్|डॉक्टर|अपॉइंटमेंट", t) and not re.search(r"fever|cough|pain|cold|vomit|dizzy|giddy", t):
            dept = self._dept(t)
            day = _find(DAY, t)
            return self._call("find_slots", {"department": dept, "day": day}) if day else self._ask_day(dept)
        if re.search(r"fever|cough|cold|pain|vomit|dizzy|giddy|sick|unwell|headache|loose motion|జ్వరం|దగ్గు|నొప్పి|బుఖార్|बुखार|खांसी|दर्द|उल्टी", t):
            patient = "child" if re.search(r"child|baby|grandson|granddaughter|son|daughter|పిల్ల|మనవ|बच्च|पोता|पोती", t) else "pregnant" if "pregnan" in t else "self"
            return self._call("triage_symptoms", {"symptoms": text, "patient": patient})
        return self._reply(
            "Sorry, I did not understand. What do you need?", "clarify", "needs_input",
            question="Choose one", choices=[("See a doctor", "book a doctor"), ("My medicines", "medicine reminder"),
                                            ("Health schemes", "ayushman scheme"), ("Call for help", "call asha")])

    @staticmethod
    def _dept(t: str) -> str:
        if re.search(r"child|baby|grandson|granddaughter|kid|పిల్ల|మనవ|बच्च", t):
            return "children"
        if re.search(r"pregnan|women|woman|గర్భ|गर्भ", t):
            return "women"
        if re.search(r"\beye|vision|కంటి|कళ్ళు|आँख", t):
            return "eye"
        if re.search(r"tooth|teeth|dental|పన్ను|दांत", t):
            return "dental"
        return "general"

    def _ask_day(self, dept: str) -> AIMessage:
        return self._reply("Which day would you like to see the doctor?", "book_appointment", "needs_input",
                           question="Which day?", choices=[("Today", "today"), ("Tomorrow", "tomorrow"), ("Day after tomorrow", "day after tomorrow")],
                           details={"_pending": "book_day", "department": dept})

    def _reminder(self, med, times, food) -> AIMessage:
        if not times:
            return self._reply(f"When should I remind you to take your {med}?", "set_reminder", "needs_input",
                               question="When?", choices=[("Morning", "morning"), ("Night", "night"), ("Morning and night", "morning and night"), ("Morning, afternoon and night", "morning afternoon and night")],
                               details={"_pending": "rem_times", "medicine": med})
        if not food:
            return self._reply("Before food or after food?", "set_reminder", "needs_input", question="Before or after food?",
                               choices=[("Before food", "before food"), ("After food", "after food")],
                               details={"_pending": "rem_food", "medicine": med, "times": ",".join(times)})
        return self._call("set_medicine_reminder", {"medicine": med, "times": times, "food": food})

    def _after_tool(self, name: str, args: dict, r: Any, human: str) -> AIMessage:
        if name == "triage_symptoms":
            if r.get("red_flag"):
                return self._call("get_help_contact", {"who": "ambulance"})
            day = _find(DAY, human.lower())
            if day:
                return self._call("find_slots", {"department": r["department"], "day": day})
            msg = self._ask_day(r["department"])
            a = msg.tool_calls[0]["args"] if msg.tool_calls else None
            if a:
                a["say"] = f"Please see {r['doctor']} at your PHC. {r['note']} Which day suits you?"
                a["intent"] = "triage"
            return msg
        if name == "find_slots":
            slots = r.get("slots", [])
            if not slots:
                return self._ask_day(r["department"])
            return self._reply(f"{r['doctor']} is free {args['day'].replace('dayafter', 'day after tomorrow')}. Pick a time.",
                               "book_appointment", "needs_input", question="Which time?",
                               choices=[(s, s) for s in slots[:4]],
                               details={"_pending": "book_slot", "department": args["department"], "day": args["day"]})
        if name == "book_appointment":
            if r.get("status") == "needs_confirmation":
                return self._reply(f"Please check: {r['read_back']} Is this correct?", "book_appointment", "needs_confirmation",
                                   question="Is this correct?", choices=[("Yes, correct", "yes"), ("Change", "change")],
                                   details={"_pending": "book_confirm", **{k: args[k] for k in ("department", "day", "slot")}})
            if r.get("status") == "booked":
                return self._reply(f"Your appointment is booked. Token {r['token']}, {r['day']} at {r['slot']}. Please bring {r['bring']}.",
                                   "book_appointment", "done", details={k: r[k] for k in ("token", "doctor", "day", "slot")})
            return self._reply(r.get("message", "That time is not free.") + " Pick another time.", "book_appointment", "needs_input",
                               choices=[(s, s) for s in r.get("free_slots", [])[:4]],
                               details={"_pending": "book_slot", "department": args["department"], "day": args["day"]})
        if name == "set_medicine_reminder":
            if r.get("status") == "needs_confirmation":
                return self._reply(f"Please check: {r['read_back']}. Shall I save it?", "set_reminder", "needs_confirmation",
                                   choices=[("Yes, save", "yes"), ("Change", "change")],
                                   details={"_pending": "rem_confirm", "medicine": args["medicine"], "times": ",".join(args["times"]), "food": args.get("food", "any")})
            if r.get("status") == "saved":
                return self._reply(f"Reminder saved for {r['medicine']}: {', '.join(r['times'])}.", "set_reminder", "done",
                                   details={"medicine": r["medicine"], "times": ", ".join(r["times"]), "food": r["food"]})
            return self._reminder(args.get("medicine", "Tablet"), [], None)
        if name == "check_scheme_eligibility":
            st = r.get("status")
            if st == "needs" and r["missing"] == "age":
                return self._reply("How old are you?", "check_scheme", "needs_input", question="Age?",
                                   choices=[("Below 60", "55"), ("60 to 69", "65"), ("70 or above", "72")], details={"_pending": "scheme_age"})
            if st == "needs":
                return self._reply("Do you have a ration card?", "check_scheme", "needs_input",
                                   choices=[("Yes", "yes"), ("No", "no")], details={"_pending": "scheme_ration", "age": args["age"]})
            say = {"likely_eligible": f"You are likely eligible for the {r['scheme']}, with cover {r['cover']}. {r['next']}.",
                   "possibly_eligible": f"You may be eligible for {r['scheme']}. {r['next']}.",
                   "unlikely": f"You may not be eligible under these rules. {r['next']}."}[st]
            return self._reply(say, "check_scheme", "info", details={"result": st})
        if name == "get_help_contact":
            emergency = r["number"] == "108"
            say = ("This may be an emergency. Call 108 for an ambulance now." if emergency
                   else f"Call {r['name']} on {r['number']}.")
            return self._reply(say, "call_help", "emergency" if emergency else "done", details=r)
        if name == "list_my_items":
            kind, items = next(iter(r.items()))
            if not items:
                return self._reply(f"You have no saved {kind} yet.", "show_items", "info")
            if kind == "appointments":
                say = "Your appointments: " + "; ".join(f"{a['doctor']} {a['day']} {a['slot']} (token {a['token']})" for a in items)
            else:
                say = "Your reminders: " + "; ".join(f"{x['medicine']} {', '.join(x['times'])}" for x in items)
            return self._reply(say, "show_items", "info")
        if name == "search_health_info":
            if not (isinstance(r, list) and r and r[0].get("id") != "none"):
                return self._decide("", {})  # nothing relevant -> clarify with the 4 main choices
            return self._reply(r[0]["text"] if isinstance(r, list) and r else "I could not find that. Please ask your ASHA worker.",
                               "health_info", "info", details={"source": r[0]["id"] if isinstance(r, list) and r else "none"})
        if name.startswith("ask_"):
            text = r.get("text", str(r)) if isinstance(r, dict) else str(r)
            return self._reply(text, "other", "info", details={"specialist": name.replace("ask_", "")})
        return self._reply(str(r)[:300], "other", "info")

    # ---- BaseChatModel API ---------------------------------------------
    def _generate(self, messages: list[BaseMessage], stop=None, run_manager=None, **kwargs) -> ChatResult:
        last = messages[-1]
        if isinstance(last, ToolMessage) and last.name != "AgentReply":
            call_args = {}
            for m in reversed(messages):
                if isinstance(m, AIMessage):
                    for tc in m.tool_calls or []:
                        if tc["id"] == last.tool_call_id:
                            call_args = tc["args"]
                    break
            msg = self._after_tool(last.name, call_args, _parse(last.content), self._last_human(messages))
        else:
            msg = self._decide(self._last_human(messages), self._pending(messages))
        msg = self._delegate(msg, self._last_human(messages))
        return ChatResult(generations=[ChatGeneration(message=msg)])

    CARE: ClassVar[set[str]] = {"triage_symptoms", "find_slots", "book_appointment", "get_help_contact"}

    def _delegate(self, msg: AIMessage, human: str) -> AIMessage:
        """Supervisor mode (step 5): if a service tool is not bound here but a
        specialist is, hand the whole request to that specialist."""
        if not msg.tool_calls or "ask_care_agent" not in self.tool_names:
            return msg
        name = msg.tool_calls[0]["name"]
        if name in self.tool_names:
            return msg
        target = "ask_care_agent" if name in self.CARE else "ask_benefits_agent"
        return self._call(target, {"request": human})

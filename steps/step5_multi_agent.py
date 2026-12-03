"""STEP 5 - Multi-agent: supervisor + specialists.   python -m steps.step5_multi_agent"""
from sahaj.agent import SahajAgent
from sahaj.config import Settings

agent = SahajAgent(Settings(multi_agent=True))
for q in ["Book a children doctor tomorrow", "Am I eligible for Ayushman Bharat? I am 72",
          "My father has chest pain and cannot breathe"]:
    out = agent.ask(q, user_id="step5", thread_id="step5")
    who = [s["tool"] for s in out["trace"] if s["type"] == "tool_call"]
    print(f"USER: {q}\n  supervisor -> {who}\n  ANSWER: {out['reply'].say}\n")

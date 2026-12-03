"""STEP 4 - Reasoning and tool use (ReAct loop).   python -m steps.step4_tools"""
import json

from sahaj.agent import SahajAgent
from sahaj.tools import ALL_TOOLS

print("Tools the agent can call:")
for t in ALL_TOOLS:
    print(f"  - {t.name}: {t.description.splitlines()[0]}")

agent = SahajAgent()
print(f"\nModel: {agent.settings.resolved_provider()}\n")
for q in ["My father has chest pain and cannot breathe", "What documents should I bring to the PHC?"]:
    out = agent.ask(q, user_id="step4", thread_id=f"step4-{q[:5]}")
    print(f"USER: {q}")
    for s in out["trace"]:
        print("  ", "ACT " if s["type"] == "tool_call" else "OBS ", s["tool"], json.dumps(s.get("args") or s.get("result"))[:120])
    print(f"  ANSWER: {out['reply'].say}\n")

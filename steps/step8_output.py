"""STEP 8 - Deliver the output: JSON for machines, PDF for people.   python -m steps.step8_output"""
from sahaj.agent import SahajAgent
from sahaj.output import make_slip_pdf, slip_markdown, to_json

agent = SahajAgent()
user = "step8-user"
for q in ["Book an eye doctor tomorrow", "10:15", "yes"]:
    out = agent.ask(q, user_id=user, thread_id="step8")
agent.ask("Remind me to take my sugar tablet morning after food", user_id=user, thread_id="step8b")
agent.ask("yes", user_id=user, thread_id="step8b")

print("JSON (for the app):\n" + to_json(out["reply"]))
print("\nMarkdown (for people):\n" + slip_markdown(user))
print("\nPDF slip:", make_slip_pdf(user))

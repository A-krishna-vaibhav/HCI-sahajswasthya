"""Chat with the agent in the terminal.  python cli.py  (type 'quit' to stop)"""
from sahaj.agent import SahajAgent

if __name__ == "__main__":
    agent = SahajAgent()
    thread = "cli-session"
    print(f"SahajSwasthya agent ({agent.settings.resolved_provider()} model). Type 'quit' to stop.\n")
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"quit", "exit"}:
            break
        out = agent.ask(text, user_id="cli-user", thread_id=thread)
        r = out["reply"]
        for step in out["trace"]:
            if step["type"] == "tool_call":
                print(f"   [tool] {step['tool']}({step['args']})")
        print(f"Agent: {r.say}")
        if r.choices:
            print("       choices: " + " | ".join(c.label for c in r.choices))
        print()

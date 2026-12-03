"""STEP 6 - Short-term and long-term memory.   python -m steps.step6_memory"""
from sahaj.agent import SahajAgent
from sahaj.memory import PROFILES

agent = SahajAgent()
user = "step6-user"
print("Conversation 1 (short-term memory: 'tomorrow', '09:30', 'yes' only make sense in context)")
for q in ["Book a general doctor", "tomorrow", "09:30", "yes"]:
    print(f"  USER: {q:28} AGENT: {agent.ask(q, user_id=user, thread_id='conv-1')['reply'].say}")

print("\nConversation 2, a NEW thread (long-term memory: the profile is remembered)")
print(f"  USER: show my appointments        AGENT: {agent.ask('show my appointments', user_id=user, thread_id='conv-2')['reply'].say}")
print(f"\nProfile summary injected into the prompt: {PROFILES.summary(user)}")

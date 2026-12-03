"""STEP 3 - Prompt and tune behaviour.   python -m steps.step3_prompt"""
from sahaj.config import SETTINGS
from sahaj.prompts import SYSTEM_PROMPT

print(SYSTEM_PROMPT)
print(f"\nTuning: temperature={SETTINGS.temperature} (0 = same tool choice every time), "
      f"output forced into AgentReply, few-shot examples above.")

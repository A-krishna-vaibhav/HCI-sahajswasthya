"""STEP 2 - Structured input and output (Pydantic -> JSON Schema).   python -m steps.step2_schemas"""
import json

from sahaj.schemas import AgentReply, BookingInput, TriageInput

print("INPUT schema the LLM must fill to call book_appointment:")
print(json.dumps(BookingInput.model_json_schema()["properties"], indent=2))
print("\nOUTPUT schema of every final answer (AgentReply):")
print(json.dumps(list(AgentReply.model_json_schema()["properties"]), indent=2))
print("\nValidation example - a bad value is rejected before any tool runs:")
try:
    TriageInput(symptoms="fever", patient="grandfather")
except Exception as e:  # pydantic.ValidationError
    print(" ", str(e).splitlines()[0], "->", str(e).splitlines()[2].strip())

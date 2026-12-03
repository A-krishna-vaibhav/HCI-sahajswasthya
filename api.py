"""STEP 9 (optional) - Expose the agent as an API.

Run:  uvicorn api:app --reload      then open http://127.0.0.1:8000/docs
Any front end (Android app, IVR, WhatsApp bot) can call POST /chat.
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from sahaj.agent import SahajAgent
from sahaj.memory import PROFILES
from sahaj.output import make_slip_pdf
from sahaj.schemas import AgentReply

app = FastAPI(title="SahajSwasthya Agent API", version="1.0")
AGENT = SahajAgent()


class ChatIn(BaseModel):
    message: str
    user_id: str = "demo-user"
    thread_id: str | None = None
    language: str = "en"


class ChatOut(BaseModel):
    reply: AgentReply
    trace: list[dict]
    thread_id: str
    latency_ms: int
    provider: str


@app.get("/health")
def health():
    return {"ok": True, "provider": AGENT.settings.resolved_provider()}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn):
    return AGENT.ask(body.message, user_id=body.user_id, thread_id=body.thread_id, language=body.language)


@app.get("/profile/{user_id}")
def profile(user_id: str):
    return PROFILES.get(user_id)


@app.get("/slip/{user_id}")
def slip(user_id: str):
    path = make_slip_pdf(user_id)
    return FileResponse(path, media_type="application/pdf", filename="sahajswasthya_slip.pdf")

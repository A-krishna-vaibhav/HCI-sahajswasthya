"""SahajSwasthya BETA - the voice-first web app connected to the LangChain agent.

Run:   python beta_server.py          then open http://127.0.0.1:8000
       (uses the model set in .env: ollama / gemini / offline)

Front end  (web/index.html): patient app + researcher panel, browser speech in/out
Back end   (this file)     : FastAPI -> SahajAgent (LangChain create_agent + tools + memory)
Study data (data/)         : usability_log.csv, sus_feedback.csv, router_eval.csv
"""
from __future__ import annotations

import csv
import time
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from sahaj.agent import SahajAgent
from sahaj.config import CARD, DATA_DIR, ROOT
from sahaj.eval_cases import CASES, is_correct, predicted_intent
from sahaj.memory import PROFILES
from sahaj.output import make_slip_pdf
from sahaj.schemas import AgentReply

app = FastAPI(title="SahajSwasthya Beta", version="0.9-beta")
AGENT = SahajAgent()
EVAL_AGENT = None  # separate agent with in-memory checkpoints for router tests

LOG_CSV = DATA_DIR / "usability_log.csv"
SUS_CSV = DATA_DIR / "sus_feedback.csv"
EVAL_CSV = DATA_DIR / "router_eval.csv"


def _append(path: Path, header: list[str], row: list) -> None:
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerow(row)


# ---------------- Models ----------------
class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    user_id: str = "beta-user"
    thread_id: str | None = None
    language: str = "en"
    via: str = "text"  # text | voice | tap


class ChatOut(BaseModel):
    reply: AgentReply
    trace: list[dict]
    thread_id: str
    latency_ms: int
    provider: str


class TaskLog(BaseModel):
    participant: str
    task: str
    mode: str
    seconds: float
    turns: int
    taps: int
    errors: int
    completed: bool
    avg_agent_ms: int | None = None
    language: str = "en"


class SUSIn(BaseModel):
    participant: str
    answers: list[int] = Field(min_length=10, max_length=10)
    comment: str = ""
    preferred_mode: str = ""


# ---------------- Routes ----------------
@app.get("/api/health")
def health():
    return {"ok": True, "provider": AGENT.settings.resolved_provider(), "agent": CARD.name, "version": app.version}


@app.post("/api/chat", response_model=ChatOut)
def chat(body: ChatIn):
    try:
        return AGENT.ask(body.message, user_id=body.user_id, thread_id=body.thread_id, language=body.language)
    except Exception as e:  # model down, quota, etc. -> tell the UI, it falls back gracefully
        raise HTTPException(status_code=503, detail=f"Agent unavailable: {type(e).__name__}: {e}") from e


@app.get("/api/profile/{user_id}")
def profile(user_id: str):
    return PROFILES.get(user_id)


@app.get("/api/slip/{user_id}")
def slip(user_id: str):
    return FileResponse(make_slip_pdf(user_id), media_type="application/pdf", filename="sahajswasthya_slip.pdf")


@app.post("/api/log")
def log_task(t: TaskLog):
    _append(LOG_CSV, ["timestamp", "participant", "task", "mode", "seconds", "turns", "taps", "errors",
                      "completed", "avg_agent_ms", "language"],
            [datetime.now().isoformat(timespec="seconds"), t.participant, t.task, t.mode, round(t.seconds, 2),
             t.turns, t.taps, t.errors, int(t.completed), t.avg_agent_ms, t.language])
    return {"saved": True}


def sus_score(answers: list[int]) -> float:
    """Brooke (1996): odd items score-1, even items 5-score, sum x 2.5."""
    total = sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(answers))
    return total * 2.5


@app.post("/api/feedback")
def feedback(s: SUSIn):
    if any(a < 1 or a > 5 for a in s.answers):
        raise HTTPException(422, "Answers must be 1-5")
    score = sus_score(s.answers)
    _append(SUS_CSV, ["timestamp", "participant", *[f"q{i}" for i in range(1, 11)], "sus", "preferred_mode", "comment"],
            [datetime.now().isoformat(timespec="seconds"), s.participant, *s.answers, score, s.preferred_mode, s.comment])
    return {"sus": score}


@app.get("/api/cases")
def cases():
    return [{"id": i + 1, "request": q, "gloss": g, "expected": e} for i, (q, g, e) in enumerate(CASES)]


@app.post("/api/route/{case_id}")
def route_case(case_id: int):
    """Run one test request through the agent on a fresh thread; return the predicted intent."""
    global EVAL_AGENT
    if not 1 <= case_id <= len(CASES):
        raise HTTPException(404, "No such case")
    if EVAL_AGENT is None:
        from sahaj.memory import make_checkpointer

        EVAL_AGENT = SahajAgent(AGENT.settings, checkpointer=make_checkpointer(persistent=False))
    q, _, expected = CASES[case_id - 1]
    t0 = time.perf_counter()
    try:
        out = EVAL_AGENT.ask(q, user_id=f"eval-{uuid.uuid4().hex[:6]}", thread_id=f"eval-{uuid.uuid4().hex[:6]}")
        pred = predicted_intent(out["trace"], out["reply"].intent)
        err = ""
    except Exception as e:  # noqa: BLE001
        pred, err = "error", str(e)[:200]
    ms = round((time.perf_counter() - t0) * 1000)
    ok = is_correct(case_id, pred)
    _append(EVAL_CSV, ["timestamp", "provider", "case", "request", "expected", "predicted", "correct", "ms", "error"],
            [datetime.now().isoformat(timespec="seconds"), AGENT.settings.resolved_provider(), case_id, q,
             expected, pred, int(ok), ms, err])
    return {"id": case_id, "expected": expected, "predicted": pred, "correct": ok, "ms": ms, "error": err}


@app.get("/api/export/{name}")
def export(name: str):
    files = {"usability": LOG_CSV, "sus": SUS_CSV, "router": EVAL_CSV}
    if name not in files or not files[name].exists():
        raise HTTPException(404, "No data yet")
    return FileResponse(files[name], media_type="text/csv", filename=files[name].name)


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")

if __name__ == "__main__":
    import uvicorn

    print(f"SahajSwasthya beta on http://127.0.0.1:8000  (model: {AGENT.settings.resolved_provider()})")
    uvicorn.run(app, host="127.0.0.1", port=8000)

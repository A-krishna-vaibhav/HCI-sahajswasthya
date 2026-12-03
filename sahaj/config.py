"""STEP 1 - Define the agent's role and goal.

Everything the agent is *for* lives in one place, so the prompt (step 3),
the tools (step 4) and the UI (step 9) all agree on it.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Load a .env file if python-dotenv is installed (optional).
try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass


@dataclass(frozen=True)
class AgentCard:
    """Step 1 answers three questions: what will it do, who is it helping,
    and what output will it create?"""

    name: str = "SahajSwasthya"
    role: str = (
        "A patient, voice-first health-service assistant for elderly and "
        "low-literacy people in rural Telangana and Andhra Pradesh."
    )
    helps: str = (
        "Elderly patients, low-literacy adults, and the ASHA workers who "
        "help them."
    )
    goal: str = (
        "Let the user finish a health task on their own, in their own "
        "language, without reading: book a PHC appointment, set medicine "
        "reminders, check Ayushman Bharat eligibility, get the right help "
        "quickly, or answer simple health-service questions."
    )
    outputs: tuple[str, ...] = (
        "A short spoken-style reply in the user's language (Telugu, Hindi or English)",
        "A structured JSON result (AgentReply) for the app",
        "A printable PDF slip for bookings and reminders",
    )
    will_not: tuple[str, ...] = (
        "Diagnose illness or prescribe medicine",
        "Save a booking or reminder without the user saying yes",
        "Invent details the user did not give",
    )
    languages: tuple[str, ...] = ("te", "hi", "en")
    # Example from the image, adapted: "a health assistant that hears a
    # request, picks the right service and speaks the result".
    example: str = (
        "User: 'నా మనవడికి దగ్గు, రేపు డాక్టర్ దగ్గరికి వెళ్ళాలి' -> agent triages "
        "(children's doctor), finds tomorrow's slots, reads the booking back, "
        "books it after 'yes', speaks the token number, and makes a PDF slip."
    )


CARD = AgentCard()


@dataclass
class Settings:
    """Runtime settings, read from environment variables (see .env.example)."""

    provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "").lower())
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-3.6-flash"))
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen3:8b"))
    # The prompt + 8 tool schemas are ~2,000 tokens, so give Ollama a bigger window
    # than its default, or it silently drops the start of the prompt.
    ollama_num_ctx: int = field(default_factory=lambda: int(os.getenv("OLLAMA_NUM_CTX", "8192")))
    # Qwen3 "thinks" before answering by default; off = much faster replies.
    ollama_think: bool = field(default_factory=lambda: os.getenv("OLLAMA_THINK", "0") == "1")
    temperature: float = field(default_factory=lambda: float(os.getenv("TEMPERATURE", "0")))
    multi_agent: bool = field(default_factory=lambda: os.getenv("MULTI_AGENT", "0") == "1")

    def resolved_provider(self) -> str:
        if self.provider:
            return self.provider
        if os.getenv("GOOGLE_API_KEY"):
            return "gemini"
        return "offline"


SETTINGS = Settings()


def get_chat_model(settings: Settings | None = None):
    """Return a LangChain chat model. All three options are free.

    - gemini : Google AI Studio free tier (needs GOOGLE_API_KEY)
    - ollama : a local model on your laptop (needs `ollama pull qwen3:8b`)
    - offline: a built-in rule-based model, no internet or key (demo/backup)
    """
    s = settings or SETTINGS
    provider = s.resolved_provider()
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(model=s.gemini_model, temperature=s.temperature)
    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=s.ollama_model, temperature=s.temperature,
                          num_ctx=s.ollama_num_ctx, reasoning=s.ollama_think, keep_alive="30m")
    from .offline_model import OfflineToolModel

    return OfflineToolModel()


def describe() -> str:
    c = CARD
    lines = [
        f"Agent: {c.name}",
        f"Role: {c.role}",
        f"Helps: {c.helps}",
        f"Goal: {c.goal}",
        "Outputs:",
        *[f"  - {o}" for o in c.outputs],
        "Will not:",
        *[f"  - {o}" for o in c.will_not],
        f"Example: {c.example}",
    ]
    return "\n".join(lines)

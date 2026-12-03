---
title: "Building the SahajSwasthya AI Agent with LangChain"
subtitle: "Step-by-step guide: the 9 steps of building an AI agent from scratch, applied to the HCI project"
---

**Ayyagari Krishna Vaibhav** · Human–Computer Interaction · University of Hyderabad · 20 November 2026

# What you are building

A LangChain agent that takes one request from an elderly or low-literacy user (typed, spoken or tapped, in Telugu, Hindi or English), **reasons about it, chooses the right tools, uses them, and replies** in a short spoken-style answer plus structured JSON and a PDF slip.

How one request flows:

1. **Input:** the user types, speaks or taps in the Gradio UI (or calls the API).
2. **Agent:** the LLM reads the system prompt (step 3) and the user's memory (step 6), then reasons about which tool to use (step 4).
3. **Tools:** `triage_symptoms`, `find_slots`, `book_appointment`, `set_medicine_reminder`, `check_scheme_eligibility`, `get_help_contact`, `list_my_items` and the retriever `search_health_info` do the real work.
4. **Output:** the agent answers in the `AgentReply` schema (step 2): spoken text, JSON for the app, and a PDF slip (step 8).

| Step (from the poster) | Where it is in the code | Demo command |
|---|---|---|
| 1 Define the role and goal | `sahaj/config.py` (`AgentCard`) | `python -m steps.step1_role` |
| 2 Structured input and output | `sahaj/schemas.py` (Pydantic) | `python -m steps.step2_schemas` |
| 3 Prompt and tune behaviour | `sahaj/prompts.py`, `TEMPERATURE` | `python -m steps.step3_prompt` |
| 4 Reasoning and tool use | `sahaj/tools.py`, `sahaj/agent.py` | `python -m steps.step4_tools` |
| 5 Multi-agent logic (if needed) | `sahaj/multi_agent.py` | `python -m steps.step5_multi_agent` |
| 6 Memory and long-term context | `sahaj/memory.py`, middleware in `agent.py` | `python -m steps.step6_memory` |
| 7 Voice (optional) | `sahaj/voice.py` | `python -m steps.step7_voice` |
| 8 Deliver the output | `sahaj/output.py` | `python -m steps.step8_output` |
| 9 UI or API (optional) | `app_gradio.py`, `api.py` | `python app_gradio.py` |

Everything is free: Gemini's free tier or a local Ollama model, plus open-source libraries. A built-in **offline model** lets every step run with no key and no internet, so the demo still works if the network fails.

# Step 0 · Set up (10 minutes)

1. Install Python 3.10 or newer.
2. Unzip the project, open a terminal in the `sahaj_agent` folder, and create a virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   source .venv/bin/activate       # Mac / Linux
   pip install -r requirements.txt
   ```

3. Choose a model (all free):
   - **Gemini (recommended):** create a key at Google AI Studio (aistudio.google.com/apikey). Copy `.env.example` to `.env` and paste the key. Check the model list in AI Studio; if `gemini-3.6-flash` is not shown, set `GEMINI_MODEL` to any free "flash" model listed there.
   - **Ollama (offline, no key):** install Ollama, run `ollama pull qwen3:8b` (or `qwen3:4b` on an 8 GB laptop), and set `LLM_PROVIDER=ollama` and `OLLAMA_MODEL` in `.env`.
   - **Offline rules:** set `LLM_PROVIDER=offline` (or leave the key empty). This is a demo backup: English understanding, English replies.
4. Check everything works: `python -m pytest -q` (14 tests, no key needed).

> Note on the tutorials: older LangChain tutorials use `initialize_agent` or `AgentExecutor`. LangChain 1.x replaces these with `create_agent`, which runs on LangGraph. This project uses the current API (LangChain 1.5, LangGraph 1.2).

# Step 1 · Define the agent's role and goal

**Poster:** What will it do, who is it helping, what output will it create?

**What we did:** `sahaj/config.py` holds an `AgentCard` that answers exactly these questions, plus what the agent must never do. Every other part (prompt, tools, UI) reads from it.

```python
@dataclass(frozen=True)
class AgentCard:
    name = "SahajSwasthya"
    role = "Voice-first health assistant, elderly + low-literacy"
    helps = "Elderly patients, low-literacy adults and ASHA workers"
    goal = "Finish a health task alone, in own language, no reading"
    outputs = ("Spoken reply", "AgentReply JSON", "PDF slip")
    will_not = ("Diagnose", "Save without a yes", "Invent details")
```

**Run:** `python -m steps.step1_role`

**HCI link:** the role comes straight from the personas (Lakshmamma, 68; Ramesh, ASHA worker) and the problem statement.

# Step 2 · Design structured input and output

**Poster:** Define what goes in and out with JSON schemas. Avoid messy text: think like an API.

**What we did:** every tool takes a Pydantic model, so the LLM must fill typed, validated fields. Wrong values (for example `day="next week"`) are rejected before any tool runs. The agent's final answer is always an `AgentReply`:

```python
class BookingInput(BaseModel):
    department: Literal["general", "children", "women", "eye"]
    day: Literal["today", "tomorrow", "dayafter"]
    slot: str
    confirmed: bool = False   # True only after a clear yes

class AgentReply(BaseModel):
    say: str                      # what is spoken to the user
    language: Literal["te", "hi", "en"]
    intent: Literal["triage", "book_appointment", "set_reminder", ...]
    status: Literal["done", "needs_input", ...]
    question: str | None          # the ONE next question
    choices: list[Choice]         # at most 4 tap-able buttons
    details: dict[str, str]       # token, slot, doctor ...
```

**Run:** `python -m steps.step2_schemas`

**HCI link:** `choices` (at most 4) puts Hick's law into the schema; `status=needs_confirmation` implements error prevention.

# Step 3 · Prompt and tune its behaviour

**Poster:** Start with role-based system prompts; use prompt or prefix tuning for a consistent persona.

**What we did:** `sahaj/prompts.py` builds a role-based system prompt from the AgentCard with four parts: how to talk (short, kind, user's language, one question at a time), how to work (which tool for what), safety rules, and few-shot examples in English and Telugu. Tuning without paid fine-tuning:

- **Temperature 0**, so the same request always picks the same tool.
- **Few-shot examples** as a hand-written prefix.
- **A fixed output schema**, so the persona's answers always have the same shape.

**Run:** `python -m steps.step3_prompt`

# Step 4 · Add reasoning and tool use

**Poster:** Use ReAct (reasoning + action) and chain-of-thought; give it web search, code interpreters and retrievers.

**What we did:** eight tools in `sahaj/tools.py`, seven service tools and one **retriever** over a small health-service knowledge base. `create_agent` runs the ReAct loop: the model reasons, calls a tool, reads the result, and repeats until it answers.

```python
agent = create_agent(
    model=get_chat_model(),         # Gemini / Ollama / offline
    tools=ALL_TOOLS,                # step 4
    response_format=ToolStrategy(AgentReply),   # step 2
    middleware=[prompt_with_profile],   # steps 3 + 6
    context_schema=Context,
    checkpointer=make_checkpointer(),   # step 6
)
```

Safety stays **in code**, not only in the prompt: `triage_symptoms` checks red-flag words itself, and `book_appointment` refuses to save unless `confirmed=True`.

**Run:** `python -m steps.step4_tools`. You will see the loop, for example:

```text
USER: My father has chest pain and cannot breathe
   ACT  triage_symptoms {"symptoms": "..."}
   OBS  triage_symptoms {"red_flag": true, ...}
   ACT  get_help_contact {"who": "ambulance"}
   OBS  get_help_contact {"number": "108", ...}
  ANSWER: This may be an emergency. Call 108 now.
```

# Step 5 · Structure multi-agent logic (if needed)

**Poster:** Orchestrate roles and coordination: planner, researcher and reporter agents, each with its own schema.

**What we did:** `sahaj/multi_agent.py` builds a **supervisor** with two **specialist agents**, each with its own prompt and tool set:

| Agent | Handles | Tools |
|---|---|---|
| Supervisor | Talks to the user; writes the final AgentReply | `ask_care_agent`, `ask_benefits_agent` |
| Care agent | Symptoms, doctors, appointments, emergencies | triage, slots, booking, help, saved items |
| Benefits agent | Reminders, schemes, health questions | reminder, scheme, retriever, saved items |

Turn it on with `MULTI_AGENT=1`. **Run:** `python -m steps.step5_multi_agent`.

For a service this small, one agent is enough. The multi-agent version shows how the design grows (for example a future ASHA-worker agent).

# Step 6 · Add memory and long-term context

**Poster:** Does it need to remember what happened earlier? Use conversational, summary or vector memory.

**What we did:** three kinds of memory.

- **Conversational (short-term):** a LangGraph checkpointer stored in SQLite keeps each conversation thread, so "tomorrow", "09:30" and "yes" are understood in context.
- **Summary:** `SummarizationMiddleware` condenses long chats (with Gemini or Ollama).
- **Long-term profile:** `ProfileStore` keeps each user's appointments, reminders and facts in a JSON file. A middleware adds a summary of it to the system prompt on every turn, so a **new** conversation still knows the user's booking.

**Run:** `python -m steps.step6_memory`. The booking made in conversation 1 is listed in conversation 2. For semantic recall, swap the profile store for Chroma, FAISS or Zep.

# Step 7 · Add voice (optional)

**Poster:** Text-to-speech so it can speak.

**What we did:** `sahaj/voice.py` uses **gTTS** to speak replies in Telugu, Hindi or English, and **SpeechRecognition** (free Google Web Speech) to turn the microphone recording in the UI into text. Both need internet. Offline options are Piper or Coqui for speech and Whisper for transcription.

**Run:** `python -m steps.step7_voice` (creates MP3 files in `outputs/`).

**HCI link:** voice is the main accessibility feature for users who cannot read.

# Step 8 · Deliver the output

**Poster:** Markdown to PDF for people, JSON for machines; make it both readable and parsable.

**What we did:** `sahaj/output.py` gives:

- **JSON:** `AgentReply.model_dump_json()` for the app and the API.
- **Markdown to PDF:** a printable A5 "PHC visit slip" (token, doctor, time, what to bring, reminders, 108) built with reportlab from long-term memory.

**Run:** `python -m steps.step8_output`. The PDF appears in `outputs/`.

# Step 9 · Wrap it in a UI or API (optional)

**Poster:** Build a front end or expose it via an API; this turns the agent into a product.

**Gradio UI:** `python app_gradio.py`, then open http://127.0.0.1:7860.

- **Left side:** the conversation, a text box, the microphone, and tap-able choices. The choices come from `AgentReply.choices`.
- **Right side:** language, user ID (long-term memory), the spoken reply, and three tabs: structured JSON, agent trace (tools used), and the PDF slip.

**FastAPI:** `uvicorn api:app --reload`, then open http://127.0.0.1:8000/docs.

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "I am 72, am I eligible for Ayushman?", "user_id": "u1"}'
```

Endpoints: `POST /chat`, `GET /profile/{user_id}`, `GET /slip/{user_id}` (PDF), `GET /health`.

Terminal version: `python cli.py`.

# Beta app (voice-first web app + AI agent)

The beta connects the SahajSwasthya web interface to the LangChain agent, and adds the tools used in the user study.

```bash
python beta_server.py
```

Open http://127.0.0.1:8000 in Chrome. The status badge in the researcher panel shows which model is connected (from `.env`: `ollama`, `gemini` or `offline`).

| Part | What it does |
|---|---|
| Patient app (left) | Picture tiles, mic (browser speech recognition), typed requests, spoken replies, read-back before saving, Back / Home / Repeat, Telugu / Hindi / English, bigger text |
| Study session tab | Enter participant code, pick task T1–T4 and mode (touch / voice), press Start; the task ends when the agent confirms. Saved to `data/usability_log.csv` |
| Agent trace tab | The tools the agent called for each request |
| SUS feedback tab | The 10 SUS items; score computed and saved to `data/sus_feedback.csv` |
| Router test tab | Runs the 24 labelled requests through the agent; saved to `data/router_eval.csv` |

Files: `beta_server.py` (FastAPI back end), `web/` (front end), `sahaj/eval_cases.py` (test requests).

# Testing

`python -m pytest -q` runs 16 tests without a key:

- tools and schema validation (red flags, confirmation rule, bad values rejected, retriever);
- the full booking conversation with short-term and long-term memory;
- emergency handling (two tools in one turn) and clarification with four choices;
- the supervisor routing to the right specialist;
- **any tool-calling LLM:** a scripted model sends real tool-call messages and a Telugu `AgentReply`, proving the agent works the same way with Gemini or Llama;
- the PDF slip and the `/chat` API.

To test the real LLM, set your Gemini key and try the router test cases from the project (`router_test_cases.csv`) in the Gradio UI. Record which tool the agent chose (the agent trace tab) and the time shown under the language box.

# Demo script (5 minutes)

1. `python app_gradio.py`, open the page, and point out the model name under the language box.
2. Type **My grandson has cough and cold since yesterday**. Open **Agent trace**: `triage_symptoms` picked the children's doctor.
3. Tap **Tomorrow**, then a time, then say **yes**. Show the token, the JSON tab and the PDF slip.
4. Switch the language to Telugu and type **నాకు 72 ఏళ్ళు, ఆయుష్మాన్ కార్డు వస్తుందా?** (needs Gemini or Ollama).
5. Type **My father has chest pain and cannot breathe**: two tools run and the agent tells the user to call 108.
6. Start a **New conversation** and type **show my appointments**: long-term memory still has the booking.

# Project files

| Path | Contents |
|---|---|
| `sahaj/` | `config` (1), `schemas` (2), `prompts` (3), `tools` and `agent` (4), `multi_agent` (5), `memory` (6), `voice` (7), `output` (8), `data` (demo PHC data), `offline_model` (no-key model) |
| `steps/` | `step1_role.py` to `step9_ui_api.py`, one demo per step |
| `app_gradio.py`, `api.py`, `cli.py` | Web UI, REST API and terminal chat (9) |
| `tests/` | 14 pytest tests |
| `requirements.txt`, `.env.example` | Dependencies and settings |

All PHC doctors, slots, contacts and scheme rules are demo data. The agent gives guidance, never a diagnosis.

# Troubleshooting

| Problem | Fix |
|---|---|
| `GOOGLE_API_KEY` errors or 404 model | Check the key in `.env`; pick a free model name listed in AI Studio for `GEMINI_MODEL` |
| `429` / quota | Free-tier rate limit: wait a minute, or switch to `LLM_PROVIDER=ollama` |
| Agent answers in English to Telugu | You are on the offline model; use Gemini or Ollama |
| No spoken reply | gTTS needs internet; untick "Speak replies" to continue |
| Mic gives "Could not hear that" | Allow the microphone in the browser, speak closer, or type |
| Reset everything | Delete the `data/` folder (conversations and profiles) |

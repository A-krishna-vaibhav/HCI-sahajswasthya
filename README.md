# SahajSwasthya

**A voice-first, LLM-routed health-service assistant for elderly and low-literacy rural users**

Human–Computer Interaction course project · University of Hyderabad
Ayyagari Krishna Vaibhav (22MCCE13) · Instructor: Dr Nagmani Molakatala
Seva First Innovation Challenge, Theme 03: Digital Health and Community Well-being

![tests](https://img.shields.io/badge/tests-16%20passed-brightgreen) ![python](https://img.shields.io/badge/python-3.10%2B-blue) ![langchain](https://img.shields.io/badge/LangChain-1.x-teal) ![license](https://img.shields.io/badge/license-MIT-lightgrey)

Many elderly people in rural Telangana and Andhra Pradesh cannot use text-heavy health apps. SahajSwasthya lets them **speak or tap a picture** in Telugu, Hindi or English to book a Primary Health Centre visit, set a medicine reminder, check Ayushman Bharat eligibility or get emergency help. A LangChain agent chooses among eight tools, replies in one short spoken sentence with at most four picture choices, and reads every booking back before saving it.

![Beta screens](docs/images/fig_app_screens.png)

## Highlights

- **Voice-first, text-free interface**: four picture tiles, a large microphone, every reply spoken; one question per screen, at most four choices.
- **LLM tool routing**: ReAct agent (`langchain.agents.create_agent`) with eight tools and Pydantic-validated input and output.
- **Safety in code, not in the prompt**: emergency signs are detected inside the triage tool; bookings and reminders save only after `confirmed=True`.
- **Runs locally and free**: Qwen3 through Ollama, Gemini free tier, or a built-in offline model that speaks the same tool-calling protocol.
- **Memory**: conversation checkpoints in SQLite plus a long-term user profile injected into the prompt.
- **Built-in usability testing**: a researcher panel logs task time, turns and errors, scores the SUS questionnaire and runs a 24-request router benchmark, all exported as CSV.

## Architecture

![Architecture](docs/images/fig_architecture.png)

| Tool | Purpose |
|---|---|
| `triage_symptoms` | Suggest a PHC department, or flag an emergency (108) |
| `find_slots` | Free appointment times for a department and day |
| `book_appointment` | Read back, then book and issue a token |
| `set_medicine_reminder` | Read back, then save a reminder |
| `check_scheme_eligibility` | Ayushman Bharat PM-JAY / Vay Vandana card (70+) |
| `get_help_contact` | Ambulance, ASHA worker or PHC phone number |
| `list_my_items` | The user's saved appointments and reminders |
| `search_health_info` | Facts on PHC hours, documents, vaccines |

## Quick start

```bash
git clone https://github.com/A-krishna-vaibhav/HCI-sahajswasthya.git
cd HCI-sahajswasthya
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # then choose a model, see below
python -m pytest -v                  # 16 tests
python beta_server.py                # open http://127.0.0.1:8000 in Chrome
```

### Choose a model (`.env`)

| Option | Settings |
|---|---|
| Ollama (local, private) | `LLM_PROVIDER=ollama` and `OLLAMA_MODEL=qwen3:8b` (or `qwen3:1.7b`), after `ollama pull qwen3:8b` |
| Gemini free tier | `LLM_PROVIDER=gemini`, `GOOGLE_API_KEY=...`, `GEMINI_MODEL=gemini-3.6-flash` |
| Offline rules | `LLM_PROVIDER=offline` (no key, no internet; replies in English) |

### Other entry points

| Command | What it runs |
|---|---|
| `python beta_server.py` | Beta web app with researcher panel (FastAPI) |
| `MULTI_AGENT=1 python beta_server.py` | Beta with a supervisor and two specialist agents |
| `python app_gradio.py` | Gradio UI with chat, microphone, JSON and trace tabs |
| `uvicorn api:app --reload` | Minimal REST API |
| `python cli.py` | Chat in the terminal |
| `python -m steps.step1_role` … `step9_ui_api` | One demo per agent-building step |

## Results (user study, n = 10)

| Measure | Touch | Voice |
|---|---|---|
| Tasks completed | 37 / 40 | 39 / 40 |
| Median time ÷ KLM expert prediction | 3.5× | 2.6× (Wilcoxon p = 0.002) |
| Errors per task | 1.38 | 0.75 |

- System Usability Scale: **77.0** (SD 13.7); 7 of 10 participants preferred voice.
- Router benchmark (24 requests in English, Telugu and Hindi): Qwen3 8B **22/24**, Qwen3 1.7B 19/24, keyword rules 19/24, offline rules 18/24.

![Router benchmark](docs/images/fig_router.png)

## Repository layout

```text
sahaj/                 agent package: config, schemas, prompts, tools, agent, memory,
                       multi_agent, voice, output, offline_model, data, eval_cases
steps/                 runnable demo for each of the nine agent-building steps
web/                   voice-first web app and researcher panel (HTML, CSS, JS)
beta_server.py         FastAPI back end for the beta
api.py, app_gradio.py, cli.py
tests/                 16 pytest tests
docs/                  project report, code execution documentation, agent build guide,
                       execution video (docs/media)
paper/                 term paper LaTeX source (Overleaf, XeLaTeX) and compiled PDF
presentation/          final presentation (PPTX and PDF)
```

## Documentation

- [Code Execution Documentation](docs/SahajSwasthya_Code_Execution_Documentation.pdf): installation, configuration and captured run outputs
- [Project Report](docs/SahajSwasthya_Project_Report.pdf): requirements, design, implementation, testing and results
- [Agent Build Guide](docs/AGENT_BUILD_GUIDE.md): the nine build steps explained with code
- [Term Paper](paper/SahajSwasthya_HCI_Term_Paper.pdf) and its [LaTeX source](paper/)
- [Final Presentation](presentation/SahajSwasthya_Final_Presentation.pdf)
- [Execution video](docs/media/SahajSwasthya_Execution_Demo.mp4)

## Note

PHC, doctor and scheme data in this repository are demonstration data. The assistant gives guidance, not diagnosis, and never prescribes medicine.

## License

MIT, see [LICENSE](LICENSE).

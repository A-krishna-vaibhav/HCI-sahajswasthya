"""STEP 9 (optional) - Wrap it in a UI.

Run:  python app_gradio.py      then open http://127.0.0.1:7860
Left: the patient chat (type, speak or tap a choice). Right: what the agent
did - structured JSON output, tool-call trace, spoken reply and PDF slip.
"""
from __future__ import annotations

import json
import uuid

import gradio as gr

from sahaj.agent import SahajAgent
from sahaj.output import make_slip_pdf
from sahaj.voice import speak, transcribe

AGENT = SahajAgent()
LANGS = {"English": "en", "తెలుగు (Telugu)": "te", "हिन्दी (Hindi)": "hi"}
EXAMPLES = [
    "My grandson has cough and cold since yesterday",
    "Remind me to take my BP tablet morning and night after food",
    "Am I eligible for Ayushman Bharat? I am 72",
    "What documents should I bring to the PHC?",
    "నాకు జ్వరం వచ్చింది, డాక్టర్‌ని చూడాలి",
]


def respond(text, history, lang_label, user_id, thread_id, voice_on):
    text = (text or "").strip()
    if not text:
        return history, gr.update(), "", "", None, gr.update(choices=[], value=None, visible=False), ""
    lang = LANGS[lang_label]
    out = AGENT.ask(text, user_id=user_id, thread_id=thread_id, language=lang)
    r = out["reply"]
    history = history + [{"role": "user", "content": text}, {"role": "assistant", "content": r.say}]
    audio = speak(r.say, r.language) if voice_on else None
    choices = [c.label for c in r.choices]
    status = f"Model: {out['provider']}  ·  {out['latency_ms']} ms  ·  intent: {r.intent}  ·  status: {r.status}"
    return (history, "", r.model_dump_json(indent=2), json.dumps(out["trace"], indent=2, ensure_ascii=False),
            audio, gr.update(choices=choices, value=None, visible=bool(choices)), status)


def from_mic(audio_path, history, lang_label, user_id, thread_id, voice_on):
    text = transcribe(audio_path, LANGS[lang_label]) if audio_path else None
    if not text:
        return history, "", "", "", None, gr.update(), "Could not hear that. Please type instead."
    return respond(text, history, lang_label, user_id, thread_id, voice_on)


def from_choice(label, history, lang_label, user_id, thread_id, voice_on):
    if not label:
        return history, "", gr.update(), gr.update(), None, gr.update(), gr.update()
    return respond(label, history, lang_label, user_id, thread_id, voice_on)


def new_chat():
    return [], f"thread-{uuid.uuid4().hex[:6]}", "", "", None, gr.update(choices=[], visible=False), ""


with gr.Blocks(title="SahajSwasthya Agent") as demo:
    gr.Markdown("## SahajSwasthya · LangChain health-service agent\n"
                "Voice-first assistant for elderly and low-literacy users. Type, speak, or tap a choice.")
    thread = gr.State(f"thread-{uuid.uuid4().hex[:6]}")
    with gr.Row():
        with gr.Column(scale=3):
            chat = gr.Chatbot(height=430, label="Conversation")
            choice = gr.Radio(label="Tap a choice", choices=[], visible=False)
            with gr.Row():
                box = gr.Textbox(placeholder="Type your request…", show_label=False, scale=4)
                send = gr.Button("Send", variant="primary", scale=1)
            mic = gr.Audio(sources=["microphone"], type="filepath", label="Or speak")
            gr.Examples(EXAMPLES, inputs=box)
        with gr.Column(scale=2):
            with gr.Row():
                lang = gr.Dropdown(list(LANGS), value="English", label="Language")
                user = gr.Textbox(value="demo-user", label="User ID (long-term memory)")
            voice = gr.Checkbox(value=True, label="Speak replies (gTTS)")
            status = gr.Markdown()
            audio_out = gr.Audio(label="Spoken reply", autoplay=True)
            with gr.Tab("Structured output (JSON)"):
                js = gr.Code(language="json", label="AgentReply")
            with gr.Tab("Agent trace (tools used)"):
                tr = gr.Code(language="json", label="Tool calls and results")
            with gr.Tab("PDF slip"):
                slip_btn = gr.Button("Make PDF visit slip")
                slip = gr.File(label="Download")
            reset = gr.Button("New conversation")

    ins = [chat, lang, user, thread, voice]
    outs = [chat, box, js, tr, audio_out, choice, status]
    send.click(respond, [box] + ins, outs)
    box.submit(respond, [box] + ins, outs)
    mic.stop_recording(from_mic, [mic] + ins, outs)
    choice.input(from_choice, [choice] + ins, outs)
    slip_btn.click(lambda u: make_slip_pdf(u), user, slip)
    reset.click(new_chat, None, [chat, thread, js, tr, audio_out, choice, status])

if __name__ == "__main__":
    demo.launch()

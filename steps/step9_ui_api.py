"""STEP 9 - UI and API.   python -m steps.step9_ui_api"""
print("""Two ways to turn the agent into a product:

  1) Web UI (Gradio):   python app_gradio.py
     -> open http://127.0.0.1:7860   chat, mic, tap-choices, JSON, trace, PDF slip

  2) REST API (FastAPI): uvicorn api:app --reload
     -> open http://127.0.0.1:8000/docs
     curl -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" \\
          -d '{"message": "Am I eligible for Ayushman Bharat? I am 72", "user_id": "u1"}'
""")

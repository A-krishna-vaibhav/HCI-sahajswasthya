"""STEP 7 - Voice (text-to-speech and speech-to-text).   python -m steps.step7_voice"""
from sahaj.voice import speak

for lang, text in [("en", "Your appointment is booked. Token A 14."),
                   ("te", "మీ అపాయింట్‌మెంట్ బుక్ అయింది. టోకెన్ ఎ పద్నాలుగు."),
                   ("hi", "आपका अपॉइंटमेंट बुक हो गया है।")]:
    path = speak(text, lang)
    print(f"{lang}: {path or 'TTS unavailable (needs internet and gTTS)'}")
print("Speech-to-text: record in the Gradio app (step 9); sahaj.voice.transcribe() turns it into text.")

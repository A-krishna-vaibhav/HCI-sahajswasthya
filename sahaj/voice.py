"""STEP 7 (optional) - Add voice.

Free options, both need internet:
  * Text-to-speech: gTTS (Google Translate voices; Telugu, Hindi, English)
  * Speech-to-text: SpeechRecognition's free Google Web Speech endpoint
Offline alternatives: Coqui TTS / Piper for speech, Whisper for transcription.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from .config import OUTPUT_DIR

GTTS_LANG = {"te": "te", "hi": "hi", "en": "en"}
STT_LANG = {"te": "te-IN", "hi": "hi-IN", "en": "en-IN"}


def speak(text: str, language: str = "en") -> str | None:
    """Turn the agent's reply into an MP3. Returns the file path, or None if unavailable."""
    try:
        from gtts import gTTS
    except ImportError:
        return None
    path = OUTPUT_DIR / f"reply_{uuid.uuid4().hex[:8]}.mp3"
    try:
        gTTS(text=text, lang=GTTS_LANG.get(language, "en"), slow=False).save(str(path))
        return str(path)
    except Exception:  # no internet, blocked, etc.
        return None


def transcribe(audio_path: str | Path, language: str = "en") -> str | None:
    """Turn a recorded WAV/FLAC file into text. Returns None if it could not."""
    try:
        import speech_recognition as sr
    except ImportError:
        return None
    r = sr.Recognizer()
    try:
        with sr.AudioFile(str(audio_path)) as src:
            audio = r.record(src)
        return r.recognize_google(audio, language=STT_LANG.get(language, "en-IN"))
    except Exception:
        return None

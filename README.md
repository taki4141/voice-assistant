# FRIDAY Voice Assistant

A simple, Windows-friendly, local voice assistant inspired by FRIDAY from Iron Man (name only).

## Features
- Wake word: "friday"
- Commands: "open youtube", "open google", "what time is it", "what can you do", "friday turn off", "friday turn on", "exit"
- TRUE OFF mode: when off, ignores everything except "friday turn on"
- Calibrates microphone once at startup
- Offline TTS using `pyttsx3` with a preferred female voice when available
- Logs to terminal and speaks responses
- Modern animated desktop UI
- Local LLM responses via Ollama (free, offline)

## Setup (Windows)
1) Install Python 3.11+.
2) Create and activate a virtual environment:
   - `python -m venv .venv`
   - PowerShell:
     ```
     .\.venv\Scripts\Activate.ps1
     ```
   - Cmd:
     ```
     .venv\Scripts\activate
     ```
3) Install dependencies:
   - `pip install -r requirements.txt`

## Run
- `python main.py`

## Optional: Local LLM (free)
1) Install Ollama from the official site.
2) Pull a model (example):
   - `ollama pull gemma3:4b`
3) Run FRIDAY. If a command doesn't match, it will use the local model.

You can change the model with:
- `set FRIDAY_OLLAMA_MODEL=gemma3:4b` (Cmd)
- `$env:FRIDAY_OLLAMA_MODEL="gemma3:4b"` (PowerShell)

## Troubleshooting
- **PyAudio install fails**:
  - Install pipwin: `pip install pipwin`
  - Then: `pipwin install pyaudio`
- **Microphone not detected**:
  - Check Windows Settings -> Privacy & Security -> Microphone permissions.
- **No speech recognized**:
  - Move to a quieter room and rerun to recalibrate.

## Notes
- Speech recognition uses the default Google recognizer in `speech_recognition`.
- The assistant only responds to commands containing the wake word "friday".

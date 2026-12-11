# Ada — Lagos Clinic Line
# Twilio Voice AI Hackathon (Track 1: The Voice AI Agent) — Devpost: https://twilio.devpost.com/

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# --- Twilio credentials (all optional for local demo; required for live calls) ---
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")  # e.g. +15551234567

# Public base URL of this server (ngrok / Render / etc.), e.g. https://abc123.ngrok.io
# Twilio must be able to reach it. Leave blank for local-only demo.
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")

# --- Optional LLM (free-form understanding). Without a key, Ada uses the
# built-in rule-based brain, which fully works offline. ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# --- Voice settings ---
# Voice used by Twilio <Say> in trial/Gather mode. Polly voices sound natural.
SAY_VOICE = os.getenv("SAY_VOICE", "Polly.Amy")
SAY_LANGUAGE = os.getenv("SAY_LANGUAGE", "en-GB")
# Voice used by Conversation Relay (Google / ElevenLabs / Amazon Polly).
RELAY_TTS_PROVIDER = os.getenv("RELAY_TTS_PROVIDER", "Google")
RELAY_VOICE = os.getenv("RELAY_VOICE", "en-GB-Neural2-A")
RELAY_TRANSCRIBE_PROVIDER = os.getenv("RELAY_TRANSCRIBE_PROVIDER", "Google")

# --- Server ---
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "5000"))
RELAY_WS_PORT = int(os.getenv("RELAY_WS_PORT", "8081"))  # Conversation Relay WS
DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "bookings.db"))
DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

# --- Clinic identity ---
CLINIC_NAME = "Ikeja Community Clinic"
AGENT_NAME = "Ada"

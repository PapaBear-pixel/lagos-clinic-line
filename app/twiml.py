"""TwiML builders.

Two live-call paths, both genuine Twilio voice:
1. Gather mode (DEFAULT — works on a free Twilio trial). Twilio's built-in
   speech recognition transcribes the caller; the server brain replies with
   <Say>. No Conversation Relay, no paid add-on needed.
2. Conversation Relay mode (upgraded account / $25 promo code). Twilio
   handles STT + TTS + turn-taking and streams text transcripts to our
   WebSocket server (see relay.py).
"""

from twilio.twiml.voice_response import VoiceResponse, Gather, Connect

from . import clinic
from .config import (PUBLIC_BASE_URL, RELAY_TRANSCRIBE_PROVIDER,
                     RELAY_TTS_PROVIDER, RELAY_VOICE, RELAY_WS_PORT,
                     SAY_LANGUAGE, SAY_VOICE)


def _say(resp: VoiceResponse, text: str):
    resp.say(text, voice=SAY_VOICE, language=SAY_LANGUAGE)


def gather_response(text: str, action_url: str) -> str:
    """Say `text`, then listen again. The loop drives the whole call."""
    resp = VoiceResponse()
    gather = Gather(input="speech dtmf", action=action_url, method="POST",
                    speech_timeout="auto", timeout=8, num_digits=1,
                    language="en-GB", hints="book appointment, cancel, hours, "
                    "Okafor, Balogun, Eze, yes, no")
    gather.say(text, voice=SAY_VOICE, language=SAY_LANGUAGE)
    resp.append(gather)
    # If the caller says nothing, prompt once more, then say goodbye.
    _say(resp, "Sorry, I didn't hear anything. Please call back any time "
               "between 8 in the morning and 6 in the evening. Goodbye.")
    resp.hangup()
    return str(resp)


def welcome_response(action_url: str) -> str:
    return gather_response(clinic.GREETING, action_url)


def conversation_relay_response() -> str:
    """TwiML for the Conversation Relay path. Requires PUBLIC_BASE_URL
    (wss) and an upgraded Twilio account — Relay is not on trial accounts."""
    if not PUBLIC_BASE_URL:
        raise ValueError(
            "PUBLIC_BASE_URL is not set — Conversation Relay needs a public "
            "wss:// URL. Use the Gather mode (/voice) on a trial account instead.")
    ws_url = (PUBLIC_BASE_URL.replace("https://", "wss://")
              .replace("http://", "ws://")
              + f":{RELAY_WS_PORT}/relay")
    resp = VoiceResponse()
    connect = Connect()
    connect.conversation_relay(
        url=ws_url,
        welcome_greeting=clinic.GREETING,
        voice=RELAY_VOICE,
        tts_provider=RELAY_TTS_PROVIDER,
        transcription_provider=RELAY_TRANSCRIBE_PROVIDER,
        interruptible=True,
    )
    resp.append(connect)
    return str(resp)
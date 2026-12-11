"""Ada — Lagos Clinic Line. Flask server.

Twilio voice webhooks:
  POST /voice                 -> greeting (Gather mode, trial-friendly)
  POST /gather                -> one conversation turn (speech -> reply)
  POST /voice-relay           -> Conversation Relay TwiML (upgraded acct)
  POST /voice-media-stream    -> Media Streams TwiML (wss audio stream)

Judge / demo endpoints (no phone needed):
  GET  /                     -> status + links
  GET  /health               -> {"status": "ok"}
  GET  /demo                 -> browser call simulator (mic + text)
  POST /api/chat             -> {"phone","message"} -> {"reply"} (brain API)
  GET  /api/bookings?phone=  -> bookings for a number (demo dashboard)
  POST /api/call             -> {"to": "+234..."} places an OUTBOUND call
                                (judges: use this hosted trigger; needs
                                Twilio creds + a verified/outbound number)
  GET  /api/slots?doctor=&date=YYYY-MM-DD -> free slots

Run:  python -m app.server        (or ./run.sh)
Then expose with ngrok and point the Twilio number's Voice webhook at
https://<public-url>/voice  (HTTP POST).
"""

import os
from datetime import date

from flask import Flask, jsonify, request, send_from_directory

from . import clinic
from .brain import Brain
from .config import (BASE_DIR, CLINIC_NAME, DATABASE_PATH, DEBUG, HOST, PORT,
                     PUBLIC_BASE_URL, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN,
                     TWILIO_PHONE_NUMBER)
from .relay import start_in_background
from .sms import booking_confirmation
from .store import BookingStore
from .twiml import conversation_relay_response, gather_response, welcome_response

app = Flask(__name__)
store = BookingStore(DATABASE_PATH)
_sessions: dict[str, Brain] = {}  # CallSid -> Brain (one per live call)


def _brain_for_call(call_sid: str, phone: str) -> Brain:
    brain = _sessions.get(call_sid)
    if brain is None:
        brain = Brain(store, phone=phone)
        _sessions[call_sid] = brain
    return brain


def _action_url() -> str:
    base = PUBLIC_BASE_URL or request.host_url.rstrip("/")
    return f"{base}/gather"


# ---------------------------------------------------------------- voice
@app.post("/voice")
def voice():
    """Incoming call: greet and start listening (Gather mode)."""
    return welcome_response(_action_url()), 200, {"Content-Type": "text/xml"}


@app.post("/gather")
def gather():
    """One turn: Twilio posts SpeechResult; we reply with <Say> + <Gather>."""
    call_sid = request.form.get("CallSid", "")
    phone = request.form.get("From", "")
    speech = request.form.get("SpeechResult", "")
    digit = request.form.get("Digits", "")
    brain = _brain_for_call(call_sid, phone)

    if digit == "0":
        from twilio.twiml.voice_response import VoiceResponse
        resp = VoiceResponse()
        resp.say("Transferring you to the front desk. Please hold.",
                 voice="Polly.Amy", language="en-GB")
        resp.dial("+2348000000000")  # clinic front desk (replace in .env)
        return str(resp), 200, {"Content-Type": "text/xml"}

    reply = brain.reply(speech)
    if "Your booking reference is" in reply and phone:
        bookings = store.list_for_phone(phone)
        if bookings:
            booking_confirmation(phone, bookings[-1])
    if "Goodbye" in reply and "Thank you for calling" in reply:
        from twilio.twiml.voice_response import VoiceResponse
        resp = VoiceResponse()
        resp.say(reply, voice="Polly.Amy", language="en-GB")
        resp.hangup()
        _sessions.pop(call_sid, None)
        return str(resp), 200, {"Content-Type": "text/xml"}
    return gather_response(reply, _action_url()), 200, {"Content-Type": "text/xml"}


@app.post("/voice-relay")
def voice_relay():
    """Incoming call via Conversation Relay (upgraded Twilio account)."""
    try:
        return conversation_relay_response(), 200, {"Content-Type": "text/xml"}
    except ValueError as exc:
        from twilio.twiml.voice_response import VoiceResponse
        resp = VoiceResponse()
        resp.say(str(exc), voice="Polly.Amy", language="en-GB")
        return str(resp), 200, {"Content-Type": "text/xml"}


@app.post("/voice-media-stream")
def voice_media_stream():
    """Incoming call via Media Streams (raw audio over wss)."""
    from twilio.twiml.voice_response import VoiceResponse, Connect, Stream
    if not PUBLIC_BASE_URL:
        resp = VoiceResponse()
        resp.say("Media Streams needs a public secure URL. Please use the "
                 "standard voice webhook instead.", voice="Polly.Amy",
                 language="en-GB")
        return str(resp), 200, {"Content-Type": "text/xml"}
    ws_url = (PUBLIC_BASE_URL.replace("https://", "wss://")
              .replace("http://", "ws://") + ":8081/media-stream")
    resp = VoiceResponse()
    resp.say("Hello, thank you for calling Ikeja Community Clinic. "
             "You are connected on our media stream line.", voice="Polly.Amy",
             language="en-GB")
    connect = Connect()
    connect.stream(url=ws_url)
    resp.append(connect)
    return str(resp), 200, {"Content-Type": "text/xml"}


# ---------------------------------------------------------------- demo/api
@app.get("/")
def index():
    return jsonify({
        "project": "Ada — Lagos Clinic Line",
        "hackathon": "Twilio Voice AI Hackathon, Track 1",
        "clinic": clinic.CLINIC_NAME,
        "voice_webhook": "/voice (POST, Gather mode — trial-friendly)",
        "relay_webhook": "/voice-relay (POST, Conversation Relay)",
        "demo": "/demo",
        "health": "/health",
        "twilio_configured": bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN),
        "twilio_number": TWILIO_PHONE_NUMBER or None,
        "public_url": PUBLIC_BASE_URL or None,
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/demo")
def demo():
    return send_from_directory(BASE_DIR / "demo", "index.html")


@app.post("/api/chat")
def api_chat():
    """Browser demo / test harness: talk to Ada without a phone."""
    data = request.get_json(force=True, silent=True) or {}
    phone = (data.get("phone") or "+2348000000000").strip()
    message = (data.get("message") or "").strip()
    key = f"demo:{phone}"
    brain = _sessions.get(key) or Brain(store, phone=phone)
    _sessions[key] = brain
    if message.lower() in ("reset", "new call"):
        _sessions[key] = Brain(store, phone=phone)
        return jsonify({"reply": clinic.GREETING})
    reply = brain.reply(message)
    if "Your booking reference is" in reply:
        bookings = store.list_for_phone(phone)
        if bookings:
            booking_confirmation(phone, bookings[-1])
    return jsonify({"reply": reply})


@app.get("/api/bookings")
def api_bookings():
    phone = request.args.get("phone", "+2348000000000")
    return jsonify(store.list_for_phone(phone))


@app.get("/api/slots")
def api_slots():
    doctor_id = request.args.get("doctor", "okafor")
    day_str = request.args.get("date", "")
    try:
        day = date.fromisoformat(day_str) if day_str else date.today()
    except ValueError:
        return jsonify({"error": "date must be YYYY-MM-DD"}), 400
    slots = store.free_slots(doctor_id, day)
    return jsonify({"doctor": doctor_id, "date": day.isoformat(),
                    "free_slots": [s.strftime("%H:%M") for s in slots]})


@app.post("/api/call")
def api_call():
    """Hosted outbound-call trigger for judges (Devpost requirement #5).

    POST {"to": "+2348012345678"} — Ada calls that number and runs the
    Gather-mode conversation. Requires Twilio creds + a Twilio number.
    On a trial account the `to` number must be verified in Twilio Console.
    """
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER):
        return jsonify({"error": "Twilio is not configured on this server. "
                        "Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and "
                        "TWILIO_PHONE_NUMBER in .env, then retry."}), 503
    data = request.get_json(force=True, silent=True) or {}
    to_number = (data.get("to") or "").strip()
    if not to_number.startswith("+"):
        return jsonify({"error": "Provide 'to' as an E.164 number, e.g. +2348012345678."}), 400
    base = PUBLIC_BASE_URL or request.host_url.rstrip("/")
    try:
        from twilio.rest import Client
        call = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN).calls.create(
            to=to_number, from_=TWILIO_PHONE_NUMBER, url=f"{base}/voice")
        return jsonify({"status": "calling", "call_sid": call.sid, "to": to_number})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


def main():
    start_in_background()  # Conversation Relay + Media Streams WS server
    print(f"Ada — {CLINIC_NAME} — listening on http://{HOST}:{PORT}")
    print(f"  Voice webhook (Gather, trial-friendly): POST /voice")
    print(f"  Conversation Relay webhook:             POST /voice-relay")
    print(f"  Browser demo:                            http://{HOST}:{PORT}/demo")
    print(f"  Twilio configured: {bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN)}")
    app.run(host=HOST, port=PORT, debug=DEBUG)


if __name__ == "__main__":
    main()

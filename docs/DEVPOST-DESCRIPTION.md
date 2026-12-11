# Devpost description — paste into the submission form

## Title
Ada — Lagos Clinic Line: a voice AI receptionist that books clinic appointments over the phone

## Track
Track 1: The Voice AI Agent

## What it does
Ada is a voice AI receptionist for a small clinic in Lagos, Nigeria (demo clinic: Ikeja Community Clinic). A patient dials the clinic's Twilio number and Ada:

- books an appointment — doctor, day and 30-minute slot — reading it back for confirmation before saving it, and sends an SMS confirmation;
- checks and cancels existing bookings by the caller's phone number;
- answers questions about opening hours, location, doctors and prices in naira;
- recognises emergencies (chest pain, can't breathe, heavy bleeding) and escalates immediately — go to a general hospital or call 112 — instead of booking a routine slot;
- hands off to a human receptionist on request, or when the caller presses 0.

## Who it is for
Small clinics in Lagos (and anywhere) that miss calls, lose patients to full voicemail boxes, and can't staff a 24/7 front desk. Patients get answers and a confirmed booking at any hour, in plain spoken language, with no app to install and no data needed — just a phone call.

## How it uses Twilio
- **Voice + `<Gather input="speech">`** (trial-friendly path): Twilio transcribes the caller and speaks Ada's replies; the Flask server drives the conversation turn by turn.
- **Conversation Relay** (upgraded path): Twilio handles STT, TTS and turn-taking and streams text transcripts to our WebSocket server, which runs the same booking brain.
- **Media Streams** endpoint included for the low-level audio path.
- **SMS (Twilio REST API)** sends the booking confirmation to the caller's phone.
- **Outbound calls:** judges can trigger Ada to call a number they provide via the hosted `POST /api/call` endpoint, or dial the Twilio number directly.

## How it was built
Python (Flask + Twilio helper library + websockets), SQLite bookings, a rule-based conversation brain with date/time understanding ("tomorrow", "Saturday", "10am", "2:30pm") and a multi-turn booking state machine, plus an optional OpenAI fallback for free-form questions (bookings are always executed by code, never by the model). A browser demo at `/demo` runs the same brain with no phone needed. Tests: 12 unit tests covering parsing, the booking flow, double-booking protection and emergency escalation.

## Links
- Code: [GitHub repo URL — Peter to add]
- Demo video: [YouTube URL — Peter to add]
- Live number / call trigger: [Twilio number + hosted URL — Peter to add]

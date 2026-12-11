# Ada — Lagos Clinic Line: Architecture

*(Optional Devpost submission item #6 — architecture write-up.)*

## The call, end to end

```
Caller (any phone)
   │  PSTN / mobile call
   ▼
Twilio phone number (+1 / trial number)
   │  Voice webhook: POST /voice          (Gather mode, trial)
   │  or POST /voice-relay                (Conversation Relay, upgraded)
   │  or POST /voice-media-stream         (Media Streams, low-level)
   ▼
Flask server (app/server.py)  ── port 5000
   │
   ├─▶ TwiML builder (app/twiml.py)
   │     Gather mode: <Gather input="speech dtmf"> — Twilio does STT,
   │     posts SpeechResult to POST /gather; server replies <Say> + next
   │     <Gather>. One HTTP round-trip per turn; no streaming needed, which
   │     is why this mode works on a free Twilio trial.
   │
   ├─▶ Conversation brain (app/brain.py) — one Brain object per CallSid
   │     (in-memory session dict), shared by all three voice paths and by
   │     the browser demo (POST /api/chat). Steps:
   │       1. Safety: red-flag symptoms → emergency escalation, no booking.
   │       2. Booking state machine: doctor → date → time → name → confirm.
   │          Each turn fills the next missing field; unknown input re-asks
   │          that one question instead of restarting.
   │       3. Intents: book / cancel / my bookings / hours / location /
   │          prices / doctors / human handoff / goodbye.
   │       4. Free-form fallback: OpenAI chat completions with clinic facts
   │          as context (only if OPENAI_API_KEY set); otherwise a helpful
   │          guided fallback. The LLM never writes bookings — the code does.
   │
   ├─▶ Booking store (app/store.py) — SQLite, stdlib only
   │     bookings(phone, patient_name, doctor_id, date, time, status).
   │     Slot conflicts checked at read-back and again at insert.
   │
   └─▶ SMS (app/sms.py) — Twilio REST API sends a confirmation text on a
         completed booking; silent no-op when Twilio is not configured.
```

## Conversation Relay path (upgraded account)

```
Twilio ──wss://host:8081/relay──▶ app/relay.py (websockets, asyncio thread)
   Twilio handles STT + TTS + turn-taking and sends JSON events:
     setup → server creates Brain for the call
     prompt (voicePrompt transcript) → brain.reply() → {"type":"text", ...}
     interrupt → caller barged in; Twilio stops TTS
     dtmf "0" → human handoff message
   Same Brain, same store, same SMS as Gather mode — one brain, three voices.
```

## Media Streams path (low-level)

```
Twilio ──wss://host:8081/media-stream──▶ app/relay.py media_stream_handler
   Twilio streams mulaw audio frames (connected/start/media/stop).
   This endpoint accepts and logs the stream. Transcribing it needs a
   STT provider (Deepgram/OpenAI Realtime) plugged into the `media`
   branch — deliberately not faked: the Gather and Relay paths are the
   complete speech paths, and this one is documented as the extension point.
```

## Browser demo (no phone)

```
Browser (demo/index.html) ──fetch POST /api/chat──▶ same Brain
   Mic via Web Speech API, voice via speechSynthesis; transcript bubbles
   + live booking list (GET /api/bookings). Lets judges test the whole
   conversation with zero setup, and lets Peter record the demo video's
   screen portion if a live call is not ready yet.
```

## Data flow & state

- Per-call state: in-memory `Brain` (pending booking fields). Restarts are
  safe — the durable record is the SQLite booking row.
- Bookings are keyed by caller phone (`From`), so "do I have any bookings?"
  and cancellation work without asking for a reference number (one booking
  cancels directly; several → asks for the reference).
- No personal data leaves the server except the SMS confirmation to the
  caller's own number. No call audio is recorded or stored by this app.
- Clinic data (doctors, hours, prices) is static fictional demo data in
  `app/clinic.py` — swap it for a real clinic's data without touching the
  brain.

## Deployment

- Local: `./run.sh` (venv + Flask on :5000, WS on :8081).
- Public (for Twilio webhooks): `ngrok http 5000` for development; for the
  Relay path both ports must share one public host — use ngrok with a
  multi-tunnel config, or deploy to Render / Railway / Fly.io (one host,
  map the WS port). Set `PUBLIC_BASE_URL` to the public host.
- Dependencies: Flask, Twilio helper library, websockets, python-dotenv.
  No database server; SQLite file under `data/`.

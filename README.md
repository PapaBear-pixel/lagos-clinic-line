# Ada — Lagos Clinic Line 📞

**Twilio Voice AI Hackathon — Track 1: The Voice AI Agent**
Devpost: https://twilio.devpost.com/ · Deadline: **25 Jan 2027, 5:00 PM PT (26 Jan 2027, 02:00 WAT)** · Prizes: $30,000 total (Track 1: 1st $7,500, 2nd $3,000)

Ada is a voice AI receptionist for a small Lagos clinic (fictional **Ikeja Community Clinic**). A caller dials in and Ada:

- 📅 **Books appointments** — picks a doctor, day and 30-minute slot, confirms by reading it back, stores it, and sends an **SMS confirmation** via Twilio.
- 🔎 **Checks and cancels bookings** by the caller's phone number.
- 🕗 **Answers real questions** — opening hours, location, doctors, prices in naira.
- 🚨 **Triages emergencies** — chest pain, can't breathe, heavy bleeding etc. are escalated immediately (go to a general hospital / call **112**), never booked as routine.
- 🧑 **Hands off to a human** — "speak to a human" / pressing `0` transfers to the front desk.

## Why this fits the hackathon

| Judging criterion | How Ada meets it |
|---|---|
| **Technical implementation** | Real Twilio voice: `<Gather input="speech">` on trial accounts, Conversation Relay WebSocket on upgraded accounts, Media Streams endpoint, SQLite bookings, SMS via Twilio REST API, optional OpenAI LLM fallback. |
| **Design** | Natural turn-taking, read-back confirmation before booking, graceful "I didn't catch that" recovery, barge-in/interrupt handling on Relay. |
| **Potential impact** | Small clinics in Lagos miss calls and lose patients; a receptionist that answers 24/7, books, and texts confirmations is immediately useful. |
| **Innovation** | Not a generic support bot: a working booking system with real state, slot conflicts, per-number lookup, emergency triage, and a naira-priced clinic. |
| **Presentation** | Demo video shows a live call in the first 15 seconds (script in `docs/VIDEO-SCRIPT.md`). |

## Try it now — no phone, no account

```bash
./run.sh            # or: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
                    #      && .venv/bin/python -m app.server
```

Then open **http://localhost:5000/demo** — type or speak (🎙️, Chrome/Edge) and Ada answers out loud. Or run a scripted call in the terminal:

```bash
.venv/bin/python scripts/simulate_call.py          # scripted call transcript
.venv/bin/python scripts/simulate_call.py --live   # interactive: you type as the caller
```

Run the tests:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Make a real phone call (Twilio)

**Free trial, no credit card** — sign up at https://console.twilio.com, get a trial number. Important trial limits:

- **Conversation Relay is NOT available on trial accounts.** The hackathon offers a **$25 promo code** — request it **before 22 Jan 2027** (first come, first served), then upgrade. Until then, use the **Gather mode below, which fully works on a trial**.
- Trial accounts can only call **verified numbers** — verify your own phone number in the Twilio Console first.

### Option A — Gather mode (works on a free trial) ✅ recommended first

1. Start the server and expose it publicly (Twilio must reach it):
   ```bash
   ./run.sh
   ngrok http 5000        # note the https URL, e.g. https://abc123.ngrok.io
   ```
2. In `.env`, set `PUBLIC_BASE_URL=https://abc123.ngrok.io` (no trailing slash) and your Twilio SID/token/number. Restart.
3. In Twilio Console → your phone number → Voice → **Webhook `https://abc123.ngrok.io/voice`, HTTP POST**.
4. Call the Twilio number from your verified phone. Ada answers, listens, and books.

### Option B — Conversation Relay (upgraded account + promo code)

1. Same as above, plus upgrade the account with the $25 promo code.
2. Point the number's Voice webhook at `https://<public-url>/voice-relay` (HTTP POST).
3. Expose the Relay WebSocket too: `ngrok http 8081` won't work with the same URL — use one tunnel that serves both, e.g. run ngrok with a config that forwards `5000` and `8081` on the same domain, or deploy to Render/Railway/Fly.io where both ports share one host. `PUBLIC_BASE_URL` must be the public host; the Relay WS URL is derived from it (`wss://<host>:8081/relay` — on hosted platforms, map the WS port accordingly; see `ARCHITECTURE.md`).
4. Call the number. Twilio handles STT/TTS/turn-taking; Ada's brain answers over the WebSocket.

### Option C — Media Streams

Point the webhook at `/voice-media-stream`. The server accepts the audio stream (`wss://<host>:8081/media-stream`) and logs it. Full speech recognition on this path needs a STT provider key (Deepgram/OpenAI Realtime) — it is included as the low-level path; use Option A or B for a complete spoken conversation.

### Let a judge trigger a call (Devpost requirement)

With Twilio configured, anyone can trigger an outbound call without logging in:

```bash
curl -X POST https://<public-url>/api/call \
  -H 'Content-Type: application/json' -d '{"to": "+2348012345678"}'
```

Ada calls that number and runs the conversation. (Trial accounts: the `to` number must be verified.)

## How it works

```
Caller ──phone──▶ Twilio number ──POST /voice──▶ Flask server
   ▲                 │  <Gather input="speech">  │  Brain (app/brain.py)
   │                 │  <Say> reply              │   ├─ intents + booking state machine
   │                 └──────────────────────────▶│   ├─ SQLite store (app/store.py)
   │                                              │   └─ optional OpenAI fallback
   └──────── SMS confirmation (Twilio REST) ◀─────┘
Conversation Relay: Twilio ──wss──▶ app/relay.py (/relay) ──▶ same Brain
```

- **`app/brain.py`** — intent parsing, date/time parsing ("tomorrow", "Saturday", "10am", "2:30pm"), multi-turn booking state machine, emergency triage. Works fully offline; if `OPENAI_API_KEY` is set, unclassified utterances go to the LLM with clinic facts as context (bookings are always executed by code, never by the model).
- **`app/store.py`** — SQLite bookings (stdlib only), slot conflict checks.
- **`app/twiml.py`** — TwiML for Gather and Conversation Relay modes.
- **`app/relay.py`** — WebSocket server for Conversation Relay (`setup`/`prompt`/`interrupt`/`dtmf`) and Media Streams.
- **`app/server.py`** — Flask app: voice webhooks + `/demo`, `/api/chat`, `/api/bookings`, `/api/slots`, `/api/call`.
- **`demo/index.html`** — browser call simulator (Web Speech API mic + speech synthesis).

See `ARCHITECTURE.md` for the full write-up (also the optional Devpost architecture submission).

## Configuration

Copy `.env.example` to `.env`. All fields optional for the local demo; Twilio fields required only for live calls. Never commit `.env`.

| Variable | Needed for |
|---|---|
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` | Live calls + SMS + outbound-call trigger |
| `PUBLIC_BASE_URL` | Live calls (Twilio must reach the server) |
| `OPENAI_API_KEY` (optional) | Free-form LLM fallback |
| `PORT` (default 5000), `RELAY_WS_PORT` (default 8081) | Server ports |

## Project layout

```
twilio/
├── README.md  SUBMISSION-CHECKLIST.md  ARCHITECTURE.md  LICENSE (MIT)
├── requirements.txt  .env.example  run.sh
├── app/            # server, brain, store, twiml, relay, sms, config
├── demo/           # browser call simulator (served at /demo)
├── scripts/        # simulate_call.py — scripted/interactive call demo
├── tests/          # unittest: parsing, booking flow, safety, store
└── docs/           # VIDEO-SCRIPT.md, DEVPOST-DESCRIPTION.md
```

## Status & gaps (honest)

- ✅ Working locally: full booking conversation, tests passing, browser demo, scripted call.
- ⚠️ **Not yet live on a real phone number** — needs Peter to create a free Twilio trial account, verify his number, and point the webhook (steps above, ~15 min, no payment). See `SUBMISSION-CHECKLIST.md`.
- ⚠️ Conversation Relay path is implemented but **untested against Twilio's live Relay** (needs the upgraded account + $25 promo code, request before 22 Jan 2027). Gather mode is the tested live-call path.
- ✅ Demo video recorded 11 Dec 2026: `video/ada-demo.mp4` (1 min 41 s, 1280×720, verified with ffprobe). Not yet uploaded to YouTube — see `SUBMISSION-CHECKLIST.md`. Script in `docs/VIDEO-SCRIPT.md`.
- ✅ Pushed to GitHub 11 Dec 2026: https://github.com/PapaBear-pixel/lagos-clinic-line. Not yet submitted to Devpost — Peter's steps in `SUBMISSION-CHECKLIST.md`.

Built solo by Peter Maduneme (PapaBear-pixel), Nigeria — eligible (Nigeria is not in the excluded list: Brazil, Quebec, Russia, Crimea, Cuba, Iran, North Korea, sanctioned territories).

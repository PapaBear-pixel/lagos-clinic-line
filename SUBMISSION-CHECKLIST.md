# SUBMISSION CHECKLIST — Twilio Voice AI Hackathon

**Project:** Ada — Lagos Clinic Line (Track 1: The Voice AI Agent)
**Devpost:** https://twilio.devpost.com/ — **deadline 25 Jan 2027, 5:00 PM PT = 26 Jan 2027, 02:00 WAT**
**Entrant:** Peter Maduneme (PapaBear-pixel), solo, Nigeria (eligible — Nigeria is not excluded)

## What the hackathon requires (from https://twilio.devpost.com/, read 11 Dec 2026)

| # | Requirement | Status |
|---|---|---|
| 1 | Working voice agent built with Conversation Relay, Agent Connect, Media Streams or Elastic SIP Trunking | ✅ Built — Gather mode (Twilio `<Gather>` speech) + Conversation Relay WebSocket + Media Streams endpoint. See `ARCHITECTURE.md`. |
| 2 | Text description (what it does, who it is for, how it uses Twilio) | ✅ Draft ready in `docs/DEVPOST-DESCRIPTION.md` — paste into Devpost. |
| 3 | Public code repo (GitHub/GitLab/Bitbucket) with an open-source licence shown at the top of the repo page | ⚠️ **Peter:** create a public repo (e.g. `PapaBear-pixel/lagos-clinic-line`), push this folder, make sure `LICENSE` (MIT) is at the repo root. |
| 4 | Demo video under 3 minutes, public on YouTube, live call in the first 10–15 seconds | ⚠️ **Peter:** record using `docs/VIDEO-SCRIPT.md` (under 3 min). Best with a real phone call; browser demo at `/demo` is the fallback. Upload as Public (or Unlisted — Devpost needs a playable link; Public is safest) and paste the link. |
| 5 | Testing access + phone number: judges dial in, OR a hosted trigger/link to start an outbound call | ⚠️ **Peter:** needs a Twilio number (see below). The hosted trigger is built: `POST /api/call {"to": "+234..."}` — include the deployed server URL in the submission once live. |
| 6 | (Optional) Architecture write-up | ✅ `ARCHITECTURE.md` ready to attach. |

## What is DONE (verified 11 Dec 2026)

- [x] Full booking conversation works locally: book / confirm / cancel / check bookings / hours / prices / doctors / emergency triage / human handoff.
- [x] Tests pass: `python -m unittest discover -s tests -v` — 12 tests (parsing, booking flow, double-booking block, Sunday refusal, emergency escalation, store).
- [x] Scripted call runs: `python scripts/simulate_call.py` — books an appointment end to end.
- [x] Browser demo runs at http://localhost:5000/demo (type or speak, Ada answers out loud, bookings listed live).
- [x] Server smoke-tested: `GET /health`, `POST /api/chat`, `POST /voice`, `POST /gather` all return correct TwiML/JSON.
- [x] MIT `LICENSE` at project root; README with setup/run instructions.

## What still needs PETER (do not skip)

1. **Twilio account + number (~15 min, free, no card for trial):**
   - Sign up at https://console.twilio.com (free trial). Get a trial phone number.
   - Verify your own phone number in the Console (trial accounts can only call verified numbers).
   - Copy SID/token/number into `.env` (from `.env.example`), set `PUBLIC_BASE_URL` to your ngrok/hosted URL.
   - Point the number's Voice webhook at `https://<your-url>/voice`, HTTP POST. Call it — Ada should answer.
2. **Conversation Relay $25 promo code — request BEFORE 22 Jan 2027** (first come, first served; Relay is not available on trial accounts). Details on the Devpost Resources tab. After upgrading, point the webhook at `/voice-relay` instead and test a live Relay call. Gather mode already works without this — the promo is for the recommended path, not a blocker.
3. **Deploy the server somewhere public** for judging (ngrok works for the video; Render/Railway/Fly.io free tier is better for the submission, since ngrok URLs change). Note the live URL + Twilio number for the Devpost form.
4. **Record the demo video** (< 3 min, live call in the first 10–15 s) and upload to YouTube as Public. Script: `docs/VIDEO-SCRIPT.md`.
5. **Push to GitHub** (public repo, MIT licence at root) — do not push `.env`.
6. **Join the hackathon on Devpost** (free Devpost account → "Join hackathon" on https://twilio.devpost.com/) and submit before **26 Jan 2027, 02:00 WAT**: description, repo link, video link, phone number and/or hosted call-trigger URL.
7. **If you win:** respond within 10 business days of the 19 Feb 2027 announcement; non-US winners may need a W-8BEN form; prizes paid within 60 days.

## Known limits (stated honestly)

- Conversation Relay code is written to Twilio's documented Relay protocol but **not yet tested against live Twilio Relay** (needs the upgraded account). Gather mode is the tested live-call path.
- Media Streams endpoint accepts/logs the audio stream; speech recognition on that path needs a STT provider key (Deepgram/OpenAI) — not included.
- Clinic data is fictional demo data (Ikeja Community Clinic); swap `app/clinic.py` for a real clinic.
- Front-desk transfer number (`+2348000000000` in `app/server.py`) is a placeholder — replace with a real number before submitting.

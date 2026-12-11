# Demo video script — Ada, Lagos Clinic Line (under 3 minutes)

**Goal:** a live call working in the first 10–15 seconds (per Devpost's own advice). Total target: ~2:00–2:30.

## Setup before recording
- Server running and public (ngrok or hosted). Twilio number webhook → `/voice`.
- Two phones: one to call from (verified number), one to record, OR record the laptop screen + speaker audio while calling from your phone on speaker.
- Have the browser demo open at `/demo` as a backup visual.
- Write the clinic number on a card so the video shows it clearly.

## Script (speak naturally, don't read robotically)

**0:00–0:15 — LIVE CALL, immediately**
- (Phone ringing, then Ada's voice) "Hello, thank you for calling Ikeja Community Clinic. My name is Ada…"
- You, on camera: "This is Ada — a voice AI receptionist I built for a Lagos clinic, on Twilio. Watch it book an appointment, live."
- Show the phone screen / the call in progress.

**0:15–0:50 — BOOKING**
- You (into phone): "I'd like to book an appointment with Doctor Okafor tomorrow at 10am."
- Ada asks for your name → "Adaeze Maduneme." → Ada reads it back → you: "Yes, that's correct."
- Ada: "All done… your booking reference is…" — show the SMS confirmation arriving on the phone.

**0:50–1:20 — MORE THAN BOOKING**
- "What are your opening hours?" → Ada answers.
- "How much is a malaria test?" → Ada: "5,000 naira."
- "Do I have any bookings?" → Ada lists it.
- (Optional, one line) "I have chest pain" → Ada escalates to 112 — show the safety behaviour, then cut.

**1:20–1:50 — HOW IT WORKS (screen)**
- Quick screen recording: the `/demo` page, the repo, and a 10-second look at `ARCHITECTURE.md` diagram.
- Voiceover: "Twilio handles the call and speech recognition. My Python server runs the conversation — booking state, slot checks, SQLite storage, SMS confirmation. The same brain also runs over Conversation Relay for lower latency."

**1:50–2:10 — CLOSE**
- "Ada — Lagos Clinic Line. Track 1, Twilio Voice AI Hackathon. Built by Peter Maduneme, Lagos, Nigeria. Repo and live number in the description."

## If the live call is not ready on recording day
- Record the `/demo` page instead: mic on, speak the same lines, Ada answers out loud. Say on camera: "This is the same brain that answers the Twilio number — the live-number demo is in the repo." Still show the phone number + the `/api/call` trigger. Do not fake a phone call.

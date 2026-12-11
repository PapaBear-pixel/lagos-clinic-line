"""WebSocket servers for Twilio's real-time voice paths.

1. Conversation Relay (port RELAY_WS_PORT, path /relay) — the recommended
   path on an upgraded Twilio account. Twilio sends JSON events:
   `setup` (call starts), `prompt` (caller transcript + barge-in flag),
   `interrupt` (caller spoke over Ada), `dtmf`, `error`, `info`.
   We reply with `text` messages (spoken by Twilio TTS, token by token)
   and `sendDigits` / `end` when needed. One Brain per call, keyed by
   callSid; SMS confirmation fires on a successful booking.

2. Media Streams (same port, path /media-stream) — the low-level path.
   Twilio streams mulaw audio frames. This endpoint accepts the stream,
   logs call events and answers nothing by itself: real speech recognition
   on this path needs a STT provider key (Deepgram / OpenAI Realtime).
   It is included so the Media Streams TwiML works and the stream is
   observable; the Gather and Conversation Relay paths are the complete
   speech paths. See README "Architecture" for details.

Run with:  python -m app.relay   (or started automatically by server.py)
"""

import asyncio
import json
import threading

from .brain import Brain
from .config import DATABASE_PATH, RELAY_WS_PORT
from .sms import booking_confirmation
from .store import BookingStore

_store = BookingStore(DATABASE_PATH)


def _handle_prompt(brain: Brain, event: dict) -> dict | None:
    """Turn a Relay `prompt` event into a `text` reply. Returns None if
    the transcript is empty (e.g. a barge-in with no words yet)."""
    voice_prompt = event.get("voicePrompt", "")
    if not voice_prompt.strip():
        return None
    reply = brain.reply(voice_prompt)
    # Fire the SMS confirmation when a booking just completed.
    if "Your booking reference is" in reply and brain.phone:
        bookings = brain.store.list_for_phone(brain.phone)
        if bookings:
            booking_confirmation(brain.phone, bookings[-1])
    return {"type": "text", "token": reply, "last": True}


async def relay_handler(websocket):
    brain = None
    call_sid = None
    async for raw in websocket:
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue
        etype = event.get("type")
        if etype == "setup":
            call_sid = event.get("callSid", "")
            from_number = event.get("from", "")
            brain = Brain(_store, phone=from_number)
            print(f"[relay] call started {call_sid} from {from_number}")
            await websocket.send(json.dumps({
                "type": "setup",
                "session": {"callSid": call_sid},
            }))
        elif etype == "prompt" and brain is not None:
            msg = _handle_prompt(brain, event)
            if msg:
                await websocket.send(json.dumps(msg))
        elif etype == "interrupt":
            print(f"[relay] interrupted {call_sid}")
        elif etype == "dtmf" and event.get("digit") == "0":
            await websocket.send(json.dumps({
                "type": "text",
                "token": "Transferring you to the front desk now. Please hold.",
                "last": True,
            }))
        elif etype == "error":
            print(f"[relay] error {call_sid}: {event.get('description')}")
        elif etype == "info":
            pass  # call progress info; nothing to do
    print(f"[relay] call ended {call_sid}")


async def media_stream_handler(websocket):
    """Accept a Media Streams connection; log events; no STT attached.

    Twilio sends: connected / start (streamSid, callSid) / media (mulaw
    base64 payload) / stop. We acknowledge by staying connected and
    logging, so the call is observable in the server log. To transcribe
    on this path, plug a STT provider into the `media` branch.
    """
    stream_sid = None
    frames = 0
    async for raw in websocket:
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue
        etype = event.get("event")
        if etype == "start":
            stream_sid = event.get("streamSid")
            print(f"[media-stream] started {stream_sid} "
                  f"call={event.get('start', {}).get('callSid')}")
        elif etype == "media":
            frames += 1
        elif etype == "stop":
            print(f"[media-stream] stopped {stream_sid} after {frames} frames")
            break
        elif etype == "connected":
            print("[media-stream] Twilio connected")


async def _serve():
    import websockets
    async def router(websocket):
        path = websocket.request.path
        if path == "/relay":
            await relay_handler(websocket)
        elif path == "/media-stream":
            await media_stream_handler(websocket)
        else:
            print(f"[ws] unknown path {path}; closing")
            await websocket.close()
    async with websockets.serve(router, "0.0.0.0", RELAY_WS_PORT):
        print(f"[ws] listening on 0.0.0.0:{RELAY_WS_PORT} "
              f"(/relay, /media-stream)")
        await asyncio.Future()  # run forever


def start_in_background():
    """Start the WS server in a daemon thread (used by server.py)."""
    thread = threading.Thread(
        target=lambda: asyncio.run(_serve()), daemon=True,
        name="twilio-ws")
    thread.start()
    return thread


if __name__ == "__main__":
    asyncio.run(_serve())

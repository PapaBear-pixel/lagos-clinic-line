"""SMS confirmation via Twilio. Silent no-op when Twilio is not configured,
so the local demo and tests never need credentials.
"""

from .config import (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN,
                     TWILIO_PHONE_NUMBER)


def send_sms(to_number: str, body: str) -> bool:
    """Send an SMS. Returns True if sent, False if skipped/failed."""
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER):
        print(f"[sms] skipped (no Twilio creds) -> {to_number}: {body}")
        return False
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        msg = client.messages.create(
            body=body, from_=TWILIO_PHONE_NUMBER, to=to_number)
        print(f"[sms] sent {msg.sid} -> {to_number}")
        return True
    except Exception as exc:  # never crash a call because SMS failed
        print(f"[sms] failed: {exc}")
        return False


def booking_confirmation(to_number: str, booking: dict) -> bool:
    if not to_number:
        return False
    body = (
        f"Ikeja Community Clinic: your appointment with {booking['doctor_name']} "
        f"is confirmed for {booking['date']} at {booking['time']}. "
        f"Ref: {booking['id']}. Please arrive 10 mins early. "
        f"To cancel, call this number."
    )
    return send_sms(to_number, body)

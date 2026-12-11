#!/usr/bin/env python3
"""Simulate a full phone call with Ada, no phone or Twilio account needed.

Runs a scripted conversation through the same Brain that answers live
calls, printing a transcript. Useful for testing and for scripting the
demo video.

Usage:
    python scripts/simulate_call.py            # default scripted call
    python scripts/simulate_call.py --live     # interactive: type as caller
    python scripts/simulate_call.py --phone +2348012345678
"""
import argparse
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.brain import Brain          # noqa: E402
from app.store import BookingStore   # noqa: E402
from app import clinic               # noqa: E402

SCRIPTED_CALL = [
    "Hello",
    "I'd like to book an appointment with Dr Okafor tomorrow at 10am",
    "Adaeze Maduneme",
    "Yes, that's correct",
    "What are your opening hours?",
    "How much is a malaria test?",
    "Thank you, goodbye",
]


def main():
    parser = argparse.ArgumentParser(description="Simulate a call with Ada.")
    parser.add_argument("--live", action="store_true",
                        help="interactive mode: type each caller line")
    parser.add_argument("--phone", default="+2348000000000",
                        help="caller phone number (bookings are stored per number)")
    parser.add_argument("--db", default=None,
                        help="SQLite path (default: temp file, discarded)")
    args = parser.parse_args()

    db_path = args.db or os.path.join(tempfile.mkdtemp(), "demo.db")
    store = BookingStore(db_path)
    brain = Brain(store, phone=args.phone)

    print("=" * 64)
    print("CALL SIMULATION — Ada, Ikeja Community Clinic (Twilio Voice AI)")
    print(f"Caller: {args.phone}   DB: {db_path}")
    print("=" * 64)
    print(f"ADA: {clinic.GREETING}\n")

    lines = SCRIPTED_CALL
    if args.live:
        print("(Type caller lines; empty line ends the call.)")
        while True:
            try:
                line = input("YOU: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not line:
                break
            print(f"ADA: {brain.reply(line)}\n")
    else:
        for line in lines:
            print(f"YOU: {line}")
            print(f"ADA: {brain.reply(line)}\n")

    bookings = store.list_for_phone(args.phone)
    print("-" * 64)
    print(f"Bookings stored for {args.phone}: {len(bookings)}")
    for b in bookings:
        print(f"  #{b['id']} {b['doctor_name']} — {b['date']} {b['time']} "
              f"({b['patient_name']}, {b['status']})")
    print("Done.")


if __name__ == "__main__":
    main()

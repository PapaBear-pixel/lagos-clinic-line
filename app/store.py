"""SQLite booking store. Stdlib only — no extra dependency.

One row per appointment: caller phone, patient name, doctor, date, time,
reason, status (booked / cancelled), created timestamp.
"""

import os
import sqlite3
from datetime import date, time as dtime

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL,
    patient_name TEXT NOT NULL,
    doctor_id TEXT NOT NULL,
    doctor_name TEXT NOT NULL,
    date TEXT NOT NULL,          -- YYYY-MM-DD
    time TEXT NOT NULL,          -- HH:MM (24h)
    reason TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'booked',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_bookings_slot
    ON bookings (doctor_id, date, time, status);
CREATE INDEX IF NOT EXISTS idx_bookings_phone ON bookings (phone, status);
"""


def connect(db_path):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _row_to_dict(row):
    return dict(row) if row is not None else None


class BookingStore:
    def __init__(self, db_path):
        self.db_path = db_path
        with connect(db_path):
            pass  # creates schema

    def is_slot_free(self, doctor_id, day: date, slot: dtime) -> bool:
        with connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT 1 FROM bookings WHERE doctor_id=? AND date=? AND time=? "
                "AND status='booked' LIMIT 1",
                (doctor_id, day.isoformat(), slot.strftime("%H:%M")),
            ).fetchone()
        return row is None

    def book(self, phone, patient_name, doctor_id, doctor_name, day: date,
             slot: dtime, reason=""):
        """Returns the booking dict, or None if the slot was just taken."""
        if not self.is_slot_free(doctor_id, day, slot):
            return None
        with connect(self.db_path) as conn:
            cur = conn.execute(
                "INSERT INTO bookings (phone, patient_name, doctor_id, doctor_name,"
                " date, time, reason) VALUES (?,?,?,?,?,?,?)",
                (phone, patient_name, doctor_id, doctor_name,
                 day.isoformat(), slot.strftime("%H:%M"), reason),
            )
            booking_id = cur.lastrowid
            row = conn.execute(
                "SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
        return _row_to_dict(row)

    def list_for_phone(self, phone, include_cancelled=False):
        query = ("SELECT * FROM bookings WHERE phone=? "
                 + ("" if include_cancelled else "AND status='booked' ")
                 + "ORDER BY date, time")
        with connect(self.db_path) as conn:
            rows = conn.execute(query, (phone,)).fetchall()
        return [_row_to_dict(r) for r in rows]

    def cancel(self, booking_id, phone=None):
        """Cancels a booking. Returns True if a booking was cancelled."""
        with connect(self.db_path) as conn:
            if phone:
                cur = conn.execute(
                    "UPDATE bookings SET status='cancelled' "
                    "WHERE id=? AND phone=? AND status='booked'",
                    (booking_id, phone))
            else:
                cur = conn.execute(
                    "UPDATE bookings SET status='cancelled' "
                    "WHERE id=? AND status='booked'", (booking_id,))
            return cur.rowcount == 1

    def get(self, booking_id):
        with connect(self.db_path) as conn:
            return _row_to_dict(conn.execute(
                "SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone())

    def free_slots(self, doctor_id, day: date, taken_only=False):
        """All bookable 30-min slots for a doctor on a date (08:00-17:30)."""
        from .clinic import SLOT_START_HOUR, SLOT_END_HOUR, SLOT_MINUTES
        slots = []
        for hour in range(SLOT_START_HOUR, SLOT_END_HOUR):
            for minute in range(0, 60, SLOT_MINUTES):
                slot = dtime(hour, minute)
                free = self.is_slot_free(doctor_id, day, slot)
                if free != taken_only:
                    slots.append(slot)
        return slots

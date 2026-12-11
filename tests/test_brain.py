"""Tests for Ada's brain (dates, times, booking flow, safety) and store."""
import os
import sys
import tempfile
import unittest
from datetime import date, time, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.brain import Brain, match_doctor, parse_date, parse_time  # noqa: E402
from app.store import BookingStore  # noqa: E402


def next_weekday(target, start=None):
    """Next occurrence of weekday `target` (0=Mon) strictly after `start`."""
    start = start or date.today()
    delta = (target - start.weekday()) % 7 or 7
    return start + timedelta(days=delta)


class TestParsing(unittest.TestCase):
    def test_parse_date_words(self):
        today = date.today()
        self.assertEqual(parse_date("tomorrow"), today + timedelta(days=1))
        self.assertEqual(parse_date("today"), today)
        self.assertEqual(parse_date("2027-01-15"), date(2027, 1, 15))

    def test_parse_date_weekday(self):
        sat = next_weekday(5)
        self.assertEqual(parse_date("Saturday"), sat)

    def test_parse_time(self):
        self.assertEqual(parse_time("10am"), time(10, 0))
        self.assertEqual(parse_time("2:30 in the afternoon"), time(14, 30))
        self.assertEqual(parse_time("14:00"), time(14, 0))
        self.assertIsNone(parse_time("hello there"))

    def test_match_doctor(self):
        self.assertEqual(match_doctor("doctor Okafor")["id"], "okafor")
        self.assertEqual(match_doctor("a children's doctor")["id"], "balogun")


class TestBrainFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = BookingStore(os.path.join(self.tmp, "t.db"))
        self.brain = Brain(self.store, phone="+2348011112222")
        # Pick a weekday that is open and in the future.
        self.day = next_weekday(2)  # next Wednesday
        self.day_name = self.day.strftime("%A")

    def _book(self, day_name=None, time_str="10am", name="Adaeze Maduneme"):
        day_name = day_name or self.day_name
        r1 = self.brain.reply(f"book an appointment with Dr Okafor {day_name} at {time_str}")
        self.assertIn("name", r1.lower(), r1)
        r2 = self.brain.reply(name)
        self.assertIn("confirm", r2.lower(), r2)
        r3 = self.brain.reply("yes")
        return r3

    def test_full_booking_flow(self):
        reply = self._book()
        self.assertIn("booked", reply.lower())
        self.assertIn("booking reference", reply.lower())
        bookings = self.store.list_for_phone("+2348011112222")
        self.assertEqual(len(bookings), 1)
        self.assertEqual(bookings[0]["doctor_id"], "okafor")
        self.assertEqual(bookings[0]["date"], self.day.isoformat())

    def test_double_booking_blocked(self):
        self._book()
        brain2 = Brain(self.store, phone="+2348099998888")
        brain2.reply(f"book with Dr Okafor {self.day_name} at 10am")
        brain2.reply("Second Person")
        reply = brain2.reply("yes")
        self.assertIn("just taken", reply.lower())

    def test_sunday_refused(self):
        reply = self.brain.reply("book an appointment with Dr Okafor on Sunday")
        self.assertIn("sunday", reply.lower())

    def test_emergency_escalates(self):
        reply = self.brain.reply("I have chest pain and I can't breathe")
        self.assertIn("112", reply)
        self.assertNotIn("book", reply.lower().split("112")[0])

    def test_hours_and_prices(self):
        self.assertIn("8 in the morning", self.brain.reply("what are your opening hours?"))
        self.assertIn("15,000", self.brain.reply("how much is a consultation?"))

    def test_cancel_booking(self):
        self._book()
        reply = self.brain.reply("cancel my appointment")
        self.assertIn("cancelled", reply.lower())
        self.assertEqual(self.store.list_for_phone("+2348011112222"), [])

    def test_unknown_falls_back_helpfully(self):
        reply = self.brain.reply("what is the weather in Abuja?")
        self.assertIn("book an appointment", reply.lower())


class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = BookingStore(os.path.join(self.tmp, "t.db"))

    def test_free_slots_excludes_booked(self):
        day = next_weekday(2)
        self.assertIn(time(10, 0), self.store.free_slots("okafor", day))
        self.store.book("+2348000000001", "Test Person", "okafor",
                        "Dr. Amara Okafor", day, time(10, 0))
        self.assertNotIn(time(10, 0), self.store.free_slots("okafor", day))
        self.assertFalse(self.store.is_slot_free("okafor", day, time(10, 0)))


if __name__ == "__main__":
    unittest.main()

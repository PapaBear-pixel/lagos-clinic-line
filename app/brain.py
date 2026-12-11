"""Ada's conversation brain.

Pure Python, no network needed. It parses what the caller said, keeps
multi-turn booking state, talks to the SQLite booking store, and returns
plain-text replies that Twilio speaks with <Say> (trial mode) or that are
sent back over Conversation Relay (upgraded mode).

If OPENAI_API_KEY is set, free-form utterances the rule engine cannot
classify are sent to the LLM with the clinic facts + live slot data as
context; the LLM may only answer or ask a clarifying question — bookings
are always executed by this code, never by the model. Without a key the
rule engine handles everything, so the agent works fully offline.
"""

import json
import re
import urllib.request
from datetime import date, datetime, time as dtime, timedelta

from . import clinic
from .config import OPENAI_API_KEY, OPENAI_MODEL

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday",
            "saturday", "sunday"]
WEEKDAY_NUM = {name: i for i, name in enumerate(WEEKDAYS)}

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}


def _fmt_time(slot: dtime) -> str:
    """'10:30' -> '10:30 in the morning'; '14:00' -> '2 in the afternoon'."""
    hour, minute = slot.hour, slot.minute
    if hour == 0:
        spoken, period = 12, "in the morning"
    elif hour < 12:
        spoken, period = hour, "in the morning"
    elif hour == 12:
        spoken, period = 12, "in the afternoon"
    elif hour < 17:
        spoken, period = hour - 12, "in the afternoon"
    else:
        spoken, period = hour - 12, "in the evening"
    if minute:
        return f"{spoken}:{minute:02d} {period}"
    return f"{spoken} o'clock {period}"


def _fmt_date(day: date) -> str:
    today = date.today()
    if day == today:
        return "today"
    if day == today + timedelta(days=1):
        return "tomorrow"
    return day.strftime("%A, %d %B %Y")


def parse_date(text: str, today: date | None = None):
    """today / tomorrow / weekday name / 'next Monday' / YYYY-MM-DD / 12 Jan."""
    today = today or date.today()
    t = text.lower()
    if "day after tomorrow" in t:
        return today + timedelta(days=2)
    if "tomorrow" in t:
        return today + timedelta(days=1)
    if re.search(r"\btoday\b", t):
        return today
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+(january|february|march|april|may|june|"
                  r"july|august|september|october|november|december)", t)
    if m:
        month = ["january", "february", "march", "april", "may", "june", "july",
                 "august", "september", "october", "november", "december"].index(m.group(2)) + 1
        year = today.year
        try:
            d = date(year, month, int(m.group(1)))
        except ValueError:
            return None
        if d < today:  # assume next year if the date already passed
            d = date(year + 1, month, int(m.group(1)))
        return d
    for name in WEEKDAYS:
        if re.search(rf"\b{name}\b", t):
            target = WEEKDAY_NUM[name]
            delta = (target - today.weekday()) % 7
            if "next" in t:
                delta = delta + 7 if delta == 0 else delta
            elif delta == 0:
                delta = 7 if "this" not in t else 0
            return today + timedelta(days=delta)
    return None


def parse_time(text: str):
    """'10am', '10:30', '2 in the afternoon', '14:00' -> time or None."""
    t = text.lower()
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", t)
    if not m:
        return None
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = m.group(3)
    if ampm is None:
        if "afternoon" in t or "evening" in t:
            ampm = "pm"
        elif "morning" in t:
            ampm = "am"
    if ampm == "pm" and hour < 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    # Reject bare numbers that are probably not times (e.g. a year, a price).
    if ampm is None and ":" not in t and not re.search(r"\b\d{1,2}\s*(o'clock|oclock)\b", t):
        return None
    return dtime(hour, minute)


def match_doctor(text: str):
    """Match a doctor by surname, first name, or specialty keyword."""
    t = text.lower()
    for doc in clinic.DOCTORS:
        surname = doc["name"].split()[-1].lower()
        first = doc["name"].split()[1].lower()
        if surname in t or first in t:
            return doc
    if any(w in t for w in ("child", "baby", "kid", "paediatric", "pediatric")):
        return clinic.DOCTORS[1]
    if "family" in t:
        return clinic.DOCTORS[2]
    if any(w in t for w in ("general", "gp", "doctor")):
        return clinic.DOCTORS[0]
    return None


def _contains_any(text, phrases):
    return any(p in text for p in phrases)


class Brain:
    """One Brain per call. Holds the pending-booking state machine."""

    def __init__(self, store, phone=""):
        self.store = store
        self.phone = phone
        # Booking in progress: {doctor, date, time, name, reason}
        self.pending = None
        self.awaiting = None  # which field we are waiting for, if any

    # -- public API ------------------------------------------------------
    def reply(self, text: str) -> str:
        """Take caller speech, return Ada's spoken reply."""
        heard = (text or "").strip()
        low = heard.lower()

        if not heard:
            return ("Sorry, I didn't catch that. Could you say it again? "
                    "You can say, book an appointment, check my booking, "
                    "or ask about opening hours.")

        # 1. Safety first: red-flag symptoms always escalate.
        if _contains_any(low, clinic.RED_FLAG_PHRASES):
            return clinic.EMERGENCY_TEXT

        # 2. If we are mid-booking, the answer fills the next missing field.
        if self.pending is not None:
            return self._continue_booking(heard, low)

        # 3. Greetings / small talk.
        if _contains_any(low, ["hello", "hi ", "hi,", "good morning",
                               "good afternoon", "good evening"]) and len(low) < 30:
            return ("Hello! Thank you for calling Ikeja Community Clinic. "
                    "I can book an appointment, check a booking, or answer "
                    "questions about our doctors, hours and prices. "
                    "What would you like to do?")
        if _contains_any(low, ["bye", "goodbye", "that's all", "that is all", "no thanks"]):
            return ("Thank you for calling Ikeja Community Clinic. Take care, "
                    "and we hope to see you soon. Goodbye!")
        if _contains_any(low, ["thank you", "thanks"]):
            return ("You are welcome. Is there anything else I can help you with?")

        # 4. Intents.
        if _contains_any(low, ["cancel"]) and _contains_any(low, ["appointment", "booking"]):
            return self._cancel_booking()
        if _contains_any(low, ["my booking", "my appointment", "check my",
                               "do i have", "what appointment", "when is my"]):
            return self._list_bookings()
        if _contains_any(low, ["open", "opening", "hours", "what time do you close",
                               "when do you close", "when are you open"]):
            return clinic.HOURS_TEXT + " What else can I do for you?"
        if _contains_any(low, ["where are you", "location", "address", "where is the clinic",
                               "how do i get", "directions"]):
            return clinic.LOCATION_TEXT + " What else can I do for you?"
        if _contains_any(low, ["price", "prices", "cost", "how much", "fee", "fees", "charge"]):
            return self._prices(low)
        if _contains_any(low, ["doctor", "paediatric", "pediatric", "children", "gp"]):
            return self._doctors(low)
        if _contains_any(low, ["speak to a human", "talk to a human", "real person",
                               "receptionist", "agent", "operator", "nurse"]):
            return ("Of course. Our front desk is available Monday to Saturday, "
                    "8 in the morning to 6 in the evening, on this same number. "
                    "If you press zero now, your call will be transferred. "
                    "Or I can keep helping you here — would you like to book an appointment?")
        if _contains_any(low, ["book", "appointment", "see a doctor", "make an appointment",
                               "schedule", "reschedule"]):
            return self._start_booking(heard, low)
        if _contains_any(low, ["available", "availability", "free slot", "free slots",
                               "what slots", "any appointments"]):
            return self._availability(low)

        # 5. Free-form: LLM if available, else a helpful fallback.
        llm = self._llm_reply(heard)
        if llm:
            return llm
        return ("I can help you book an appointment, check an existing booking, "
                "or answer questions about our doctors, opening hours and prices. "
                "For example, say: book an appointment with Doctor Okafor tomorrow at 10am. "
                "What would you like to do?")

    # -- booking flow ----------------------------------------------------
    def _start_booking(self, heard, low):
        self.pending = {"doctor": match_doctor(low),
                        "date": parse_date(low),
                        "time": parse_time(low),
                        "name": None, "reason": None}
        if _contains_any(low, ["reschedule"]):
            self._cancel_booking(silent=True)
        return self._ask_next_missing()

    def _continue_booking(self, heard, low):
        p = self.pending
        if self.awaiting == "doctor":
            doc = match_doctor(low)
            if doc:
                p["doctor"] = doc
            elif _contains_any(low, ["any", "first available", "doesn't matter", "doesnt matter"]):
                p["doctor"] = clinic.DOCTORS[0]
            else:
                return ("Sorry, which doctor would you like? We have Doctor Okafor, "
                        "general practice; Doctor Balogun, for children; and Doctor Eze, "
                        "family medicine. You can also say, any doctor.")
        elif self.awaiting == "date":
            d = parse_date(low)
            if d is None:
                return ("Sorry, I didn't get the date. You can say tomorrow, "
                        "Saturday, or a date like the 15th of January. Which day works for you?")
            if d < date.today():
                return "That date is in the past. Which day would you like instead?"
            if d.weekday() == 6:
                return ("We are closed on Sundays. Could you pick another day? "
                        "We are open Monday to Saturday.")
            p["date"] = d
        elif self.awaiting == "time":
            slot = parse_time(low)
            if slot is None:
                return ("Sorry, what time works for you? For example, 10 in the morning, "
                        "or 2:30 in the afternoon.")
            if slot < dtime(8, 0) or slot >= dtime(18, 0) or slot.minute not in (0, 30):
                return ("Our appointments run from 8 in the morning to 6 in the evening, "
                        "every half hour. What time would you like? For example, 10am or 2:30pm.")
            p["time"] = slot
        elif self.awaiting == "name":
            name = heard.strip().strip(".")
            if len(name.split()) >= 1 and len(name) >= 2:
                p["name"] = name.title()
            else:
                return "Sorry, could you tell me your full name, please?"
        elif self.awaiting == "confirm":
            if _contains_any(low, ["yes", "correct", "confirm", "okay", "ok", "that's right"]):
                return self._confirm_booking()
            if _contains_any(low, ["no", "change", "wrong"]):
                self.pending = None
                self.awaiting = None
                return ("No problem, let's start again. Which doctor would you like to see?")
            return ("Sorry — should I go ahead and book it? Please say yes to confirm, "
                    "or no to start again.")
        return self._ask_next_missing()

    def _ask_next_missing(self):
        p = self.pending
        if p["doctor"] is None:
            self.awaiting = "doctor"
            return ("Which doctor would you like to see? Doctor Okafor for general "
                    "practice, Doctor Balogun for children, or Doctor Eze for family "
                    "medicine. You can also say, any doctor.")
        if p["date"] is None:
            self.awaiting = "date"
            return (f"When would you like to see {p['doctor']['name']}? "
                    "You can say tomorrow, Saturday, or a date like the 15th of January.")
        if p["time"] is None:
            self.awaiting = "time"
            free = self.store.free_slots(p["doctor"]["id"], p["date"])
            examples = ", ".join(_fmt_time(s) for s in free[:4])
            return (f"What time on {_fmt_date(p['date'])}? "
                    + (f"Free times include {examples}. " if examples else
                       "That day looks full — would another day work? ")
                    + "For example, say 10 in the morning.")
        if p["name"] is None:
            self.awaiting = "name"
            return "And what name should I book the appointment under, please?"
        # Everything collected — read it back and confirm.
        self.awaiting = "confirm"
        return (f"Let me confirm: {p['name']}, an appointment with "
                f"{p['doctor']['name']}, {_fmt_date(p['date'])} at {_fmt_time(p['time'])}. "
                "Is that correct? Please say yes to confirm, or no to change it.")

    def _confirm_booking(self):
        p = self.pending
        booked = self.store.book(self.phone, p["name"], p["doctor"]["id"],
                                 p["doctor"]["name"], p["date"], p["time"],
                                 p.get("reason") or "")
        self.pending = None
        self.awaiting = None
        if not booked:
            return ("Sorry, that slot was just taken. Could you pick another time? "
                    "Say, book an appointment, and I will show you what is free.")
        return (f"All done, {p['name']}. You are booked with {p['doctor']['name']} "
                f"on {_fmt_date(p['date'])} at {_fmt_time(p['time'])}. "
                f"Your booking reference is {booked['id']}. "
                "I have sent a confirmation text to your phone. "
                "Please arrive ten minutes early. Is there anything else I can help with?")

    # -- lookups ---------------------------------------------------------
    def _list_bookings(self):
        bookings = self.store.list_for_phone(self.phone) if self.phone else []
        if not bookings:
            return ("I can't find any bookings on this number. Would you like me "
                    "to book you an appointment?")
        lines = []
        for b in bookings:
            day = date.fromisoformat(b["date"])
            slot = dtime.fromisoformat(b["time"])
            lines.append(f"booking {b['id']}: {b['doctor_name']}, "
                         f"{_fmt_date(day)} at {_fmt_time(slot)}")
        return ("Here are your bookings. " + "; ".join(lines) + ". "
                "Would you like to change or cancel any of them?")

    def _cancel_booking(self, silent=False):
        bookings = self.store.list_for_phone(self.phone) if self.phone else []
        if not bookings:
            msg = ("I can't find any bookings on this number to cancel. "
                   "Would you like to book a new appointment instead?")
            return "" if silent else msg
        if len(bookings) == 1:
            self.store.cancel(bookings[0]["id"], self.phone)
            day = date.fromisoformat(bookings[0]["date"])
            return (f"Done — I have cancelled your appointment with "
                    f"{bookings[0]['doctor_name']} on {_fmt_date(day)}. "
                    "Would you like to book a different time?")
        lines = "; ".join(
            f"booking {b['id']} on {b['date']}" for b in bookings)
        return ("You have more than one booking: " + lines + ". "
                "Please tell me the booking reference number you want to cancel.")

    def _availability(self, low):
        doc = match_doctor(low) or clinic.DOCTORS[0]
        day = parse_date(low) or (date.today() + timedelta(days=1))
        if day.weekday() == 6:
            return "We are closed on Sundays. Would you like to check another day?"
        free = self.store.free_slots(doc["id"], day)
        if not free:
            return (f"Sorry, {doc['name']} is fully booked on {_fmt_date(day)}. "
                    "Would you like to try another day?")
        times = ", ".join(_fmt_time(s) for s in free[:6])
        more = " and more" if len(free) > 6 else ""
        return (f"On {_fmt_date(day)}, {doc['name']} has these times free: "
                f"{times}{more}. Would you like me to book one of them for you?")

    def _doctors(self, low):
        doc = match_doctor(low)
        if doc:
            days = ", ".join(doc["days"])
            return (f"{doc['name']} is our {doc['role']}. "
                    f"Clinic days are {days}. "
                    "Would you like to book an appointment with them?")
        parts = [f"{d['name']}, {d['role']}" for d in clinic.DOCTORS]
        return ("Our doctors are: " + "; ".join(parts) + ". "
                "Which one would you like to see?")

    def _prices(self, low):
        for name, fee in clinic.SERVICES:
            key = name.split()[0].lower()
            if key in low or name.lower() in low:
                return (f"A {name.lower()} costs {fee:,} naira. "
                        "Would you like to book an appointment?")
        items = "; ".join(f"{n.lower()} {f:,} naira" for n, f in clinic.SERVICES[:4])
        return (f"Our prices: {items}. A general consultation is 15,000 naira. "
                "Would you like to book an appointment?")

    # -- optional LLM ----------------------------------------------------
    def _llm_reply(self, heard: str):
        """Free-form fallback via OpenAI chat completions. None = not configured."""
        if not OPENAI_API_KEY:
            return None
        system = (
            f"You are Ada, a friendly receptionist for {clinic.CLINIC_NAME} in Lagos, "
            "speaking on a phone call. Keep replies to 1-2 short sentences, plain "
            "spoken language, no lists or markdown. Facts: " + clinic.HOURS_TEXT + " "
            + clinic.LOCATION_TEXT + " Doctors: "
            + "; ".join(f"{d['name']} ({d['role']}, {', '.join(d['days'])})"
                        for d in clinic.DOCTORS)
            + ". Prices in naira: "
            + "; ".join(f"{n} {f:,}" for n, f in clinic.SERVICES)
            + ". If the caller wants to book, cancel, or check a booking, say you "
            "can help and ask one clear question (which doctor, which day, what time). "
            "If they describe an emergency (chest pain, can't breathe, heavy bleeding, "
            "unconscious), tell them to go to a general hospital now or call 112."
        )
        payload = json.dumps({
            "model": OPENAI_MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": heard}],
            "max_tokens": 120, "temperature": 0.4,
        }).encode()
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=payload,
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}",
                     "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.load(resp)
            return data["choices"][0]["message"]["content"].strip()
        except Exception:
            return None  # fall through to the rule-based fallback

"""Static clinic data: doctors, hours, services, fees, slot rules.

Everything is fictional demo data for Ikeja Community Clinic, Lagos.
Fees are in Nigerian naira (NGN).
"""

DOCTORS = [
    {
        "id": "okafor",
        "name": "Dr. Amara Okafor",
        "role": "General Practitioner",
        "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
    },
    {
        "id": "balogun",
        "name": "Dr. Tunde Balogun",
        "role": "Paediatrics",
        "days": ["Monday", "Wednesday", "Friday", "Saturday"],
    },
    {
        "id": "eze",
        "name": "Dr. Ngozi Eze",
        "role": "Family Medicine",
        "days": ["Tuesday", "Thursday", "Saturday"],
    },
]

SERVICES = [
    ("General consultation", 15000),
    ("Child health check", 12000),
    ("Malaria test", 5000),
    ("Blood pressure and diabetes screening", 8000),
    ("Antenatal visit", 20000),
    ("Vaccination", 10000),
    ("Laboratory blood test", 18000),
]

HOURS_TEXT = (
    "We are open Monday to Saturday, 8 in the morning to 6 in the evening. "
    "We are closed on Sundays, except for emergencies."
)
LOCATION_TEXT = (
    "Ikeja Community Clinic, 14 Allen Avenue, Ikeja, Lagos. "
    "We are opposite the Ikeja City Mall, and the nearest bus stop is Allen Junction."
)
CONTACT_TEXT = "You can reach the front desk on this same number, or send a WhatsApp message to this line during opening hours."

# 30-minute appointment slots, 08:00-17:30. Sunday: no slots.
SLOT_START_HOUR = 8
SLOT_END_HOUR = 18  # last slot starts 17:30
SLOT_MINUTES = 30

# Symptoms that must be escalated immediately, never booked as routine.
RED_FLAG_PHRASES = [
    "chest pain", "can't breathe", "cannot breathe", "difficulty breathing",
    "unconscious", "fainted", "collapsed", "seizure", "convulsion",
    "heavy bleeding", "bleeding a lot", "blood in vomit", "coughing blood",
    "stroke", "face drooping", "slurred speech", "severe head injury",
    "overdose", "poison", "suicide", "tried to kill",
]

EMERGENCY_TEXT = (
    "That sounds serious. Please go to the nearest general hospital emergency "
    "department now, or call the Lagos emergency number 112. Do not wait for a "
    "routine appointment. If you can, ask someone nearby to stay with you. "
    "Would you like me to still book you an urgent same-day slot after you have "
    "been seen?"
)

# Greeting used on every call (first 10 seconds matter for the demo video).
GREETING = (
    "Hello, thank you for calling Ikeja Community Clinic. "
    "My name is Ada, your clinic assistant. "
    "I can book an appointment, check your booking, or answer questions "
    "about our doctors, opening hours and prices. How can I help you today?"
)

"""Demo service data. Clearly fake: replace with real PHC / ABDM APIs later."""

DOCTORS = {
    "general": "Dr. K. Lakshmi (General)",
    "children": "Dr. R. Srinivas (Children)",
    "women": "Dr. S. Anitha (Women's health)",
    "eye": "Dr. P. Venkat Rao (Eye)",
    "dental": "Dr. M. Farhana (Dental)",
}

SLOTS = {
    "today": ["11:45", "15:30"],
    "tomorrow": ["09:30", "10:15", "11:00", "14:00", "14:45"],
    "dayafter": ["09:30", "11:00", "15:30"],
}

CONTACTS = {
    "ambulance": {"name": "Ambulance (EMRI)", "number": "108"},
    "asha": {"name": "ASHA worker - Sujatha (demo)", "number": "98480 12345"},
    "phc": {"name": "PHC Shankarpally (demo)", "number": "040 2345 6789"},
}

# Small knowledge base for the retriever tool (step 4). Plain facts a
# volunteer would tell a patient. Scheme facts are simplified for the demo.
HEALTH_DOCS = [
    ("phc_timings", "PHC outpatient timings are 9 AM to 4 PM, Monday to Saturday. Emergency care is available at all hours at the CHC or district hospital. Call 108 for an ambulance."),
    ("phc_documents", "For a PHC visit bring your Aadhaar card, ABHA health ID if you have one, old prescriptions and your medicines strip. Children need their vaccination card."),
    ("pmjay_cover", "Ayushman Bharat PM-JAY gives eligible families free hospital treatment up to 5 lakh rupees per family per year at empanelled hospitals. It covers hospital stays, surgery and medicines during admission."),
    ("vay_vandana", "Since October 2024 every citizen aged 70 or above can get the Ayushman Vay Vandana card under PM-JAY, whatever their income. Enrol through the Ayushman app or at an empanelled hospital or CSC with Aadhaar."),
    ("ayushman_card_how", "To get an Ayushman card, take Aadhaar and your ration card to the ASHA worker, a Common Service Centre or an empanelled hospital. The card is free."),
    ("vaccination", "Routine vaccination for children happens at the PHC or Anganwadi on fixed immunisation days, usually Wednesdays. Bring the mother-and-child protection card."),
    ("free_medicines", "Many common medicines, including BP and sugar tablets, are given free at the PHC under the free drugs service. Ask the pharmacist at the PHC counter."),
    ("teleconsult", "eSanjeevani is a free government teleconsultation service. The ASHA worker or Health and Wellness Centre can connect you to a doctor by video."),
    ("bp_care", "For people on BP tablets: take them at the same time every day, do not stop suddenly, reduce salt, and get BP checked at the PHC every month. This is general guidance, not a diagnosis."),
    ("sugar_care", "For people on sugar tablets: take them with food as the doctor said, check sugar at the PHC regularly, and see a doctor quickly if you feel very weak, sweaty or confused."),
]

RED_FLAGS = [
    "chest pain", "can't breathe", "cannot breathe", "breathing difficulty", "not breathing",
    "unconscious", "not waking", "fainted", "fits", "seizure", "heavy bleeding", "stroke",
    "face drooping", "snake bite", "poison", "severe burn", "accident",
    "ఛాతీ నొప్పి", "ఊపిరి", "స్పృహ", "सीने में दर्द", "सांस", "बेहोश",
]

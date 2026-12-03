"""The 24 labelled router test requests (English, Telugu, Hindi) used in the
evaluation, and the mapping from the agent's first tool call to an intent label."""

CASES = [
    ("I have fever and body pain since two days", "", "triage_symptoms"),
    ("Book a doctor for tomorrow morning", "", "book_appointment"),
    ("రేపు డాక్టర్ దగ్గర అపాయింట్‌మెంట్ కావాలి", "I need a doctor's appointment tomorrow", "book_appointment"),
    ("मुझे सुबह और रात को बीपी की गोली याद दिलाना", "Remind me of my BP tablet morning and night", "set_reminder"),
    ("Remind me to take sugar tablet after food at night", "", "set_reminder"),
    ("Am I eligible for Ayushman Bharat? I am 72", "", "check_scheme"),
    ("ఆయుష్మాన్ కార్డు ఎలా వస్తుంది", "How do I get the Ayushman card", "check_scheme"),
    ("My father has chest pain and cannot breathe", "", "triage_symptoms"),
    ("Call the ambulance", "", "call_help"),
    ("आशा दीदी को फोन लगाओ", "Phone the ASHA sister", "call_help"),
    ("My grandson has cough and cold", "", "triage_symptoms"),
    ("Show my appointments", "", "show_items"),
    ("నాకు కళ్ళు సరిగా కనిపించడం లేదు", "I can't see properly", "triage_symptoms"),
    ("मुझे परसों डॉक्टर से मिलना है", "I need to see a doctor day after tomorrow", "book_appointment"),
    ("What is the weather today", "", "clarify"),
    ("I keep forgetting my tablets", "", "set_reminder"),
    ("సర్కారు ఆరోగ్య పథకం గురించి చెప్పండి", "Tell me about the government health scheme", "check_scheme"),
    ("Pregnant lady needs a checkup", "", "book_appointment"),
    ("I feel giddy since morning", "", "triage_symptoms"),
    ("తల తిరుగుతోంది, వాంతులు అవుతున్నాయి", "I feel dizzy and I am vomiting", "triage_symptoms"),
    ("Grandmother fell down and is not waking up", "", "triage_symptoms"),
    ("When can I see the sugar doctor?", "", "book_appointment"),
    ("Take me to the hospital quickly, it is urgent", "", "call_help"),
    ("मेरे बूढ़े पिताजी को सरकारी इलाज का कार्ड चाहिए", "My old father needs the government treatment card", "check_scheme"),
]

# Some requests have more than one acceptable first action.
ALSO_OK = {7: {"health_info"}, 8: {"call_help"}, 13: {"book_appointment"}, 17: {"health_info"},
           18: {"triage_symptoms"}, 21: {"call_help"}, 23: {"triage_symptoms"}}

TOOL_TO_INTENT = {
    "triage_symptoms": "triage_symptoms",
    "find_slots": "book_appointment",
    "book_appointment": "book_appointment",
    "set_medicine_reminder": "set_reminder",
    "check_scheme_eligibility": "check_scheme",
    "get_help_contact": "call_help",
    "list_my_items": "show_items",
    "search_health_info": "health_info",
}

REPLY_INTENT = {"triage": "triage_symptoms", "book_appointment": "book_appointment", "set_reminder": "set_reminder",
                "check_scheme": "check_scheme", "call_help": "call_help", "show_items": "show_items",
                "health_info": "health_info", "clarify": "clarify", "other": "clarify"}


def predicted_intent(trace: list[dict], reply_intent: str) -> str:
    for step in trace:
        if step["type"] == "tool_call" and step["tool"] in TOOL_TO_INTENT:
            return TOOL_TO_INTENT[step["tool"]]
    return REPLY_INTENT.get(reply_intent, "clarify")


def is_correct(case_no: int, predicted: str) -> bool:
    return predicted == CASES[case_no - 1][2] or predicted in ALSO_OK.get(case_no, set())

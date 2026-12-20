FIELDS = [
    "patient_name",
    "gender",
    "age",
    "visit_date",
    "chief_complaint",
    "blood_pressure",
    "heart_rate",
    "temperature",
    "diagnosis",
    "medications",
    "follow_up_days",
]

EXTRACTION_PROMPT = """You are a clinical data extraction assistant.
Extract the following fields from the clinical note below and return ONLY a valid JSON object.
Do not add any explanation, markdown, or text outside the JSON.

Fields to extract:
- patient_name (string or null)
- gender (string: "Male" or "Female" or null)
- age (integer or null)
- visit_date (string in DD/MM/YYYY format or null)
- chief_complaint (string or null)
- blood_pressure (string in "systolic/diastolic" format or null)
- heart_rate (integer or null)
- temperature (float in Celsius or null)
- diagnosis (string or null)
- medications (list of strings — include drug name and dose only, e.g. "Amoxicillin 500mg")
- follow_up_days (integer — convert weeks/months to days, or null if not mentioned)

Rules:
- Return null for any field not clearly stated in the note
- Do not infer or guess values
- medications must be a list even if empty
- follow_up_days must be an integer (1 week = 7 days, 1 month = 30 days)

Clinical note:
{note}

Return only the JSON object:"""


def build_prompt(note_text):
    return EXTRACTION_PROMPT.format(note=note_text)

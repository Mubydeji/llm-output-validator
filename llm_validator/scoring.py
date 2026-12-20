"""Scores each extracted field against the ground truth.

Outcomes: correct, wrong, missing, hallucinated.
  missing       the model returned nothing for a field the note states
  hallucinated  the model returned something the note does not support
  wrong         the model returned a value that does not match the note
"""
import re

from .prompt import FIELDS

STRING_FIELDS = ["patient_name", "gender", "visit_date", "chief_complaint", "blood_pressure", "diagnosis"]
NUMERIC_FIELDS = ["age", "heart_rate", "follow_up_days"]


def _words(text):
    """Lower-case words with punctuation removed, so "Sepsis," matches "Sepsis"."""
    return set(re.findall(r"[a-z0-9]+", str(text).lower()))


def validate_string(extracted, truth):
    if truth is None and extracted is None:
        return "correct"
    if truth is None:
        return "hallucinated"
    if extracted is None:
        return "missing"
    truth_words = _words(truth)
    extracted_words = _words(extracted)
    if len(truth_words & extracted_words) / max(len(truth_words), 1) >= 0.5:
        return "correct"
    return "wrong"


def validate_numeric(extracted, truth, tolerance=1):
    if truth is None and extracted is None:
        return "correct"
    if truth is None:
        return "hallucinated"
    if extracted is None:
        return "missing"
    try:
        return "correct" if abs(float(extracted) - float(truth)) <= tolerance else "wrong"
    except (TypeError, ValueError):
        return "wrong"


def _drug_name(medication):
    words = str(medication).lower().split()
    return words[0] if words else ""


def validate_medications(extracted, truth):
    """Compare drug names (first word of each entry).

    missing       the note lists medicines and the model returned none
    hallucinated  every listed medicine was found, plus one the note does not list
                  (or the note lists none and the model returned some)
    wrong         some or all listed medicines were not found
    """
    if isinstance(extracted, str):
        extracted = [extracted]
    extracted = [m for m in (extracted or []) if _drug_name(m)]
    truth = truth or []
    if not truth and not extracted:
        return "correct"
    if not truth:
        return "hallucinated"
    if not extracted:
        return "missing"

    truth_names = [_drug_name(t) for t in truth]
    found = [n for n in truth_names if any(n in str(e).lower() for e in extracted)]
    extra = [e for e in extracted if not any(n in str(e).lower() for n in truth_names)]
    if len(found) < len(truth_names):
        return "wrong"
    return "hallucinated" if extra else "correct"


def validate_record(extracted, ground_truth):
    get = (lambda f: extracted.get(f)) if extracted else (lambda f: None)
    results = {}
    for field in STRING_FIELDS:
        results[field] = validate_string(get(field), ground_truth.get(field))
    for field in NUMERIC_FIELDS:
        results[field] = validate_numeric(get(field), ground_truth.get(field))
    results["temperature"] = validate_numeric(get("temperature"), ground_truth.get("temperature"), tolerance=0.2)
    results["medications"] = validate_medications(get("medications"), ground_truth.get("medications"))
    return {f: results[f] for f in FIELDS}

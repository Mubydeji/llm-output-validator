import pytest

from llm_validator.scoring import (
    validate_medications,
    validate_numeric,
    validate_record,
    validate_string,
)

TRUTH = ["Amlodipine 5mg", "Lisinopril 10mg"]


def test_string_cases():
    assert validate_string(None, None) == "correct"
    assert validate_string("x", None) == "hallucinated"
    assert validate_string(None, "x") == "missing"
    assert validate_string("Hypertensive heart disease", "Hypertensive heart disease") == "correct"
    assert validate_string("Sepsis, likely urinary source", "Sepsis") == "correct"
    assert validate_string("Malaria", "Hypertensive heart disease") == "wrong"


def test_numeric_tolerance():
    assert validate_numeric(45, 45) == "correct"
    assert validate_numeric(46, 45) == "correct"
    assert validate_numeric(47, 45) == "wrong"
    assert validate_numeric(37.2, 37.1, tolerance=0.2) == "correct"
    assert validate_numeric(37.5, 37.1, tolerance=0.2) == "wrong"
    assert validate_numeric(None, 45) == "missing"
    assert validate_numeric(45, None) == "hallucinated"
    assert validate_numeric(None, None) == "correct"
    assert validate_numeric("abc", 45) == "wrong"


@pytest.mark.parametrize(
    "extracted, truth, expected",
    [
        (["Amlodipine 5mg", "Lisinopril 10mg"], TRUTH, "correct"),
        (["amlodipine 5 mg once daily", "lisinopril 10mg"], TRUTH, "correct"),
        ([], [], "correct"),
        (None, [], "correct"),
        ([], TRUTH, "missing"),
        (None, TRUTH, "missing"),
        (["Aspirin 75mg"], [], "hallucinated"),
        (["Amlodipine 5mg", "Lisinopril 10mg", "Aspirin 75mg"], TRUTH, "hallucinated"),
        (["Amlodipine 5mg"], TRUTH, "wrong"),
        (["Aspirin 75mg"], TRUTH, "wrong"),
        (["Amlodipine 5mg", "Aspirin 75mg"], TRUTH, "wrong"),
    ],
)
def test_medications(extracted, truth, expected):
    assert validate_medications(extracted, truth) == expected


def test_medications_none_matched_is_wrong_not_missing():
    # The old rule scored this as "missing". The model did return medicines, so it is wrong.
    assert validate_medications(["Aspirin 75mg"], TRUTH) == "wrong"


def test_record_without_extraction_scores_every_stated_field_missing():
    truth = {"patient_name": "A B", "age": 5, "medications": ["Zinc 20mg"], "temperature": None}
    result = validate_record(None, truth)
    assert result["patient_name"] == "missing"
    assert result["age"] == "missing"
    assert result["medications"] == "missing"
    assert result["temperature"] == "correct"

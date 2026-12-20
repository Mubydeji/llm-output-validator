import json

import pytest

from llm_validator.client import DEFAULT_MODEL, FakeClient, GeminiClient, model_name
from llm_validator.parser import parse_json
from llm_validator.pipeline import evaluate, failures, load_notes, make_run, summarise
from llm_validator.prompt import FIELDS, build_prompt


@pytest.fixture(scope="module")
def notes():
    return load_notes()


def perfect_answers(notes):
    return {n["note"]: json.dumps(n["ground_truth"]) for n in notes}


def test_dataset_shape(notes):
    assert len(notes) == 20
    assert len({n["id"] for n in notes}) == 20
    assert all(set(n["ground_truth"]) == set(FIELDS) for n in notes)


def test_parser():
    assert parse_json('{"a": 1}') == ({"a": 1}, None)
    assert parse_json('```json\n{"a": 1}\n```') == ({"a": 1}, None)
    assert parse_json("no json here")[0] is None
    assert parse_json("{bad json}")[0] is None
    assert parse_json(None)[0] is None


def test_prompt_contains_note():
    assert "Chest pain today" in build_prompt("Chest pain today")


def test_perfect_model_scores_100(notes):
    run = make_run(FakeClient(perfect_answers(notes)), notes)
    s = summarise(evaluate(run["results"]))
    assert s["mean_score"] == 100.0
    assert s["perfect_notes"] == 20
    assert s["outcomes"] == {"correct": 220, "wrong": 0, "missing": 0, "hallucinated": 0}
    assert run["model"] == "fake" and run["run_at"] and len(run["prompt_sha256"]) == 64


def test_run_is_calling_every_note_once(notes):
    client = FakeClient(perfect_answers(notes))
    make_run(client, notes)
    assert len(client.calls) == 20


def test_unparseable_answer_scores_every_stated_field_missing(notes):
    answers = perfect_answers(notes)
    answers[notes[0]["note"]] = "Sorry, I cannot help."
    run = make_run(FakeClient(answers), notes)
    assert run["results"][0]["parse_error"] == "No JSON found in output"
    ev = evaluate(run["results"])
    assert ev[0]["score"] < 100
    assert all(v in ("missing", "correct") for v in ev[0]["fields"].values())


def test_failures_report_truth_and_model_value(notes):
    answers = perfect_answers(notes)
    bad = dict(notes[0]["ground_truth"], age=notes[0]["ground_truth"]["age"] + 10)
    answers[notes[0]["note"]] = json.dumps(bad)
    run = make_run(FakeClient(answers), notes)
    rows = failures(run["results"], evaluate(run["results"]))
    assert rows == [{"id": "CN001", "field": "age", "outcome": "wrong", "truth": 45, "model": 55}]


def test_model_is_set_by_environment(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    assert model_name() == DEFAULT_MODEL
    monkeypatch.setenv("LLM_MODEL", "gemini-3.5-flash-lite")
    assert model_name() == "gemini-3.5-flash-lite"


def test_gemini_client_needs_a_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        GeminiClient()


def test_a_failed_call_is_recorded_and_the_run_continues():
    from llm_validator.pipeline import run_extraction

    class Flaky:
        model = "fake"

        def extract(self, text):
            if text == "bad":
                raise RuntimeError("504 DEADLINE_EXCEEDED")
            return "{}"

    notes = [{"id": "A", "note": "bad", "ground_truth": {}}, {"id": "B", "note": "ok", "ground_truth": {}}]
    out = run_extraction(Flaky(), notes)
    assert out[0]["parsed"] is None and "model call failed" in out[0]["parse_error"]
    assert out[1]["parse_error"] is None


def test_failed_calls_are_not_scored():
    from llm_validator.pipeline import evaluate, summarise

    results = [
        {"id": "A", "parsed": None, "parse_error": "model call failed: ClientError: 429", "ground_truth": {}},
        {"id": "B", "parsed": {}, "parse_error": None, "ground_truth": {}},
    ]
    ev = evaluate(results)
    s = summarise(ev)
    assert s["call_failed"] == 1 and s["notes"] == 1
    assert ev[0]["score"] is None

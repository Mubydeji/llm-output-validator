import hashlib
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

from .parser import parse_json
from .prompt import EXTRACTION_PROMPT, FIELDS
from .scoring import validate_record

NOTES_PATH = Path(__file__).resolve().parent.parent / "data" / "notes.json"
OUTCOMES = ["correct", "wrong", "missing", "hallucinated"]


def load_notes(path=NOTES_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_extraction(client, notes):
    """Send every note to the model. A note that fails (call or parse) is kept, with its error."""
    results = []
    for record in notes:
        try:
            raw = client.extract(record["note"])
            parsed, error = parse_json(raw)
        except Exception as e:  # the call failed after its retries: keep going, and record why
            raw, parsed, error = "", None, f"model call failed: {type(e).__name__}: {e}"[:300]
        results.append({
            "id": record["id"],
            "raw_output": raw,
            "parsed": parsed,
            "parse_error": error,
            "ground_truth": record["ground_truth"],
        })
    return results


def make_run(client, notes):
    """One saved run: which model, when, which prompt, and every raw answer."""
    return {
        "model": client.model,
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "prompt_sha256": hashlib.sha256(EXTRACTION_PROMPT.encode()).hexdigest(),
        "results": run_extraction(client, notes),
    }


def evaluate(results):
    evaluations = []
    for r in results:
        if (r.get("parse_error") or "").startswith("model call failed"):
            # The model never answered (rate limit, timeout). That says nothing about the model, so it is not scored.
            evaluations.append({"id": r["id"], "fields": {f: "not_scored" for f in FIELDS}, "score": None, "call_failed": True})
            continue
        fields = validate_record(r["parsed"], r["ground_truth"])
        score = round(sum(v == "correct" for v in fields.values()) / len(FIELDS) * 100, 1)
        evaluations.append({"id": r["id"], "fields": fields, "score": score, "call_failed": False})
    return evaluations


def summarise(evaluations):
    call_failed = sum(e["call_failed"] for e in evaluations)
    evaluations = [e for e in evaluations if not e["call_failed"]]
    scores = [e["score"] for e in evaluations]
    outcomes = {o: sum(e["fields"][f] == o for e in evaluations for f in FIELDS) for o in OUTCOMES}
    field_accuracy = {
        f: round(sum(e["fields"][f] == "correct" for e in evaluations) / len(evaluations) * 100, 1)
        for f in FIELDS
    }
    return {
        "notes": len(evaluations),
        "call_failed": call_failed,
        "fields": len(evaluations) * len(FIELDS),
        "mean_score": round(statistics.mean(scores), 1),
        "median_score": statistics.median(scores),
        "perfect_notes": sum(s == 100 for s in scores),
        "outcomes": outcomes,
        "field_accuracy": field_accuracy,
    }


def failures(results, evaluations):
    """Every field that did not score correct, with the truth and what the model returned."""
    rows = []
    for r, e in zip(results, evaluations):
        if e["call_failed"]:
            continue
        for field, outcome in e["fields"].items():
            if outcome != "correct":
                rows.append({
                    "id": r["id"],
                    "field": field,
                    "outcome": outcome,
                    "truth": r["ground_truth"].get(field),
                    "model": (r["parsed"] or {}).get(field),
                })
    return rows

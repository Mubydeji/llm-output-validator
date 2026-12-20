"""Commands:
  python -m llm_validator rerun [--out FILE]   send the 20 notes to the model and save every answer (needs GEMINI_API_KEY)
  python -m llm_validator report FILE          score a saved run and print the summary and failures
"""
import argparse
import json
import re
import sys
from pathlib import Path

from .client import GeminiClient
from .pipeline import evaluate, failures, load_notes, make_run, summarise


def print_report(run):
    evaluations = evaluate(run["results"])
    s = summarise(evaluations)
    print(f"Model: {run['model']}   Run at: {run['run_at']}")
    print(f"Notes scored: {s['notes']}   Fields: {s['fields']}   Not scored (model call failed): {s['call_failed']}")
    print(f"Mean score: {s['mean_score']}%   Median: {s['median_score']}%   Perfect notes: {s['perfect_notes']}/{s['notes']}")
    print("Outcomes: " + ", ".join(f"{k} {v}" for k, v in s["outcomes"].items()))
    print("\nField accuracy:")
    for field, acc in sorted(s["field_accuracy"].items(), key=lambda kv: kv[1]):
        print(f"  {field:<18} {acc}%")
    rows = failures(run["results"], evaluations)
    print(f"\nFailures ({len(rows)}):")
    for r in rows:
        print(f"  {r['id']} {r['field']} [{r['outcome']}] truth={r['truth']!r} model={r['model']!r}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="llm_validator", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    rerun = sub.add_parser("rerun")
    rerun.add_argument("--out", help="where to save the run (default: data/results/<model>_<date>.json)")
    report = sub.add_parser("report")
    report.add_argument("file")
    args = p.parse_args(argv)

    if args.command == "report":
        print_report(json.loads(Path(args.file).read_text(encoding="utf-8")))
        return

    client = GeminiClient()
    run = make_run(client, load_notes())
    out = args.out or f"data/results/{re.sub(r'[^A-Za-z0-9.-]', '_', run['model'])}_{run['run_at'][:10]}.json"
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {out}\n")
    print_report(run)


if __name__ == "__main__":
    sys.exit(main())

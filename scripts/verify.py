#!/usr/bin/env python3
"""Recompute the exact status of every design, without solutions or solve traces.

    python3 scripts/verify.py [designs/foo.json ...] [--seconds 60] [--per-puzzle-seconds 10]

With no paths it checks everything in designs/. The report goes to work/verify.json.
Use it after changing the engine: every design that was unique must still be unique.
"""
import argparse
import hashlib
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.engine import VERSION, analyze, validate


def fingerprint(puzzle):
    return hashlib.sha256(json.dumps(puzzle, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def summary(puzzle, seconds):
    review = validate(puzzle)
    result = {"id": puzzle.get("id"), "title": puzzle.get("title"), "kind": puzzle.get("kind"),
              "inputHash": fingerprint(puzzle), "engineVersion": VERSION, "validation": review}
    if not review["ok"]:
        return {**result, "status": "invalid"}
    report = analyze(puzzle, seconds=max(0, seconds))
    for key in ("status", "solutionCountFound", "uniquenessProved", "searchExhausted", "terminatedBy", "elapsedSeconds", "statistics", "metrics"):
        result[key] = report[key]
    result["rootSolvedCells"] = report["rootPropagation"]["solvedCells"]
    result["rootPropagationComplete"] = report["rootPropagation"]["complete"]
    return result


def verify(paths, seconds=20, per_puzzle_seconds=3):
    start = time.monotonic()
    results = []
    for path in paths:
        try:
            puzzle = json.loads(path.read_text())
            row = summary(puzzle, min(per_puzzle_seconds, max(0, seconds-(time.monotonic()-start))))
        except (ValueError, OSError) as exc:
            row = {"status": "invalid", "error": str(exc)}
        try:
            row["file"] = str(path.resolve().relative_to(ROOT))
        except ValueError:
            row["file"] = str(path)
        results.append(row)
    counts = {}
    for row in results:
        counts[row["status"]] = counts.get(row["status"], 0)+1
    return {"schemaVersion": 1, "engineVersion": VERSION, "totalBudgetSeconds": seconds, "perPuzzleBudgetSeconds": per_puzzle_seconds,
            "elapsedSeconds": round(time.monotonic()-start, 6), "counts": counts, "results": results,
            "scope": "Recomputed exact-constraint status for the listed files. No solution grids or trace deductions are included. A budget-exhausted result remains unresolved. Machine propagation metrics are not human difficulty ratings."}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", type=pathlib.Path)
    parser.add_argument("--seconds", type=float, default=20)
    parser.add_argument("--per-puzzle-seconds", type=float, default=3, help="Per-puzzle cap within the total budget, default 3")
    parser.add_argument("--output", type=pathlib.Path, default=ROOT/"work"/"verify.json")
    args = parser.parse_args()
    if not 0 <= args.seconds <= 120:
        parser.error("--seconds must be between 0 and 120")
    if not 0 <= args.per_puzzle_seconds <= 120:
        parser.error("--per-puzzle-seconds must be between 0 and 120")
    paths = args.paths or sorted((ROOT/"designs").glob("*.json"))
    report = verify(paths, args.seconds, args.per_puzzle_seconds)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n")
    print(json.dumps({"output": str(args.output), "counts": report["counts"], "elapsedSeconds": report["elapsedSeconds"]}))
    return 2 if report["counts"].get("invalid") else 0


if __name__ == "__main__":
    raise SystemExit(main())

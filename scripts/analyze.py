#!/usr/bin/env python3
"""Analyze a canonical puzzle, retaining explicit validation and budget status."""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lab.engine import InvalidPuzzle, ablation, analyze, check_claim, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzle", type=pathlib.Path)
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--max-nodes", type=int, default=100000)
    parser.add_argument("--validate", action="store_true", help="Check the schema without solving")
    parser.add_argument("--claim", nargs=2, metavar=("CELL", "DIGIT"))
    parser.add_argument("--ablation", action="store_true", help="Remove up to 32 typed clues, sharing the time budget")
    parser.add_argument("--include-solutions", action="store_true", help="Include full solution grids (spoilers)")
    parser.add_argument("--output", type=pathlib.Path)
    args = parser.parse_args()
    try:
        puzzle = json.loads(args.puzzle.read_text())
        if args.validate:
            report = validate(puzzle)
        elif args.claim:
            report = check_claim(puzzle, args.claim[0], int(args.claim[1]), seconds=args.seconds, max_nodes=args.max_nodes)
            if not args.include_solutions:
                report.pop("counterexample", None)
        elif args.ablation:
            report = ablation(puzzle, seconds=args.seconds, max_nodes=args.max_nodes)
        else:
            report = analyze(puzzle, seconds=args.seconds, max_nodes=args.max_nodes)
            if not args.include_solutions:
                report.pop("solution", None)
                report.pop("solutions", None)
                report["solutionsHidden"] = True
        rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered)
        else:
            print(rendered, end="")
        return 0 if report.get("ok", True) else 2
    except (InvalidPuzzle, ValueError, OSError) as exc:
        print(json.dumps({"status": "invalid", "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

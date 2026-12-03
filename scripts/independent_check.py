#!/usr/bin/env python3
"""Second opinion on uniqueness from an independent Z3 encoding.

    python3 scripts/independent_check.py designs/foo.json [more.json ...] [--seconds 20]

The engine (lab/engine.py) and this check (lab/construction_z3.py) share schema
validation and nothing else. Each prints unique, multiple, unsatisfiable or
budget-exhausted. Exits nonzero when the two disagree or either is not unique.
Needs: pip install z3-solver
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.construction_z3 import verify  # noqa: E402
from lab.engine import analyze  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--seconds", type=float, default=20)
    args = parser.parse_args(argv)
    try:
        import z3  # noqa: F401
    except ImportError:
        raise SystemExit("This check needs Z3: pip install z3-solver")
    failed = False
    for path in args.paths:
        puzzle = json.loads(path.read_text())
        engine = analyze(puzzle, seconds=args.seconds)["status"]
        independent = verify(puzzle, seconds=args.seconds)
        agree = engine == independent["status"] == "unique"
        failed |= not agree
        print(json.dumps({"id": puzzle.get("id"), "engine": engine, "z3": independent["status"],
                          "solver": independent["solver"], "bothUnique": agree}))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

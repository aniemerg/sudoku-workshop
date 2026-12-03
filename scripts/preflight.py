#!/usr/bin/env python3
"""Fast construction preflight for one or more design files.

    python3 scripts/preflight.py designs/foo.json [more.json ...] [--seconds 5]
    python3 scripts/preflight.py designs/foo.json --no-solve --strict --json

Checks structure, composition budget, cage design, declared construction policy
and (optionally) exact satisfiability. Exits nonzero on definite errors; with
--strict, composition warnings also fail. This is a construction tool, not a
visual or editorial acceptance gate.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.preflight import assess  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('paths', nargs='+', help='Design JSON files (shell globs are expanded by the shell).')
    parser.add_argument('--seconds', type=float, default=5, help='Exact-search budget per puzzle (default 5).')
    parser.add_argument('--no-solve', action='store_true', help='Skip the exact search; structural checks only.')
    parser.add_argument('--strict', action='store_true', help='Treat warnings as failure.')
    parser.add_argument('--json', action='store_true', help='Print one JSON document instead of a table.')
    args = parser.parse_args(argv)
    if not args.no_solve and not 0 < args.seconds <= 120:
        parser.error('--seconds must be between 0 and 120. Use --no-solve to skip the search.')

    results, failed = [], False
    for name in args.paths:
        path = Path(name)
        try:
            puzzle = json.loads(path.read_text())
        except (OSError, ValueError) as exc:
            results.append({'id': str(path), 'ok': False,
                            'errors': [{'code': 'unreadable', 'message': str(exc)}], 'warnings': []})
            failed = True
            continue
        report = assess(puzzle, seconds=args.seconds, solve=not args.no_solve)
        report['file'] = str(path)
        results.append(report)
        if not report['ok'] or (args.strict and report['warnings']):
            failed = True

    if args.json:
        print(json.dumps({'results': results, 'ok': not failed}, indent=1))
    else:
        for report in results:
            solving = report.get('solving') or {}
            status = solving.get('status', 'not solved')
            composition = report.get('composition') or {}
            metrics = composition.get('metrics') or {}
            print(f"{report.get('file', report.get('id'))}: "
                  f"{'OK' if report['ok'] else 'ERROR'} · {status} · "
                  f"budget {'ok' if composition.get('withinBudget', True) else 'FLAGGED'} · "
                  f"givens {report.get('givenDigits', 0)} · "
                  f"families {metrics.get('conceptualFamilies', '?')} · "
                  f"empty {metrics.get('emptyCells', '?')} · "
                  f"root {solving.get('rootSolvedCells', '?')}")
            for item in report['errors']:
                print(f"  ERROR {item['code']}: {item['message']}")
            for item in report['warnings']:
                print(f"  warn  {item['code']}: {item['message']}")
        counts = sum(1 for r in results if r['ok'])
        print(f"\n{counts}/{len(results)} passed"
              + ('' if not failed else ' · at least one needs attention'))
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())

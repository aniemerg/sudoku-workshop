#!/usr/bin/env python3
"""Per-puzzle progress toward "play ready" (docs/play-ready.md).

    python3 scripts/play_ready.py                         # refresh tracker/play-ready.json and tracker/play-ready.md
    python3 scripts/play_ready.py --verify N [--seconds S]  # also run the uniqueness proof (S seconds each,
                                                            # default 10) for up to N designs without one
    python3 scripts/play_ready.py --next                  # refresh, then print every open next action
    python3 scripts/play_ready.py --set-aside ID --outcome parked|dropped|superseded --reason TEXT [--by ID]
    python3 scripts/play_ready.py --reopen ID

The tracker collects evidence that already exists. It never runs a model. A new
uniqueness proof needs --verify. Setting a puzzle aside holds its work; it does
not delete anything or change what the evidence says.
"""
import argparse
import glob
import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import engine  # noqa: E402
from lab.agent_board import basis_hash  # noqa: E402
from lab.pipeline import OUTCOMES, lifecycle, stage_counts  # noqa: E402

TRACKER = ROOT / "tracker"
CACHE = TRACKER / "proofs.json"
SET_ASIDE = TRACKER / "set-aside.json"
BOARD_CELLS = tuple(f"r{r}c{c}" for r in range(1, 10) for c in range(1, 10))
REQS = ["puzzle", "unique", "solution", "renders", "solve", "clean", "difficulty", "hints"]
LABEL = {"puzzle": "Finished", "unique": "Unique", "solution": "Solution", "renders": "Renders", "solve": "Solved",
         "clean": "No long T&E", "difficulty": "Difficulty", "hints": "5 hints"}


def checked_types():
    path = TRACKER / "render-checks.json"
    return {c["type"] for c in json.loads(path.read_text())["checks"]} if path.exists() else set()


def matches_basis(snapshot, expected_hash):
    return (isinstance(snapshot, dict) and {"grid", "constraints"} <= snapshot.keys()
            and basis_hash(snapshot) == expected_hash)


def valid_completed_board(model, board):
    return (isinstance(board, dict) and board.keys() == set(BOARD_CELLS)
            and all(type(digit) is int and 1 <= digit <= 9 for digit in board.values())
            and not model.validate([board[cell] for cell in BOARD_CELLS]))


def completed_solves(puzzle, runs):
    """Check edition identity and final digits without searching for a solution."""
    if not runs or not engine.validate(puzzle)["ok"]:
        return []
    expected_hash = basis_hash(puzzle)
    model = engine.Model(puzzle)
    return [(path, state) for path, state in runs
            if matches_basis(state.get("full"), expected_hash) and state["full"].get("id") == puzzle["id"]
            and valid_completed_board(model, state.get("board"))]


def atomic_write(path, text):
    """Readers see either the previous complete document or the new one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=path.name + ".tmp-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(text)
            stream.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--verify", type=int, default=0, metavar="N")
    parser.add_argument("--seconds", type=int, default=10, metavar="S")
    parser.add_argument("--next", action="store_true")
    change = parser.add_mutually_exclusive_group()
    change.add_argument("--set-aside", metavar="ID")
    change.add_argument("--reopen", metavar="ID")
    parser.add_argument("--outcome", choices=sorted(OUTCOMES))
    parser.add_argument("--by", metavar="ID")
    parser.add_argument("--reason")
    args = parser.parse_args(argv)
    if args.verify < 0 or args.seconds <= 0:
        parser.error("--verify must be nonnegative and --seconds must be positive")
    designs = []
    for path in sorted((ROOT / "designs").glob("*.json")):
        contents = path.read_bytes()
        designs.append((path, json.loads(contents), hashlib.sha256(contents).hexdigest()))
    design_ids = {p["id"] for _, p, _ in designs}
    aside = json.loads(SET_ASIDE.read_text()) if SET_ASIDE.exists() else {}
    if args.set_aside:
        if args.set_aside not in design_ids:
            parser.error(f"unknown puzzle: {args.set_aside}")
        if not args.outcome or not (args.reason or "").strip():
            parser.error("--set-aside needs --outcome and a nonempty --reason")
        if (args.outcome == "superseded") != bool(args.by) or (args.by and args.by not in design_ids):
            parser.error("--by names the replacing puzzle and is required for (only) --outcome superseded")
        aside[args.set_aside] = {"outcome": args.outcome, "reason": args.reason.strip(), **({"by": args.by} if args.by else {})}
        atomic_write(SET_ASIDE, json.dumps(aside, indent=1, sort_keys=True) + "\n")
    elif args.reopen:
        if aside.pop(args.reopen, None) is None:
            parser.error(f"{args.reopen} is not set aside")
        atomic_write(SET_ASIDE, json.dumps(aside, indent=1, sort_keys=True) + "\n")
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    cache_before = json.dumps(cache, sort_keys=True)
    checked = checked_types()
    runs = {}
    for path in sorted(glob.glob(str(ROOT / "playtest/runs/*/state.json"))):
        state = json.loads(Path(path).read_text())
        runs.setdefault(state["puzzleId"], []).append((path, state))
    rows, started, budget = [], time.time(), args.verify
    for path, p, digest in designs:
        pid = p["id"]
        row = {"id": pid, "title": p.get("title") or pid, "designSha256": digest,
               "givens": sum(c in "123456789" for line in p.get("grid", []) for c in line),
               "ruleTypes": sorted({c["type"] for c in p.get("constraints", [])}), "req": {}, "notes": {}}
        if pid in aside:
            row["setAside"] = aside[pid]
        req, notes = row["req"], row["notes"]
        req["puzzle"] = "yes" if p.get("title") and p.get("rules") and p.get("constraints") else "no"
        proof = cache.get(pid) if cache.get(pid, {}).get("sha") == digest else None
        if proof and proof["status"] == "budget-exhausted" and proof.get("seconds", 0) < args.seconds:
            proof = None   # retry an unfinished proof with the longer budget
        if not proof and budget > 0:
            budget -= 1
            try:
                result = engine.analyze(p, seconds=args.seconds)
                proof = {"sha": digest, "status": result["status"], "seconds": args.seconds,
                         "exhausted": bool(result.get("searchExhausted")), "engineVersion": engine.VERSION}
            except Exception as exc:  # unsupported rule or malformed sketch
                proof = {"sha": digest, "status": "error", "error": str(exc)[:120]}
            cache[pid] = proof
        unfinished = bool(proof) and proof["status"] == "budget-exhausted"
        req["unique"] = "todo" if not proof or unfinished else "yes" if proof["status"] == "unique" else "no"
        if unfinished:
            notes["unique"] = f"proof did not finish in {proof.get('seconds')}s; needs a longer run"
        elif proof and proof["status"] != "unique":
            notes["unique"] = proof.get("error") or proof["status"]
        solved = completed_solves(p, runs.get(pid, []))
        req["solution"] = "yes" if (proof and proof["status"] == "unique") or solved else "todo"
        unchecked = sorted(set(row["ruleTypes"]) - checked)
        req["renders"] = "yes" if not unchecked else "check"
        if unchecked:
            notes["renders"] = "rule type not yet checked: " + ", ".join(unchecked)
        req["solve"] = "yes" if solved else "todo"
        reviewed = [(path_, s) for path_, s in solved if (s.get("review") or {}).get("final")]

        def count_fails(path_):
            cp = Path(path_).parent / "chain-count.json"
            return 1 if cp.exists() and not json.loads(cp.read_text())["passes"] else 0
        best = sorted(reviewed, key=lambda item: (item[1]["review"]["final"]["readiness"] != "ready",
                                                  count_fails(item[0]), item[1]["reveals"]))
        if best:
            final = best[0][1]["review"]["final"]
            row["reviewedRun"] = str(Path(best[0][0]).parent.relative_to(ROOT))
            req["clean"] = "yes" if final["readiness"] == "ready" else "no"
            if final["readiness"] != "ready":
                notes["clean"] = final["readinessReasons"]
            count_path = Path(best[0][0]).parent / "chain-count.json"
            if req["clean"] == "yes" and count_path.exists():
                count = json.loads(count_path.read_text())
                row["longestSupposition"] = count["max"]
                if not count["passes"]:
                    req["clean"] = "no"
                    notes["clean"] = f"five-move rule: step(s) {count['failing']} too long or nested (longest {count['max']})"
            elif req["clean"] == "yes":
                req["clean"] = "todo"
                notes["clean"] = "editor passed the route but no supposition count is recorded (scripts/chain_count.py)"
            req["difficulty"], row["difficulty"] = "yes", final["difficulty"]
        else:
            req["clean"] = req["difficulty"] = "todo"
            ratings = [r for r in ((s.get("assessment") or {}).get("difficulty") for _, s in solved) if r]
            if ratings:
                row["difficulty"], notes["difficulty"] = min(ratings), "solver's own rating only; no editor estimate yet"
            if solved:
                row["fewestReveals"] = min(s["reveals"] for _, s in solved)
        hint_file = ROOT / "hints" / f"{pid}.json"
        req["hints"] = "todo"
        if hint_file.exists():
            h = json.loads(hint_file.read_text())
            current = h.get("designSha256") == digest and len(h.get("items") or []) == 5
            ok = current and (h.get("review") or {}).get("verdict") == "sound" and h.get("claimsChecked") is True
            req["hints"] = "yes" if ok else "draft"
            if not ok:
                notes["hints"] = ("written for an older version of the design" if not current else
                                  "claims not checked" if not h.get("claimsChecked") else
                                  "reviewer found a fault; needs rewriting" if (h.get("review") or {}).get("verdict") == "unsound"
                                  else "awaiting independent review")
            count_file = ROOT / "hints/chain-count" / f"{pid}.json"
            if ok and count_file.exists():
                hc = json.loads(count_file.read_text())
                if hc.get("hintsSha256") == hashlib.sha256(hint_file.read_bytes()).hexdigest() and not hc["passes"]:
                    req["hints"] = "draft"
                    notes["hints"] = f"five-move rule: hint(s) {hc['failing']} carry too long a supposition (longest {hc['max']})"
        row["done"] = sum(req[k] == "yes" for k in REQS)
        row["playReady"] = row["done"] == len(REQS)
        blockers = [k for k in REQS if req[k] == "no"]
        row["status"] = (row["setAside"]["outcome"] if pid in aside else "play ready" if row["playReady"] else
                         "blocked" if blockers else "in progress" if req["solve"] == "yes" else "not started")
        row["lifecycle"] = lifecycle(row)
        rows.append(row)
    if json.dumps(cache, sort_keys=True) != cache_before:
        atomic_write(CACHE, json.dumps(cache, indent=1, sort_keys=True) + "\n")
    order = {"play ready": 0, "in progress": 1, "blocked": 2, "not started": 3, "parked": 4, "superseded": 5, "dropped": 6}
    rows.sort(key=lambda r: (order[r["status"]], -r["done"], r["title"]))
    summary = {"designs": len(rows), **{s: sum(r["status"] == s for r in rows) for s in order},
               "stageCounts": stage_counts(rows), "checkedRuleTypes": sorted(checked),
               "uniquenessStillToProve": sum(r["req"]["unique"] == "todo" and not r.get("setAside") for r in rows)}
    atomic_write(TRACKER / "play-ready.json",
                 json.dumps({"definition": "docs/play-ready.md", "summary": summary, "puzzles": rows}, indent=1) + "\n")
    mark = {"yes": "✓", "no": "✗", "todo": "·", "check": "?", "draft": "~"}
    md = ["# Play-ready tracker", "", "Generated by `scripts/play_ready.py` from the definition in `docs/play-ready.md`. Do not edit by hand.", "",
          "✓ met · ✗ fails · · not done yet · ? rule type not yet checked in the renderer · ~ drafted, not reviewed", "",
          f"- Play ready: **{summary['play ready']}** of {len(rows)} designs",
          f"- In progress (solved, nothing failing): {summary['in progress']}",
          f"- Blocked (fails a requirement): {summary['blocked']}",
          f"- Not started (no complete recorded solve): {summary['not started']}",
          f"- Set aside: {summary['parked']} parked, {summary['superseded']} superseded, {summary['dropped']} dropped", ""]
    for status in order:
        group = [r for r in rows if r["status"] == status]
        if not group:
            continue
        md += [f"## {status.capitalize()} ({len(group)})", "",
               "| Puzzle | " + " | ".join(LABEL[k] for k in REQS) + " | Diff. | Next | Note |", "|---|" + "---|" * (len(REQS) + 3)]
        for r in group:
            note = "; ".join(f"{LABEL[k]}: {v}" for k, v in r["notes"].items())
            if r.get("setAside"):
                note = (f"replaced by {r['setAside']['by']}. " if r["setAside"].get("by") else "") + r["setAside"]["reason"]
            note = " ".join(note.split()).replace("|", "\\|")[:200]
            nxt = ", ".join(a["action"] for a in r["lifecycle"]["nextActions"])
            md.append(f"| [{r['title']}](../designs/{r['id']}.json) | " + " | ".join(mark[r["req"][k]] for k in REQS)
                      + f" | {r.get('difficulty', '')} | {nxt} | {note} |")
        md.append("")
    atomic_write(TRACKER / "play-ready.md", "\n".join(md).rstrip() + "\n")
    print(json.dumps({k: v for k, v in summary.items() if not isinstance(v, (list, dict))}))
    if args.next:
        for r in rows:
            for a in r["lifecycle"]["nextActions"]:
                print(f"{r['id']}: {a['action']} ({a['skill']}) - {a['reason']}")


if __name__ == "__main__":
    main(sys.argv[1:])

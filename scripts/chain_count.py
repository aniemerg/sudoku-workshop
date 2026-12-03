#!/usr/bin/env python3
"""Record the contradiction-length count for a reviewed run (rule: docs/contradiction-length.md).

    python3 scripts/chain_count.py record RUN_DIR '{"steps":[{"step":7,"moves":3,"nested":false,"options":1}], "by":"opus"}'
    python3 scripts/chain_count.py record-hints ID '{"steps":[{"step":4,"moves":2,"nested":false,"options":1}], "by":"opus"}'
    python3 scripts/chain_count.py list          # reviewed runs with no count yet
    python3 scripts/chain_count.py list-hints    # reviewed hint sets with no count yet

A run passes when every supposition carries at most 5 supposed digits, has no inner "if", and no cell or cage is
tested over more than 3 options. Steps with no supposition are left out; an empty list means none.
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LIMIT, MAX_OPTIONS = 5, 3

def rows():
    """Tracker rows for puzzles that are still being worked on."""
    data = json.loads((ROOT / "tracker/play-ready.json").read_text())
    return [r for r in data["puzzles"] if not r.get("setAside")]

def verdict(steps):
    bad = [s for s in steps if s["moves"] > LIMIT or s.get("nested") or (s.get("options", 1) > MAX_OPTIONS and s["moves"] >= 2)]
    return {"limit": LIMIT, "max": max([s["moves"] for s in steps], default=0), "nested": any(s.get("nested") for s in steps),
            "failing": [s["step"] for s in bad], "passes": not bad}

def main(argv):
    if argv[:1] == ["record"]:
        run = Path(argv[1]); run = run if run.is_absolute() or run.exists() else ROOT / run
        if not (run / "final-route.md").exists(): raise SystemExit(f"{run}: no final-route.md")
        data = json.loads(argv[2]); steps = data["steps"]
        for s in steps:
            if not isinstance(s.get("step"), int) or not isinstance(s.get("moves"), int): raise SystemExit(f"bad step entry: {s}")
        out = {"rule": "docs/contradiction-length.md", "by": data.get("by", ""), "steps": steps, **verdict(steps)}
        (run / "chain-count.json").write_text(json.dumps(out, indent=1) + "\n")
        print("recorded", run.name, "passes" if out["passes"] else f"FAILS at steps {out['failing']}", "max", out["max"])
    elif argv[:1] == ["record-hints"]:
        hp = ROOT / "hints" / f"{argv[1]}.json"
        if not hp.exists(): raise SystemExit(f"{argv[1]}: no saved hints")
        import hashlib
        data = json.loads(argv[2]); steps = data["steps"]
        for s in steps:
            if not isinstance(s.get("step"), int) or not 1 <= s["step"] <= 5 or not isinstance(s.get("moves"), int): raise SystemExit(f"bad entry (step is the hint number 1-5): {s}")
        out = {"rule": "docs/contradiction-length.md", "by": data.get("by", ""), "hintsSha256": hashlib.sha256(hp.read_bytes()).hexdigest(), "steps": steps, **verdict(steps)}
        d = ROOT / "hints/chain-count"; d.mkdir(parents=True, exist_ok=True)
        (d / f"{argv[1]}.json").write_text(json.dumps(out, indent=1) + "\n")
        print("recorded hints", argv[1], "passes" if out["passes"] else f"FAILS at hints {out['failing']}", "max", out["max"])
    elif argv[:1] == ["list-hints"]:
        for r in rows():
            if r["req"]["hints"] == "yes" and not (ROOT / "hints/chain-count" / f"{r['id']}.json").exists(): print(r["id"])
    elif argv[:1] == ["list"]:
        for r in rows():
            run = r.get("reviewedRun")
            if run and not (ROOT / run / "chain-count.json").exists(): print(run)
    else: raise SystemExit(__doc__)

if __name__ == "__main__":
    main(sys.argv[1:])

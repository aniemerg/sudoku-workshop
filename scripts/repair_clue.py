#!/usr/bin/env python3
"""Propose one or two extra clues for a design whose recorded solve stalled or needed long trial and error.

    repair_clue.py targeted RUN_DIR[:STEP,STEP] ...          clues exactly where a recorded solve stalled
                                                              (its reveals, plus the named long steps)
    repair_clue.py search ID [--max-clues 2] [--target 15]   no run to aim at: rank clues by a machine proxy
    repair_clue.py publish ID                                 write designs/repair-ID.json from the proposal

Both write a proposal to work/repair/ID.json. Given digits are never proposed unless
--max-givens allows them (a justified late rescue; see docs/process.md).

Candidates are read from the unique solution: Kropki dots, V/X marks, one- or
two-digit quadruple circles and parity marks, in positions that carry no such
mark already. Each is ranked by lab.effort.probe_profile, a machine proxy for
case-testing (not a human difficulty grade). The parent design is never edited.
A published repair still needs a blind solve, editor check, hints and review.
"""
import re
import argparse, copy, hashlib, itertools, json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import _vendor_verifier as V
from lab.engine import Model, Solver, analyze
from lab.effort import probe_profile

COLLECTION = "clue-repairs"
RULES = {
    "kropki-white": "Digits joined by a white dot differ by 1. Not all possible dots need be given.",
    "kropki-black": "Digits joined by a black dot are in a 1:2 ratio. Not all possible dots need be given.",
    "xv": "Digits joined by a V sum to 5; digits joined by an X sum to 10. Unmarked edges impose no restriction.",
    "quadruple": "Digits shown in a small quadruple circle occur in its four surrounding cells; repeated listed digits require repeated occurrences.",
    "even": "Shaded cell-centered squares contain even digits: 2, 4, 6 or 8. Unmarked cells have no even restriction.",
    "odd": "Shaded cell-centered circles contain odd digits: 1, 3, 5, 7 or 9. Unmarked cells have no odd restriction.",
}
RULE_KEYS = {"kropki-white": "white dot", "kropki-black": "black dot", "xv": " v ", "quadruple": "quadruple", "even": "even", "odd": "odd"}


def ref(r, c): return f"r{r+1}c{c+1}"


def candidates(puzzle, sol):
    cons = puzzle["constraints"]
    edges = {frozenset(c["cells"]) for c in cons if c["type"] in ("kropki-white", "kropki-black", "xv")}
    quads = {frozenset(c["cells"]) for c in cons if c["type"] == "quadruple"}
    marked = {x for c in cons if c["type"] in ("even", "odd") for x in c["cells"]}
    bulbs = {c.get("bulb") for c in cons if c["type"] == "arrow"} | {c["cells"][0] for c in cons if c["type"] == "thermo"}
    g = [[int(ch) for ch in row] for row in sol]
    for r in range(9):
        for c in range(9):
            for dr, dc in ((0, 1), (1, 0)):
                rr, cc = r+dr, c+dc
                if rr > 8 or cc > 8: continue
                cells = [ref(r, c), ref(rr, cc)]
                if frozenset(cells) in edges: continue
                a, b = g[r][c], g[rr][cc]
                if abs(a-b) == 1: yield {"type": "kropki-white", "cells": cells}
                if a == 2*b or b == 2*a: yield {"type": "kropki-black", "cells": cells}
                if a+b in (5, 10): yield {"type": "xv", "cells": cells, "sum": a+b}
    for r in range(8):
        for c in range(8):
            cells = [ref(r, c), ref(r, c+1), ref(r+1, c), ref(r+1, c+1)]
            if frozenset(cells) in quads: continue
            ds = sorted([g[r][c], g[r][c+1], g[r+1][c], g[r+1][c+1]])
            for n in (1, 2):
                for combo in sorted(set(itertools.combinations(ds, n))):
                    yield {"type": "quadruple", "cells": cells, "digits": list(combo)}
    for r in range(9):
        for c in range(9):
            if ref(r, c) in marked or ref(r, c) in bulbs: continue
            yield {"type": "even" if g[r][c] % 2 == 0 else "odd", "cells": [ref(r, c)]}


def with_clues(puzzle, clues):
    p = copy.deepcopy(puzzle)
    n = sum(str(c.get("id", "")).startswith("repair-") for c in p["constraints"])
    i = n
    for clue in clues:
        if clue["type"] == "given":
            cell = clue["cells"][0]; r, c = int(cell[1])-1, int(cell[3])-1
            row = p["grid"][r]; p["grid"][r] = row[:c] + str(clue["digit"]) + row[c+1:]
            continue
        i += 1
        p["constraints"].append({"id": f"repair-{i}", **clue})
    return p


def root_score(puzzle):
    model = Model(puzzle)
    solver = Solver(model, seconds=20, max_nodes=10**6)
    try:
        d = solver.propagate(list(model.domains))
    except V.Contradiction:
        return None
    return (sum(V.singleton(m) for m in d), -sum(len(V.DIGITS[m]) for m in d))


def search(pid, max_clues, target, shortlist, budget, extend=False):
    start = time.time()
    puzzle = json.loads((ROOT / f"designs/{pid}.json").read_text())
    base = analyze(puzzle, seconds=45, max_nodes=10**6)
    if base["status"] != "unique": raise SystemExit(f"{pid}: parent is {base['status']}")
    sol = base["solution"]
    fams = {c["type"] for c in puzzle["constraints"]}
    chosen, history = [], [{"clues": [], "profile": probe_profile(puzzle, seconds=30)}]
    prev = ROOT / f"work/repair/{pid}.json"
    if extend and prev.exists():
        old = json.loads(prev.read_text())
        chosen, history = old["clues"], old["history"]
        max_clues = len(chosen) + 1
    for _ in range(max_clues - len(chosen)):
        cur = with_clues(puzzle, chosen)
        if history[-1]["profile"].get("probeEliminations", 999) <= target and history[-1]["profile"]["solved"]: break
        scored = []
        for cand in candidates(cur, sol):
            if time.time()-start > budget: break
            s = root_score(with_clues(cur, [cand]))
            if s is not None: scored.append((s, cand["type"] in fams, cand))
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        best = None
        for s, own, cand in scored[:shortlist]:
            if time.time()-start > budget*1.5: break
            prof = probe_profile(with_clues(cur, [cand]), seconds=20)
            if not prof["solved"]: continue
            key = (prof["probeEliminations"], not own, -prof["rootSolved"])
            if best is None or key < best[0]: best = (key, cand, prof)
        if best is None: break
        chosen.append(best[1]); history.append({"clues": copy.deepcopy(chosen), "profile": best[2]})
    out = {"schemaVersion": 1, "parentId": pid, "parentSha256": hashlib.sha256((ROOT / f"designs/{pid}.json").read_bytes()).hexdigest(),
           "target": target, "clues": chosen, "history": history, "seconds": round(time.time()-start, 1),
           "note": "probe counts are a machine proxy for case-testing, not a human difficulty grade"}
    (ROOT / "work/repair").mkdir(parents=True, exist_ok=True)
    (ROOT / f"work/repair/{pid}.json").write_text(json.dumps(out, indent=1))
    print(pid, "base", history[0]["profile"].get("probeEliminations"), "->", history[-1]["profile"].get("probeEliminations"),
          [(c["type"], c["cells"], c.get("digits", c.get("sum", ""))) for c in chosen], out["seconds"])


def decided(puzzle, board, targets, sol, probe=False):
    """True when plain clue propagation from this board position fixes every target cell."""
    model = Model(puzzle)
    d = list(model.domains)
    for cell, digit in board.items():
        d[V.cell(cell)] = 1 << int(digit)
    solver = Solver(model, seconds=20, max_nodes=10**6)
    try:
        d = solver.propagate(d)
    except V.Contradiction:
        return None
    if not all(V.singleton(d[V.cell(t)]) for t in targets):
        if not probe:
            return None
        # second tier: every other candidate of a target cell is refuted by propagation alone
        for t in targets:
            i = V.cell(t)
            for digit in V.DIGITS[d[i]]:
                if V.singleton(d[i]): break
                trial = list(d); trial[i] = 1 << digit
                try:
                    solver.propagate(trial)
                except V.Contradiction:
                    d[i] &= ~(1 << digit)
                    try:
                        d = solver.propagate(d)
                    except V.Contradiction:
                        return None
            if not V.singleton(d[i]):
                return None
    return sum(V.singleton(m) for m in d)


def near(clue, targets):
    pts = [(int(t[1]), int(t[3])) for t in targets]
    return any(abs(int(c[1])-r) <= 1 and abs(int(c[3])-k) <= 1 for c in clue["cells"] for r, k in pts)


ORDER = ["kropki-white", "kropki-black", "xv", "odd", "even", "quadruple"]


def targeted(run_dir, steps, max_clues, limit=45, max_givens=0, prefer_givens=False):
    """Add clues exactly where a recorded solve stalled (its reveals, plus any named long steps)."""
    state = json.loads((Path(run_dir) / "state.json").read_text())
    pid = state["puzzleId"]
    puzzle = json.loads((ROOT / f"designs/{pid}.json").read_text())
    base = analyze(puzzle, seconds=45, max_nodes=10**6)
    if base["status"] != "unique": raise SystemExit(f"{pid}: parent is {base['status']}")
    sol = base["solution"]
    fams = {c["type"] for c in puzzle["constraints"]}
    board, clues, holes, failed = {}, [], [], None
    deadline = time.time() + limit
    for e in state["log"]:
        hole = None
        if e["kind"] == "reveal": hole = [e["cell"]]
        elif e["kind"] == "step" and e.get("n") in steps and e.get("cells"): hole = list(e["cells"])
        if hole:
            cur = with_clues(puzzle, clues)
            if prefer_givens and sum(c["type"] == "given" for c in clues) < max_givens and (e["kind"] == "reveal" or decided(cur, board, hole, sol) is None):
                cell = hole[0]
                given = {"type": "given", "cells": [cell], "digit": int(sol[int(cell[1])-1][int(cell[3])-1])}
                clues.append(given)
                holes.append({"hole": hole, "filled": len(board), "clue": given, "tier": "given-digit-preferred"})
            elif decided(cur, board, hole, sol) is None:
                options, tier = [], None
                # direct propagation first, then "each rival digit of the stalled cell dies by propagation";
                # nearby clues first, anywhere on the grid only if none works
                for probe, wide in ((False, False), (False, True), (True, False), (True, True)):
                    if probe and not options and decided(cur, board, hole, sol, probe=True) is not None:
                        tier = "already-short-split"; break
                    for cand in candidates(cur, sol):
                        if near(cand, hole) == wide: continue
                        if time.time() > deadline: break
                        got = decided(with_clues(cur, [cand]), board, hole, sol, probe=probe)
                        if got is None: continue
                        touches = any(c in hole for c in cand["cells"])
                        size = len(cand.get("digits", [])) if cand["type"] == "quadruple" else 0
                        options.append(((cand["type"] not in fams, not touches, size, ORDER.index(cand["type"]), got), cand))
                    if options:
                        tier = ("short-split" if probe else "direct") + ("-far" if wide else ""); break
                if tier == "already-short-split":
                    holes.append({"hole": hole, "filled": len(board), "clue": None, "tier": tier})
                elif (not options or sum(c["type"] != "given" for c in clues) >= max_clues) and sum(c["type"] == "given" for c in clues) < max_givens:
                    cell = hole[0]
                    given = {"type": "given", "cells": [cell], "digit": int(sol[int(cell[1])-1][int(cell[3])-1])}
                    clues.append(given)
                    holes.append({"hole": hole, "filled": len(board), "clue": given, "tier": "given-digit"})
                elif not options or sum(c["type"] != "given" for c in clues) >= max_clues:
                    failed = {"hole": hole, "filled": len(board), "reason": ("search time limit" if time.time() > deadline else "no single clue decides it") if not options else "clue limit reached"}
                    break
                else:
                    options.sort(key=lambda x: x[0])
                    clues.append(options[0][1])
                    holes.append({"hole": hole, "filled": len(board), "clue": options[0][1], "alternatives": len(options)-1, "tier": tier})
            else:
                holes.append({"hole": hole, "filled": len(board), "clue": None})
        if e["kind"] == "reveal": board[e["cell"]] = e["digit"]
        elif e.get("cells"): board.update(e["cells"])
    out = {"schemaVersion": 1, "parentId": pid, "parentSha256": hashlib.sha256((ROOT / f"designs/{pid}.json").read_bytes()).hexdigest(),
           "method": "targeted", "sourceRun": str(Path(run_dir)), "longSteps": sorted(steps), "clues": [] if failed else clues,
           "holes": holes, "failed": failed, "history": [],
           "note": "each clue was chosen because, at the board position where the recorded solve stalled, plain clue propagation then fixes the stalled cell"}
    (ROOT / "work/repair").mkdir(parents=True, exist_ok=True)
    (ROOT / f"work/repair/{pid}.json").write_text(json.dumps(out, indent=1))
    print(pid, "FAILED " + json.dumps(failed) if failed else "ok", [(c["type"], c["cells"], c.get("digits", c.get("sum", c.get("digit", "")))) for c in clues],
          "holes", len(holes), flush=True)


def publish(pid):
    prop = json.loads((ROOT / f"work/repair/{pid}.json").read_text())
    if not prop["clues"]: raise SystemExit(f"{pid}: no clue proposed")
    parent = json.loads((ROOT / f"designs/{pid}.json").read_text())
    p = with_clues(parent, prop["clues"])
    m = re.match(r"repair(\d*)-(.*)", pid)
    second = bool(m)
    gen = (int(m.group(1) or 1) + 1) if m else 1
    p["id"] = f"repair{gen}-{m.group(2)}" if second else f"repair-{pid}"
    p["title"] = parent["title"] if second else f"{parent['title']} · Signposted"
    for clue in prop["clues"]:
        t = clue["type"]
        if t == "given": continue
        if not any(RULE_KEYS[t] in r.lower() for r in p["rules"]):
            p["rules"].append(RULES[t])
    d = p.setdefault("design", {})
    d.update(editionOf=pid, edition=f"clue-repair-{gen}", collection=COLLECTION)
    d.pop("collectionOrder", None)
    added_givens = sum(c["type"] == "given" for c in prop["clues"])
    if added_givens:
        d["givens"] = sum(ch != "." for row in p["grid"] for ch in row)
        if isinstance(d.get("numericBudget"), dict): d["numericBudget"]["givenDigits"] = d["givens"]
    p["provenance"] = {"origin": "Clue-repair edition of an existing design; the parent is preserved unchanged.",
                       "generator": "scripts/repair_clue.py", "parentId": pid, "parentSha256": prop["parentSha256"],
                       "addedClues": prop["clues"], "machineProxy": prop.get("history"), "repairHoles": prop.get("holes"), "sourceRun": prop.get("sourceRun"),
                       "method": "Added clue(s) read from the parent's unique solution, placed where a recorded blind solve stalled so that plain clue propagation then fixes the stalled cell. " + (f"{added_givens} given digit(s) added where no clue would do (a justified late rescue; see docs/process.md)" if added_givens else "No given digit added") + "; no existing clue moved or removed.",
                       "parentProvenance": parent.get("provenance")}
    check = analyze(p, seconds=45, max_nodes=10**6)
    if check["status"] != "unique" or check["solution"] != analyze(parent, seconds=45, max_nodes=10**6)["solution"]:
        raise SystemExit(f"{pid}: repaired edition is not unique with the parent's solution")
    (ROOT / f"designs/{p['id']}.json").write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n")
    print("wrote", p["id"])


UNITS = ([[r*9+c for c in range(9)] for r in range(9)] + [[r*9+c for r in range(9)] for c in range(9)]
         + [[(br*3+r)*9+bc*3+c for r in range(3) for c in range(3)] for br in range(3) for bc in range(3)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["search", "publish", "targeted"]); ap.add_argument("ids", nargs="+")
    ap.add_argument("--max-clues", type=int, default=2); ap.add_argument("--target", type=int, default=15)
    ap.add_argument("--shortlist", type=int, default=10); ap.add_argument("--budget", type=float, default=70)
    ap.add_argument("--max-givens", type=int, default=0, help="allow up to N given digits where no clue decides the stalled cell")
    ap.add_argument("--prefer-givens", action="store_true", help="place a given at each stalled cell without searching for a clue first")
    ap.add_argument("--extend", action="store_true", help="add one more clue to an existing proposal")
    a = ap.parse_args()
    if a.cmd == "targeted":
        for item in a.ids:
            run, _, st = item.partition(":")
            try:
                targeted(run, {int(x) for x in st.split(",") if x}, a.max_clues, max_givens=a.max_givens, prefer_givens=a.prefer_givens)
            except SystemExit as e:
                print("SKIP", e)
        sys.exit(0)
    for pid in a.ids:
        try:
            search(pid, a.max_clues, a.target, a.shortlist, a.budget, a.extend) if a.cmd == "search" else publish(pid)
        except SystemExit as e:
            print("SKIP", e)

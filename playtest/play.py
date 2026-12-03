#!/usr/bin/env python3
"""The simple blind-play tool that play_steps.py builds on.

A tester (human or agent) sees only the public puzzle: rules, typed clues and
the board. Placements are checked immediately: a wrong digit is rejected and
counted. When stuck, the tester asks for a hint, which reveals one digit. Every
attempt therefore ends with a complete grid, and

    assistance = hints + 2 * wrong placements

is a graded score even on puzzles the tester could never finish unaided.

    play.py init RUN_DIR DESIGN.json     (operator only; stores the solution)
    play.py RUN_DIR show                 rules, clues and board
    play.py RUN_DIR cands                row/column/box candidates only
    play.py RUN_DIR place r1c1=5 ...     checked placements
    play.py RUN_DIR hint                 reveal one digit
    play.py summary RUN_DIR [...]        operator: score finished runs
    play.py baseline [DESIGN.json ...]   operator: propagation-only solver score
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import engine  # noqa: E402

PUBLIC = ("rules", "grid", "constraints")
WRONG_WEIGHT = 2


def cells():
    return [f"r{r}c{c}" for r in range(1, 10) for c in range(1, 10)]


def board_of(puzzle):
    return {f"r{r+1}c{c+1}": int(v) for r, row in enumerate(puzzle["grid"])
            for c, v in enumerate(row) if v in "123456789"}


def with_board(puzzle, board):
    child = {k: v for k, v in puzzle.items() if k != "grid"}
    child["grid"] = ["".join(str(board.get(f"r{r}c{c}", ".")) for c in range(1, 10)) for r in range(1, 10)]
    return child


def pick_hint(puzzle, board, solution):
    """Prefer a cell plain propagation already forces; otherwise the tightest cell."""
    result = engine.analyze(with_board(puzzle, board), seconds=10, max_nodes=0)
    domains = result["rootDomains"]
    for step in result["steps"]:
        if len(step["after"]) == 1 and step["cell"] not in board:
            return step["cell"], "forced-by-propagation"
    open_cells = [c for c in cells() if c not in board]
    best = min(open_cells, key=lambda c: (len(domains.get(c, range(9))), c))
    return best, "tightest-cell"


def machine_assistance(puzzle, solution):
    """Hints a propagation-only solver needs: a free, deterministic baseline."""
    board, hints = board_of(puzzle), 0
    while len(board) < 81:
        result = engine.analyze(with_board(puzzle, board), seconds=10, max_nodes=0)
        solved = {c: d[0] for c, d in result["rootDomains"].items() if len(d) == 1}
        if len(solved) > len(board):
            board.update(solved)
            continue
        open_cells = [c for c in cells() if c not in board]
        cell = min(open_cells, key=lambda c: (len(result["rootDomains"][c]), c))
        board[cell] = solution[cell]
        hints += 1
    return hints


def solve(puzzle):
    result = engine.analyze(puzzle, seconds=60, max_nodes=5_000_000)
    if result["status"] != "unique":
        raise SystemExit(f"{puzzle['id']}: not proved unique ({result['status']})")
    solution = result["solution"]
    if isinstance(solution, list):
        solution = {f"r{r+1}c{c+1}": int(v) for r, row in enumerate(solution) for c, v in enumerate(row)}
    return {k: int(v) for k, v in solution.items()}


def load(run):
    return json.loads((run / "state.json").read_text())


def save(run, state):
    temp = run / "state.json.tmp"
    temp.write_text(json.dumps(state, indent=1))
    temp.replace(run / "state.json")


def log(state, kind, **extra):
    state["log"].append({"t": round(time.time(), 2), "kind": kind, "filled": len(state["board"]), **extra})


def render(state):
    board = state["board"]
    lines = ["     c1 c2 c3   c4 c5 c6   c7 c8 c9"]
    for r in range(1, 10):
        row = [str(board.get(f"r{r}c{c}", ".")) for c in range(1, 10)]
        lines.append(f"r{r}    " + "   ".join("  ".join(row[i:i+3]) for i in (0, 3, 6)))
        if r in (3, 6):
            lines.append("")
    return "\n".join(lines)


def show(state):
    p = state["public"]
    print("RULES")
    for rule in p["rules"]:
        print(" -", rule)
    print("\nCLUES (cells are listed in path order; rNcM = row N, column M, r1c1 is top-left)")
    for con in p["constraints"]:
        extra = {k: v for k, v in con.items() if k not in ("id", "type", "cells")}
        print(f" - {con['type']:13s} {' '.join(con['cells'])}" + (f"   {json.dumps(extra)}" if extra else ""))
    print("\nBOARD")
    print(render(state))
    print(f"\n{len(state['board'])}/81 filled · hints used {state['hints']} · wrong placements {state['wrong']}")


def cands(state):
    board = state["board"]
    print("Row/column/box candidates only (variant clues are NOT applied):")
    for cell in cells():
        if cell in board:
            continue
        r, c = int(cell[1]), int(cell[3])
        seen = {board.get(f"r{r}c{k}") for k in range(1, 10)} | {board.get(f"r{k}c{c}") for k in range(1, 10)}
        br, bc = (r-1)//3*3, (c-1)//3*3
        seen |= {board.get(f"r{br+i}c{bc+j}") for i in (1, 2, 3) for j in (1, 2, 3)}
        print(f" {cell}: {''.join(str(d) for d in range(1, 10) if d not in seen)}")


def main(argv):
    if not argv or (len(argv) < 2 and argv[0] != "baseline"):
        raise SystemExit(__doc__)
    if argv[0] == "init":
        run, puzzle = Path(argv[1]), json.loads(Path(argv[2]).read_text())
        run.mkdir(parents=True, exist_ok=False)
        state = {"puzzleId": puzzle["id"], "public": {k: puzzle[k] for k in PUBLIC}, "full": puzzle,
                 "solution": solve(puzzle), "board": board_of(puzzle), "givens": len(board_of(puzzle)),
                 "hints": 0, "wrong": 0, "log": []}
        log(state, "init")
        save(run, state)
        return print("ready", run)
    if argv[0] == "summary":
        for path in argv[1:]:
            s = load(Path(path))
            times = [e["t"] for e in s["log"]]
            print(json.dumps({"run": Path(path).name, "puzzle": s["puzzleId"], "filled": len(s["board"]),
                              "hints": s["hints"], "wrong": s["wrong"],
                              "assistance": s["hints"] + WRONG_WEIGHT * s["wrong"],
                              "commands": len(s["log"]) - 1, "minutes": round((times[-1] - times[0]) / 60, 1)}))
        return
    if argv[0] == "baseline":
        paths = [Path(a) for a in argv[1:]] or sorted((ROOT / "designs").glob("*.json"))
        for path in paths:
            puzzle = json.loads(path.read_text())
            try:
                print(json.dumps({"puzzle": puzzle["id"], "givens": len(board_of(puzzle)),
                                  "machineHints": machine_assistance(puzzle, solve(puzzle))}), flush=True)
            except (SystemExit, Exception) as exc:  # sketches and multi-solution drafts
                print(json.dumps({"puzzle": puzzle.get("id"), "error": str(exc)[:80]}), flush=True)
        return
    run, command = Path(argv[0]), argv[1]
    state = load(run)
    if command == "show":
        log(state, "show")
        show(state)
    elif command == "cands":
        log(state, "cands")
        cands(state)
    elif command == "place":
        for item in argv[2:]:
            cell, _, digit = item.partition("=")
            if cell not in state["solution"] or digit not in list("123456789"):
                print(f"{item}: use the form r4c7=5")
            elif cell in state["board"]:
                print(f"{cell}: already filled with {state['board'][cell]}")
            elif state["solution"][cell] == int(digit):
                state["board"][cell] = int(digit)
                log(state, "place", cell=cell, digit=int(digit))
                print(f"{cell}={digit}: accepted")
            else:
                state["wrong"] += 1
                log(state, "wrong", cell=cell, digit=int(digit))
                print(f"{cell}={digit}: REJECTED (wrong; counted against you)")
        print(f"{len(state['board'])}/81 filled" + (" · COMPLETE" if len(state["board"]) == 81 else ""))
    elif command == "hint":
        if len(state["board"]) == 81:
            print("Already complete.")
        else:
            cell, basis = pick_hint(state["full"], state["board"], state["solution"])
            state["board"][cell] = state["solution"][cell]
            state["hints"] += 1
            log(state, "hint", cell=cell, digit=state["solution"][cell], basis=basis)
            print(f"HINT: {cell}={state['solution'][cell]} (now placed). {len(state['board'])}/81 filled")
    else:
        raise SystemExit("commands: show | cands | place r1c1=5 ... | hint")
    save(run, state)


if __name__ == "__main__":
    main(sys.argv[1:])

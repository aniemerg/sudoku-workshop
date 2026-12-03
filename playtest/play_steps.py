#!/usr/bin/env python3
"""Step-by-step blind solve tool.

A solver sees only the public puzzle and records how it actually solves it:
small steps, each with one checkable reason. Every digit is checked as it is
entered, so a grid solved privately cannot be entered in bulk. An editor then
reviews the same record. Opening hints are written later from the reviewed
route by scripts/hints.py.

    play_steps.py init RUN_DIR DESIGN.json [TESTER] [--no-marks] [--idle-limit N]
                       [--reuse-solution-run RUN]     reuse a witness with a current cached uniqueness proof
                                                      operator only; stores the solution.
                                                      The solver gets the human player's pencil tools (centre marks,
                                                      corner marks, colours) unless --no-marks is given
    play_steps.py RUN_DIR guide                       print the solver guide (TESTER.md)
    play_steps.py RUN_DIR editor-guide                print the editor guide (EDITOR.md)
    play_steps.py RUN_DIR show                        rules, reading notes, clues, board
    play_steps.py RUN_DIR cands                       row/column/box candidates only
    play_steps.py RUN_DIR step   < JSON               1-4 reasoned placements with one reason
    play_steps.py RUN_DIR fill r1c1=5 ...             plain sudoku singles only, no text
    play_steps.py RUN_DIR reveal < JSON               stuck: harness places one digit
    play_steps.py RUN_DIR finish < JSON               closing assessment; writes route.md
    play_steps.py RUN_DIR route [FROM TO] [--compact] reviewer: rules, clues and the recorded route with boards
    play_steps.py RUN_DIR review-step < JSON          reviewer: verdict (and a corrected reason in route mode)
    play_steps.py RUN_DIR review-reveal < JSON        reviewer: proof (or "unproved") for a digit the solver had revealed
    play_steps.py RUN_DIR review-finish < JSON        reviewer: closing assessment; writes final-route.md
    play_steps.py summary RUN_DIR [...]               operator: one JSON line per run
    play_steps.py export RUN_DIR [...]                operator: rewrite route.md

step JSON:    {"cells": {"r4c7": 5}, "reason": "..."}   (an optional hypothesis resets the idle count)
reveal JSON:  {"stuck": "...", "tried": "..."}
finish JSON:  {"difficulty": 1-10, "difficultyReasons": "...", "tedium": 1-5,
               "enjoyment": 1-5, "hardestPoint": "...", "unusedOrConfusing": "..."}

A wrong step is rejected whole and counted. Each accepted step records, without
showing the tester, whether plain propagation already forced each placed cell.
Reveals are a fallback so the rest of the route still gets hints; they are
logged as reveals, never as hints. Self-ratings are opinions, not calibration.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from lab import engine  # noqa: E402
import play as base  # noqa: E402

MAX_STEP_CELLS = 4
MAX_FILL_CELLS = 20
MIN_TEXT = 25
DEFAULT_IDLE_LIMIT = 2
WRONG_WEIGHT = 2
DIGITS = "123456789"

READING = {
    "thermo": "thermo: the first listed cell is the bulb; digits increase along the listed order.",
    "arrow": "arrow: the \"bulb\" cell is the circle; its digit equals the sum of the listed shaft cells.",
    "between": "between: the first and last listed cells are the two endpoint circles.",
    "zipper": "zipper: the MIDDLE listed cell is the hollow centre circle. Its digit is not printed; it is an ordinary unknown cell.",
    "palindrome": "palindrome: the listed cells read the same from either end (first = last, second = second-last, ...).",
    "killer": "killer: the cage total is the \"sum\" value.",
    "nonrepeat": "nonrepeat: a cage with no total; its digits do not repeat.",
    "quadruple": "quadruple: the \"digits\" values must appear among the four listed cells.",
    "xv": "xv: \"sum\" 5 is a V, \"sum\" 10 is an X, between the two listed cells.",
    "odd": "odd: each listed cell separately holds an odd digit.",
    "even": "even: each listed cell separately holds an even digit.",
    "diagonal": "diagonal: digits do not repeat along the listed diagonal.",
    "kropki-white": "kropki-white: a white dot between the two listed cells.",
    "kropki-black": "kropki-black: a black dot between the two listed cells.",
}
PATH_NOTE = "{}: one line, cells in path order."


def load(run):
    return json.loads((run / "state.json").read_text())


def reuse_solution(puzzle, puzzle_bytes, source_run):
    """Reuse only a validated witness; the current puzzle's cache proves uniqueness."""
    cache_path = ROOT / "tracker/proofs.json"
    digest = hashlib.sha256(puzzle_bytes).hexdigest()
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot reuse solution: unable to read uniqueness proof cache: {exc}")
    proof = cache.get(puzzle["id"]) if isinstance(cache, dict) else None
    if (not isinstance(proof, dict) or proof.get("sha") != digest
            or proof.get("status") != "unique" or proof.get("exhausted") is not True):
        raise SystemExit("Cannot reuse solution: need a unique, exhausted=true proof in "
                         "tracker/proofs.json for the exact current puzzle file SHA256.")
    validation = engine.validate(puzzle)
    if not validation["ok"]:
        raise SystemExit("Cannot reuse solution: invalid current puzzle: " + "; ".join(validation["errors"]))
    source_path = (Path(source_run) / "state.json").resolve()
    try:
        source_bytes = source_path.read_bytes()
        source = json.loads(source_bytes)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot reuse solution: unable to read source state: {exc}")
    solution = source.get("solution") if isinstance(source, dict) else None
    cells = base.cells()
    if (not isinstance(solution, dict) or set(solution) != set(cells)
            or any(type(digit) is not int or not 1 <= digit <= 9 for digit in solution.values())):
        raise SystemExit("Cannot reuse solution: source witness must contain exactly 81 cells with integer digits 1–9.")
    errors = engine.Model(puzzle).validate([solution[cell] for cell in cells])
    if errors:
        raise SystemExit("Cannot reuse solution: source witness violates the current puzzle: " + "; ".join(errors))
    provenance = {"method": "cached-uniqueness-and-validated-witness",
                  "sourceState": str(source_path), "sourceStateSha256": hashlib.sha256(source_bytes).hexdigest(),
                  "proofCache": str(cache_path.resolve()), "proof": proof}
    return solution, provenance


def init_options(args):
    """Consume value-bearing flags before choosing the optional tester name."""
    flags, tester, idle, source_run = [], None, DEFAULT_IDLE_LIMIT, None
    args = iter(args)
    for arg in args:
        if arg in ("--idle-limit", "--reuse-solution-run"):
            value = next(args, None)
            if value is None or value.startswith("--"):
                raise SystemExit(f"{arg} needs a value.")
            if arg == "--reuse-solution-run":
                source_run = value
            else:
                try:
                    idle = int(value)
                except ValueError:
                    raise SystemExit("--idle-limit needs an integer from 0 (disabled) to 10.")
                if not 0 <= idle <= 10:
                    raise SystemExit("--idle-limit needs an integer from 0 (disabled) to 10.")
        elif arg.startswith("--"):
            flags.append(arg)
        elif tester is None:
            tester = arg
    return flags, tester, idle, source_run


def save(run, state):
    temp = run / "state.json.tmp"
    temp.write_text(json.dumps(state, indent=1))
    temp.replace(run / "state.json")


def log(state, kind, **extra):
    state["log"].append({"t": round(time.time(), 2), "kind": kind, "filled": len(state["board"]), **extra})


def stdin_json():
    raw = sys.stdin.read()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Could not read JSON from standard input: {exc}. Nothing was recorded.")
    if not isinstance(value, dict):
        raise SystemExit("Expected one JSON object. Nothing was recorded.")
    return value


def step_prose(record):
    """The recorded reasoning, in either the route or the legacy three-rung shape."""
    if record.get("where") or record.get("idea") or record.get("deduction"):
        return [f"1. Where to look: {record.get('where', '')}", f"2. Idea: {record.get('idea', '')}",
                f"3. Deduction: {record.get('deduction', '')}"]
    return [f"Reason: {record.get('reason', '')}"]


def review_mode(state):
    """An explicit editor protocol never changes the original tester protocol."""
    review = state.get("review") or {}
    mode = review.get("mode", state.get("hintMode", "hints"))
    if mode not in ("route", "hints"):
        raise SystemExit(f"Unknown editorial protocol: {mode!r}. Nothing was recorded.")
    return mode


def review_begin(state, args):
    if args != ["--route"]:
        raise SystemExit("Use review-begin --route to start a new compact editorial review.")
    existing = state.get("review")
    if existing is not None and (
            not isinstance(existing, dict)
            or any(key not in ("steps", "reveals") for key in existing)
            or any(value != {} for value in existing.values())):
        raise SystemExit("An editorial review already exists. Resume it; replacing or changing an existing review requires archival first. Nothing was recorded.")
    state["review"] = {**(existing or {}), "steps": {}, "mode": "route",
                       "beganAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    print("Compact editorial review started; the tester's protocol and history are unchanged.")


def reviewed_step_record(state, item):
    """Prefer the edited argument without changing the original solver history."""
    review = state.get("review") or {}
    edited = review.get("steps", {}).get(str(item["n"])) or {}
    if edited.get("reason") or edited.get("deduction"):
        return edited
    if item["n"] in (review.get("final") or {}).get("mechanicalSteps", []):
        cells = " ".join(f"{c}={d}" for c, d in item["cells"].items())
        return {"reason": f"{cells}: each placement, in this order, is a naked or hidden single "
                "using only the row, column and box constraints on the preceding board. "
                "The harness verified this mechanical cleanup independently of variant propagation."}
    return item


def check_reason(value, cells):
    reason = text(value, "reason", 40)
    missing = [cell for cell in cells if cell not in reason]
    if missing:
        raise SystemExit(f'"reason" must explain every placed cell by name; missing {", ".join(missing)}. Nothing was recorded.')
    return reason


def idle_limit(state):
    return int(state.get("idleLimit") or 0)


def text(value, name, minimum=MIN_TEXT):
    if not isinstance(value, str) or len(value.strip()) < minimum:
        raise SystemExit(f'"{name}" must be a sentence of at least {minimum} characters. Nothing was recorded.')
    return value.strip()


def houses(cell):
    r, c = int(cell[1]), int(cell[3])
    br, bc = (r - 1) // 3 * 3, (c - 1) // 3 * 3
    return ([f"r{r}c{k}" for k in range(1, 10)], [f"r{k}c{c}" for k in range(1, 10)],
            [f"r{br+i}c{bc+j}" for i in (1, 2, 3) for j in (1, 2, 3)])


def classic(board, cell):
    seen = {board.get(peer) for house in houses(cell) for peer in house}
    return {d for d in range(1, 10) if d not in seen}


def classic_single(board, cell, digit):
    options = classic(board, cell)
    if digit not in options:
        return False
    if options == {digit}:
        return True
    return any(all(peer == cell or peer in board or digit not in classic(board, peer) for peer in house)
               for house in houses(cell))


def mechanical_step(item, board):
    """Prove cleanup using classic singles only, never the variant engine's flag."""
    if not item.get("cells") or item.get("marks"):
        return False
    board = dict(board)
    for cell, digit in item["cells"].items():
        if cell in board or not classic_single(board, cell, digit):
            return False
        board[cell] = digit
    return True


COLOURS = ("red", "orange", "yellow", "green", "blue", "purple", "pink", "teal", "grey")
MAX_MARK_CELLS = 18


def blank_marks():
    return {"centre": {}, "corner": {}, "colour": {}, "key": {}}


def place_on_marks(marks, cell, digit):
    """What the human player does on entering a digit: the cell's pencil marks go, and the
    digit is struck from pencil marks in the cell's row, column and box."""
    for layer in ("centre", "corner"):
        marks[layer].pop(cell, None)
        for house in houses(cell):
            for peer in house:
                if digit in marks[layer].get(peer, []):
                    marks[layer][peer] = [d for d in marks[layer][peer] if d != digit]
                    if not marks[layer][peer]:
                        del marks[layer][peer]


def apply_marks(marks, change):
    for layer in ("centre", "corner"):
        for cell, digits in (change.get(layer) or {}).items():
            if digits:
                marks[layer][cell] = sorted(set(digits))
            else:
                marks[layer].pop(cell, None)
    for cell, colour in (change.get("colour") or {}).items():
        if colour:
            marks["colour"][cell] = colour
        else:
            marks["colour"].pop(cell, None)
    marks["key"].update(change.get("colourKey") or {})


def read_marks(state, data):
    """Validate the optional pencil-mark part of a step. Marks are the solver's own notes and
    are never checked against the answer, exactly as in the human player."""
    change, count = {}, 0
    for layer in ("centre", "corner"):
        entries = data.get(layer)
        if entries is None:
            continue
        if not isinstance(entries, dict):
            raise SystemExit(f'"{layer}" must map cells to digit lists, e.g. {{"r3c7": [8, 9]}}. Nothing was recorded.')
        change[layer] = {}
        for cell, digits in entries.items():
            if cell not in state["solution"] or not isinstance(digits, list) or any(d not in range(1, 10) for d in digits):
                raise SystemExit(f'{layer} mark {cell}: use a cell like r3c7 and a list of digits 1-9 ([] erases). Nothing was recorded.')
            if cell in state["board"] or cell in (data.get("cells") or {}):
                raise SystemExit(f"{cell} holds a digit; pencil marks go only in empty cells. Nothing was recorded.")
            change[layer][cell] = sorted(set(digits))
            count += 1
    colours = data.get("colour")
    if colours is not None:
        if not isinstance(colours, dict):
            raise SystemExit('"colour" must map cells to a colour name. Nothing was recorded.')
        change["colour"] = {}
        for cell, colour in colours.items():
            if cell not in state["solution"] or colour not in COLOURS + ("", None):
                raise SystemExit(f'colour {cell}: use a cell like r3c7 and one of {", ".join(COLOURS)} ("" erases). Nothing was recorded.')
            change["colour"][cell] = colour or ""
            count += 1
    key = data.get("colourKey")
    if key is not None:
        if not isinstance(key, dict) or any(c not in COLOURS or not isinstance(v, str) for c, v in key.items()):
            raise SystemExit('"colourKey" must map a colour name to what you are using it for. Nothing was recorded.')
        change["colourKey"] = key
    if count > MAX_MARK_CELLS:
        raise SystemExit(f"At most {MAX_MARK_CELLS} marked cells per step. Nothing was recorded.")
    used = {c for c in (change.get("colour") or {}).values() if c}
    known = set(state.get("marks", {}).get("key", {})) | set(change.get("colourKey") or {})
    if used - known:
        raise SystemExit(f'Say what each new colour means in "colourKey": missing {", ".join(sorted(used - known))}. Nothing was recorded.')
    return change, count


def marks_text(marks, indent=" "):
    cells = sorted(set(marks["centre"]) | set(marks["corner"]) | set(marks["colour"]))
    if not cells:
        return [indent + "(none)"]
    out = []
    for cell in cells:
        parts = []
        if cell in marks["centre"]:
            parts.append("centre " + "".join(map(str, marks["centre"][cell])))
        if cell in marks["corner"]:
            parts.append("corner " + "".join(map(str, marks["corner"][cell])))
        if cell in marks["colour"]:
            parts.append(marks["colour"][cell])
        out.append(f"{indent}{cell}: " + " | ".join(parts))
    for colour, meaning in marks["key"].items():
        out.append(f"{indent}colour key: {colour} = {meaning}")
    return out


def change_text(change):
    parts = []
    for layer in ("centre", "corner"):
        for cell, digits in (change.get(layer) or {}).items():
            parts.append(f"{cell} {layer} {''.join(map(str, digits)) or 'erased'}")
    for cell, colour in (change.get("colour") or {}).items():
        parts.append(f"{cell} {colour or 'colour erased'}")
    return ", ".join(parts)


def forced_by_propagation(state):
    result = engine.analyze(base.with_board(state["full"], state["board"]), seconds=10, max_nodes=0)
    return {cell: int(d[0]) for cell, d in result["rootDomains"].items() if len(d) == 1}


def status(state):
    done = " · COMPLETE, now run finish" if len(state["board"]) == 81 else ""
    idle = ""
    if idle_limit(state):
        idle = f" · idle {state.get('idleTurns', 0)}/{idle_limit(state)}"
    return (f"{len(state['board'])}/81 filled · steps {len(state['steps'])} · reveals {state['reveals']}"
            f" · wrong {state['wrong']}{idle}{done}")


def show(state):
    public = state["public"]
    print("RULES")
    for rule in public["rules"]:
        print(" -", rule)
    print("\nHOW TO READ THE CLUE LIST (everything needed is listed; no clue has hidden data)")
    print(" - Cells are rNcM = row N, column M; r1c1 is top-left. Printed numbers appear as JSON after the cells.")
    for kind in sorted({con["type"] for con in public["constraints"]}):
        print(" -", READING.get(kind, PATH_NOTE.format(kind)))
    print(" - Artwork and colours are not shown here and carry no logic.")
    print("\nCLUES")
    for con in public["constraints"]:
        extra = {k: v for k, v in con.items() if k not in ("id", "type", "cells")}
        print(f" - {con['type']:13s} {' '.join(con['cells'])}" + (f"   {json.dumps(extra)}" if extra else ""))
    print("\nPRINTED GIVENS (initial clues, with exact coordinates)")
    givens = base.board_of(public)
    print(" " + (" ".join(f"{cell}={digit}" for cell, digit in givens.items()) or "(none)"))
    print("\nBOARD")
    print(base.render(state))
    if state.get("harness") == "play_steps-2":
        print("\nYOUR PENCIL MARKS (your own notes; the harness does not check them)")
        print("\n".join(marks_text(state["marks"])))
    print("\n" + status(state))


def cands(state):
    board = state["board"]
    print("Row/column/box candidates only (variant clues are NOT applied):")
    for cell in base.cells():
        if cell not in board:
            print(f" {cell}: {''.join(str(d) for d in sorted(classic(board, cell)))}")


def step(state):
    data = stdin_json()
    marking = state.get("harness") == "play_steps-2"
    cells = data.get("cells") if not marking else (data.get("cells") or {})
    change, marked = read_marks(state, data) if marking else ({}, 0)
    if not isinstance(cells, dict) or len(cells) > MAX_STEP_CELLS or (not cells and not marked):
        raise SystemExit(f'"cells" must hold 1 to {MAX_STEP_CELLS} placements, e.g. {{"r4c7": 5}}'
                         + (", or the step must make at least one pencil mark" if marking else "") + ". Nothing was recorded.")
    placements = {}
    for cell, digit in cells.items():
        if cell not in state["solution"] or str(digit) not in list(DIGITS):
            raise SystemExit(f"{cell}={digit}: use cells like r4c7 and digits 1-9. Nothing was recorded.")
        if cell in state["board"]:
            raise SystemExit(f"{cell} is already filled with {state['board'][cell]}. Nothing was recorded.")
        placements[cell] = int(digit)
    route = state.get("hintMode", "hints") == "route"
    hypothesis = str(data.get("hypothesis") or "").strip()
    if (route and not placements and not hypothesis and idle_limit(state)
            and state.get("idleTurns", 0) >= idle_limit(state)):
        raise SystemExit(f'{state.get("idleTurns")} turns without a new digit. Do not keep marking: '
                         'record a concrete hypothesis or run finish. Nothing was recorded.')
    legacy = bool(data.get("where") or data.get("idea") or data.get("deduction"))
    if route and not legacy:
        reason = str(data.get("reason") or "").strip()
        if len(reason) < 40:
            raise SystemExit('"reason" must be one checkable sentence of at least 40 characters. Nothing was recorded.')
        record = {"cells": placements, "reason": reason}
        if hypothesis:
            record["hypothesis"] = hypothesis
    else:
        where = text(data.get("where"), "where")
        idea = text(data.get("idea"), "idea")
        deduction = text(data.get("deduction"), "deduction", 40)
        missing = [cell for cell in placements if cell not in deduction]
        if missing:
            raise SystemExit(f'"deduction" must explain every placed cell by name; missing {", ".join(missing)}. Nothing was recorded.')
        record = {"cells": placements, "where": where, "idea": idea, "deduction": deduction}
    if marked or change:
        record["marks"] = change
    wrong = [cell for cell, digit in placements.items() if state["solution"][cell] != digit]
    if wrong:
        state["wrong"] += len(wrong)
        log(state, "step-rejected", wrongCells=wrong, **record)
        print("REJECTED: " + ", ".join(f"{c}={placements[c]}" for c in wrong)
              + " is wrong (counted). Nothing from this step was placed; recheck the reasoning.")
    else:
        forced = forced_by_propagation(state)
        record["propagationForced"] = {cell: forced.get(cell) == digit for cell, digit in placements.items()}
        record["n"] = len(state["steps"]) + 1
        record["filledBefore"] = len(state["board"])
        record["afterReveal"] = bool(state["log"]) and state["log"][-1]["kind"] == "reveal"
        if marking:
            # hidden audit, never shown to the solver: centre marks that exclude the true digit
            record["markErrors"] = [c for c, ds in (change.get("centre") or {}).items() if ds and state["solution"][c] not in ds]
            record["hadMarks"] = {c: {"centre": state["marks"]["centre"].get(c), "corner": state["marks"]["corner"].get(c),
                                      "colour": state["marks"]["colour"].get(c)} for c in placements
                                  if c in state["marks"]["centre"] or c in state["marks"]["corner"] or c in state["marks"]["colour"]}
            apply_marks(state["marks"], change)
            for cell, digit in placements.items():
                place_on_marks(state["marks"], cell, digit)
        state["board"].update(placements)
        state["steps"].append(record)
        if placements:
            state["idleTurns"] = 0
        elif hypothesis:
            state["idleTurns"] = 0
        else:
            state["idleTurns"] = state.get("idleTurns", 0) + 1
        log(state, "step", n=record["n"], cells=placements)
        print(f"Step {record['n']} accepted: " + (" ".join(f"{c}={d}" for c, d in placements.items()) or "no digits placed")
              + (f" · marks: {change_text(change)}" if change_text(change) else ""))
    print(status(state))


def fill(state, items):
    if len(items) > MAX_FILL_CELLS:
        raise SystemExit(f"At most {MAX_FILL_CELLS} cells per fill.")
    placed = {}
    for item in items:
        cell, _, digit = item.partition("=")
        if cell not in state["solution"] or digit not in list(DIGITS):
            print(f"{item}: use the form r4c7=5")
        elif cell in state["board"]:
            print(f"{cell}: already filled with {state['board'][cell]}")
        elif classic_single(state["board"], cell, int(digit)):
            state["board"][cell] = int(digit)
            placed[cell] = int(digit)
            if "marks" in state:
                place_on_marks(state["marks"], cell, int(digit))
            print(f"{cell}={digit}: filled")
        else:
            print(f"{cell}={digit}: not a plain row/column/box single on this board; use step and give the reason")
    if placed:
        state["fills"] += len(placed)
        state["idleTurns"] = 0
        log(state, "fill", cells=placed)
    print(status(state))


def reveal(state):
    if len(state["board"]) == 81:
        return print("Already complete; run finish.")
    data = stdin_json()
    stuck = text(data.get("stuck"), "stuck")
    tried = text(data.get("tried"), "tried", 40)
    cell, basis = base.pick_hint(state["full"], state["board"], state["solution"])
    state["board"][cell] = state["solution"][cell]
    if "marks" in state:
        place_on_marks(state["marks"], cell, state["solution"][cell])
    state["reveals"] += 1
    state["idleTurns"] = 0
    log(state, "reveal", cell=cell, digit=state["solution"][cell], basis=basis, stuck=stuck, tried=tried)
    print(f"REVEAL: {cell}={state['solution'][cell]} (now placed).")
    print(status(state))


def finish(run, state):
    data = stdin_json()
    difficulty, tedium, enjoyment = data.get("difficulty"), data.get("tedium"), data.get("enjoyment")
    if difficulty not in range(1, 11) or tedium not in range(1, 6) or enjoyment not in range(1, 6):
        raise SystemExit('"difficulty" must be 1-10 and "tedium", "enjoyment" 1-5 (whole numbers). Nothing was recorded.')
    route_mode = state.get("hintMode", "hints") == "route"
    opening = data.get("openingHints")
    if opening is not None and not isinstance(opening, dict):
        raise SystemExit('"openingHints" must be an object with where, idea and deduction. Nothing was recorded.')
    if opening is None and not route_mode:
        raise SystemExit('"openingHints" must be an object with where, idea and deduction. Nothing was recorded.')
    state["assessment"] = {
        "difficulty": difficulty, "scale": "1-10; 1-2 trivial, 3-4 approachable, 5-6 moderate, 7-8 challenging, 9-10 expert",
        "difficultyReasons": text(data.get("difficultyReasons"), "difficultyReasons"),
        "tedium": tedium, "enjoyment": enjoyment,
        "hardestPoint": text(data.get("hardestPoint"), "hardestPoint"),
        "unusedOrConfusing": str(data.get("unusedOrConfusing", "")).strip(),
        "hintMode": state.get("hintMode", "hints"),
        "filledAtFinish": len(state["board"]), "type": "model-self-report"}
    if opening:
        state["assessment"]["openingHints"] = {
            key: text(opening.get(key), f"openingHints.{key}") for key in ("where", "idea", "deduction")}
    log(state, "finish")
    (run / "route.md").write_text(route(state))
    print("Assessment recorded and route.md written. " + status(state))


def metrics(state):
    times = [e["t"] for e in state["log"]]
    stepped = [flag for s in state["steps"] for flag in s["propagationForced"].values()]
    assessment = state.get("assessment") or {}
    return {"puzzle": state["puzzleId"], "tester": state.get("tester"), "filled": len(state["board"]),
            "steps": len(state["steps"]), "stepCells": len(stepped), "fillCells": state["fills"],
            "reveals": state["reveals"], "wrong": state["wrong"],
            "rejectedSteps": sum(e["kind"] == "step-rejected" for e in state["log"]),
            "assistance": state["reveals"] + WRONG_WEIGHT * state["wrong"],
            "cellsBeyondPropagation": sum(not flag for flag in stepped),
            "commands": len(state["log"]) - 1, "minutes": round((times[-1] - times[0]) / 60, 1),
            "markSteps": sum(bool(s.get("marks")) for s in state["steps"]),
            "markOnlySteps": sum(bool(s.get("marks")) and not s["cells"] for s in state["steps"]),
            "cellsPlacedWithPriorMarks": sum(len(s.get("hadMarks") or {}) for s in state["steps"]),
            "centreMarkErrors": sum(len(s.get("markErrors") or []) for s in state["steps"]),
            "finished": bool(assessment), "selfDifficulty": assessment.get("difficulty"),
            "selfTedium": assessment.get("tedium"), "selfEnjoyment": assessment.get("enjoyment")}


def route(state):
    m = metrics(state)
    out = [f"# {state['puzzleId']} — step route by {state.get('tester') or 'unnamed tester'}", "",
           "Model-written draft. Every placement was checked against the solution, but the wording of each",
           "hint is unreviewed, and the ratings are the tester's opinion, not calibrated difficulty.", "",
           f"- Filled {m['filled']}/81 · {m['steps']} reasoned steps ({m['stepCells']} cells) · {m['fillCells']} plain fills"
           f" · {m['reveals']} reveals · {m['wrong']} wrong placements",
           f"- Stepped cells that plain propagation had not already forced: {m['cellsBeyondPropagation']}", ""]
    a = state.get("assessment")
    if a:
        out += ["## Tester assessment", "",
                f"- Difficulty {a['difficulty']}/10 (tedium {a['tedium']}/5, enjoyment {a['enjoyment']}/5): {a['difficultyReasons']}",
                f"- Hardest point: {a['hardestPoint']}", f"- Unused or confusing: {a['unusedOrConfusing'] or 'none named'}", ""]
        if a.get("openingHints"):
            h = a["openingHints"]
            out += ["## Opening hints (draft)", "", f"1. {h['where']}", f"2. {h['idea']}", f"3. {h['deduction']}", ""]
    out += ["## Route", ""]
    steps = {s["n"]: s for s in state["steps"]}
    for event in state["log"]:
        if event["kind"] == "step":
            s = steps[event["n"]]
            cells = " ".join(f"{c}={d}" for c, d in s["cells"].items()) or "pencil marks only"
            flags = "" if all(s["propagationForced"].values()) else " · goes beyond plain propagation"
            out += [f"### Step {s['n']}: {cells} (board at {s['filledBefore']}/81{flags})", "", *step_prose(s), ""]
            if s.get("marks") and change_text(s["marks"]):
                out += [f"- Pencil marks made: {change_text(s['marks'])}", ""]
            if s.get("hadMarks"):
                out += ["- Already marked before placing: " + "; ".join(
                    f"{c} " + " ".join(f"{k} {''.join(map(str, v)) if isinstance(v, list) else v}" for k, v in m.items() if v)
                    for c, m in s["hadMarks"].items()), ""]
        elif event["kind"] == "step-rejected":
            bad = ", ".join(event["wrongCells"])
            out += [f"### Rejected step (wrong: {bad})", "", f"- Claimed: {json.dumps(event['cells'])}",
                    f"- Reasoning given: {event.get('deduction') or event.get('reason', '')}", ""]
        elif event["kind"] == "reveal":
            out += [f"### REVEAL {event['cell']}={event['digit']} (board at {event['filled'] - 1}/81)", "",
                    f"- Stuck at: {event['stuck']}", f"- Tried: {event['tried']}", ""]
        elif event["kind"] == "fill":
            out += ["- Plain fills: " + " ".join(f"{c}={d}" for c, d in event["cells"].items()), ""]
    return "\n".join(out) + "\n"


# ---- editorial review (a separate, answer-aware editor; never the solver) ----
VERDICTS = ("sound", "gap", "wrong")
READINESS = ("ready", "needs-work", "not-suitable")


def replay(state):
    board = dict(base.board_of(state["full"]))
    steps = {s["n"]: s for s in state["steps"]}
    for e in state["log"]:
        if e["kind"] == "step":
            yield "step", steps[e["n"]], dict(board)
            board.update(steps[e["n"]]["cells"])
        elif e["kind"] == "fill":
            yield "fill", e, dict(board)
            board.update(e["cells"])
        elif e["kind"] == "reveal":
            yield "reveal", e, dict(board)
            board[e["cell"]] = e["digit"]


def route_view(state, first=None, last=None, compact=False):
    start = dict(state, board=dict(base.board_of(state["full"])))
    print(f"PUZZLE {state['puzzleId']} · solved by {state.get('tester')} · {state['reveals']} reveals · {state['wrong']} wrong placements")
    show(start)
    print("\nROUTE (each step shows the board BEFORE it)")
    for kind, item, board in replay(state):
        if kind == "step":
            if (first and item["n"] < first) or (last and item["n"] > last):
                continue
            forced = all(item["propagationForced"].values())
            plain = mechanical_step(item, board)
            if item.get("marks") and change_text(item["marks"]):
                print(f"\n(step {item['n']} pencil marks: {change_text(item['marks'])})")
            print(f"\n--- STEP {item['n']}: places " + (" ".join(f"{c}={d}" for c, d in item["cells"].items()) or "no digits (pencil marks only)")
                  + (" · engine: already forced by plain propagation" if forced else " · engine: NOT forced by plain propagation, needs a real argument")
                  + (" · PLAIN SINGLES ONLY: the tool verifies this step itself; a verdict is optional" if plain else ""))
            if not compact:
                print(base.render({"board": board}))
            print("\n".join(step_prose(item)))
            done = (state.get("review") or {}).get("steps", {}).get(str(item["n"]))
            if done:
                print(f"[already reviewed: {done['verdict']}]")
        elif not first:
            if kind == "fill":
                print("\n--- PLAIN FILLS: " + " ".join(f"{c}={d}" for c, d in item["cells"].items()))
            else:
                print(f"\n--- REVEAL {item['cell']}={item['digit']} · the solver found NO argument; you must try to prove it (review-reveal)")
                print(base.render({"board": board}))
                print(f"Solver stuck: {item['stuck']} Tried: {item['tried']}")
                done = (state.get("review") or {}).get("reveals", {}).get(item["cell"])
                if done:
                    print(f"[already reviewed: {done['verdict']}]")


def review_step(state):
    data = stdin_json()
    steps = {s["n"]: s for s in state["steps"]}
    n = data.get("n")
    if n not in steps:
        raise SystemExit(f'"n" must be a step number from 1 to {len(steps)}. Nothing was recorded.')
    verdict = data.get("verdict")
    if verdict not in VERDICTS:
        raise SystemExit('"verdict" must be sound, gap or wrong. Nothing was recorded.')
    issue = str(data.get("issue") or "").strip()
    if verdict != "sound" and len(issue) < 15:
        raise SystemExit('A gap or wrong verdict needs an "issue" sentence saying what is missing or mistaken. Nothing was recorded.')
    route = review_mode(state) == "route"
    entry = {"n": n, "verdict": verdict, "issue": issue}
    if route and not (data.get("where") or data.get("idea") or data.get("deduction")):
        if data.get("reason"):
            entry["reason"] = check_reason(data["reason"], steps[n]["cells"])
    else:
        entry.update({"where": text(data.get("where"), "where"),
                      "idea": text(data.get("idea"), "idea"),
                      "deduction": text(data.get("deduction"), "deduction", 40)})
        missing = [cell for cell in steps[n]["cells"] if cell not in entry["deduction"]]
        if missing:
            raise SystemExit(f'"deduction" must explain every placed cell by name; missing {", ".join(missing)}. Nothing was recorded.')
    state.setdefault("review", {"steps": {}})["steps"][str(n)] = entry
    left = len(steps) - len(state["review"]["steps"])
    print(f"Step {n} review recorded ({verdict}). {left} steps left to review.")


def review_reveal(state):
    data = stdin_json()
    cells = {e["cell"]: e["digit"] for e in state["log"] if e["kind"] == "reveal"}
    cell = data.get("cell")
    if cell not in cells:
        raise SystemExit(f'"cell" must be one of the revealed cells: {", ".join(cells) or "none"}. Nothing was recorded.')
    verdict = data.get("verdict")
    if verdict not in ("proved", "unproved"):
        raise SystemExit('"verdict" must be proved or unproved. Nothing was recorded.')
    entry = {"cell": cell, "digit": cells[cell], "verdict": verdict}
    if review_mode(state) == "route" and not (data.get("where") or data.get("idea") or data.get("deduction")):
        entry["reason"] = check_reason(data.get("reason"), [cell])
    else:
        entry.update({"where": text(data.get("where"), "where"), "idea": text(data.get("idea"), "idea"),
                      "deduction": text(data.get("deduction"), "deduction", 40)})
        if cell not in entry["deduction"]:
            raise SystemExit(f'"deduction" must name {cell}. Nothing was recorded.')
    review = state.setdefault("review", {"steps": {}})
    review.setdefault("reveals", {})[cell] = entry
    print(f"Reveal {cell}={cells[cell]} review recorded ({verdict}). {len(cells) - len(review['reveals'])} reveals left to review.")


def review_finish(run, state):
    data = stdin_json()
    review = state.setdefault("review", {"steps": {}})
    route = review_mode(state) == "route"
    left = [s["n"] for s in state["steps"] if str(s["n"]) not in review["steps"]]
    mechanical = [item["n"] for kind, item, board in replay(state)
                  if kind == "step" and item["n"] in left and mechanical_step(item, board)] if route else []
    if left and not route:
        raise SystemExit(f"Steps not yet reviewed: {left}. Nothing was recorded.")
    if data.get("readiness") == "ready":
        necessary = [n for n in left if n not in mechanical]
        if necessary:
            raise SystemExit(f"Necessary steps not yet reviewed: {necessary}. Nothing was recorded.")
        unrepaired = [entry["n"] for entry in review["steps"].values()
                      if entry["verdict"] in ("gap", "wrong") and not (entry.get("reason") or entry.get("deduction"))]
        if unrepaired:
            raise SystemExit(f"Readiness cannot be ready while steps lack corrected arguments: {unrepaired}. Nothing was recorded.")
    revealed = [e["cell"] for e in state["log"] if e["kind"] == "reveal"]
    done = review.setdefault("reveals", {})
    left = [c for c in revealed if c not in done]
    if left:
        raise SystemExit(f"Revealed digits not yet reviewed with review-reveal: {left}. Nothing was recorded.")
    unproved = [c for c in revealed if done[c]["verdict"] != "proved"]
    if unproved and data.get("readiness") == "ready":
        raise SystemExit(f"Readiness cannot be ready while revealed digits are unproved: {unproved}. Nothing was recorded.")
    difficulty = data.get("difficulty")
    if difficulty not in range(1, 11) or data.get("readiness") not in READINESS:
        raise SystemExit('"difficulty" must be 1-10 and "readiness" one of ready, needs-work, not-suitable. Nothing was recorded.')
    opening = data.get("openingHints")
    if opening is not None and not isinstance(opening, dict):
        raise SystemExit('"openingHints" must be an object with where, idea and deduction. Nothing was recorded.')
    if opening is None and not route:
        raise SystemExit('"openingHints" must be an object with where, idea and deduction. Nothing was recorded.')
    review["final"] = {"difficulty": difficulty, "difficultyReasons": text(data.get("difficultyReasons"), "difficultyReasons"),
                       "techniques": text(data.get("techniques"), "techniques", 10), "readiness": data["readiness"],
                       "readinessReasons": text(data.get("readinessReasons"), "readinessReasons"),
                       "hintMode": review_mode(state),
                       "mechanicalSteps": mechanical,
                       "reviewer": str(data.get("reviewer") or "unnamed editor"), "type": "model-editorial-review",
                       "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if opening:
        review["final"]["openingHints"] = {key: text(opening.get(key), f"openingHints.{key}")
                                           for key in ("where", "idea", "deduction")}
    (run / "final-route.md").write_text(final_route(state))
    counts = {v: sum(e["verdict"] == v for e in review["steps"].values()) for v in VERDICTS}
    proved = sum(e["verdict"] == "proved" for e in done.values())
    corrected = sorted(e["n"] for e in review["steps"].values() if e.get("reason") or e.get("deduction"))
    print(f"Review recorded and final-route.md written. Readiness: {data['readiness']}; difficulty {difficulty}/10; "
          f"reviewer: {review['final']['reviewer']}.")
    print(f"Verdicts: {counts}; steps with a corrected argument on file: {corrected or 'none'}; "
          f"steps accepted as plain singles without a verdict: {mechanical or 'none'}; "
          f"revealed digits proved by editor: {proved}/{len(revealed)}.")
    print("Still to do: record the supposition counts with scripts/chain_count.py record (see the guide).")


def final_route(state):
    review, f = state["review"], state["review"]["final"]
    counts = {v: sum(e["verdict"] == v for e in review["steps"].values()) for v in VERDICTS}
    route_mode = review_mode(state) == "route"
    source = ("Solved blind by {tester}; the route was checked by a separate model editor ({reviewer}) who could see the "
              "solver's digits. Opening hints are written later from the accepted route."
              if route_mode else
              "Solved blind by {tester}; every hint then checked and rewritten by a separate model editor ({reviewer}) who "
              "could see the solver's digits.").format(tester=state.get('tester'), reviewer=f['reviewer'])
    out = [f"# {state['puzzleId']} — reviewed walkthrough", "",
           source,
           "A model review, not a human one: difficulty is an estimate, not calibration.", "",
           f"- Solver: {state['reveals']} revealed digits, {state['wrong']} wrong placements, {len(state['steps'])} reasoned steps",
           f"- Editor's verdicts on the solver's original steps: {counts['sound']} sound, {counts['gap']} with a gap, {counts['wrong']} wrong; available corrected arguments are shown below",
           *([f"- Ordinary-single cleanup independently checked by the harness: steps {f['mechanicalSteps']}"] if f.get("mechanicalSteps") else []),
           *([f"- Revealed digits: {sum(e['verdict'] == 'proved' for e in review.get('reveals', {}).values())} of {state['reveals']} "
              "later proved by the editor (who knew the digit; such proofs are answer-aware and may be harder to find than they read)"]
             if state["reveals"] else []),
           f"- Difficulty {f['difficulty']}/10: {f['difficultyReasons']}", f"- Techniques: {f['techniques']}",
           f"- Readiness: {f['readiness']}. {f['readinessReasons']}", ""]
    if f.get("openingHints"):
        out += ["## Opening hints", "", f"1. {f['openingHints']['where']}", f"2. {f['openingHints']['idea']}",
                f"3. {f['openingHints']['deduction']}", ""]
    out += ["## Route", ""]
    for kind, item, board in replay(state):
        if kind == "step":
            e = review["steps"].get(str(item["n"]))
            cells = " ".join(f"{c}={d}" for c, d in item["cells"].items())
            out += [f"### Step {item['n']}: {cells} (board at {len(board)}/81)", "", *step_prose(reviewed_step_record(state, item)), ""]
            if e and e["verdict"] != "sound":
                out += [f"*Editor: step had a {e['verdict'] if e['verdict'] == 'gap' else 'wrong argument'}: {e['issue']}*", ""]
        elif kind == "fill":
            out += ["- Plain fills: " + " ".join(f"{c}={d}" for c, d in item["cells"].items()), ""]
        else:
            e = review.get("reveals", {}).get(item["cell"])
            if e and e["verdict"] == "proved":
                out += [f"### Editor's step: {item['cell']}={item['digit']} (board at {len(board)}/81)", "", *step_prose(e), "",
                        "*Editor: the blind solver found no argument here and was given this digit; this proof was written knowing the answer.*", ""]
            else:
                out += [f"### REVEAL {item['cell']}={item['digit']} (board at {len(board)}/81)", "",
                        "- No deduction was found here; the digit was given to the solver."
                        + (f" Editor's best partial argument: {e.get('reason') or e.get('deduction', '')}" if e else ""), ""]
    return "\n".join(out) + "\n"


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    if argv[0] == "init":
        if len(argv) < 3:
            raise SystemExit(__doc__)
        flags, tester, idle, source_run = init_options(argv[3:])
        run, puzzle_bytes = Path(argv[1]), Path(argv[2]).read_bytes()
        puzzle = json.loads(puzzle_bytes)
        solution, provenance = reuse_solution(puzzle, puzzle_bytes, source_run) if source_run is not None else (None, None)
        run.mkdir(parents=True, exist_ok=False)
        board = base.board_of(puzzle)
        state = {"harness": "play_steps-1", "puzzleId": puzzle["id"], "tester": tester,
                 "hintMode": "route", "idleLimit": idle, "idleTurns": 0,
                 "public": {k: puzzle[k] for k in base.PUBLIC}, "full": puzzle,
                 "solution": solution if solution is not None else base.solve(puzzle),
                 "board": board, "givens": len(board), "steps": [], "fills": 0, "reveals": 0, "wrong": 0, "log": []}
        if provenance is not None:
            state["solutionProvenance"] = provenance
        if "--no-marks" not in argv:   # the solver gets a human player's pencil tools by default
            state["harness"], state["marks"] = "play_steps-2", blank_marks()
        log(state, "init")
        save(run, state)
        return print("ready", run)
    if argv[0] == "summary":
        for path in argv[1:]:
            print(json.dumps({"run": Path(path).name, **metrics(load(Path(path)))}))
        return
    if argv[0] == "export":
        for path in argv[1:]:
            (Path(path) / "route.md").write_text(route(load(Path(path))))
        return
    run, command = Path(argv[0]), argv[1]
    if command == "guide":
        return print((HERE / "TESTER.md").read_text())
    if command == "editor-guide":
        return print((HERE / "EDITOR.md").read_text())
    state = load(run)
    if command == "show":
        log(state, "show")
        show(state)
    elif command == "cands":
        log(state, "cands")
        cands(state)
    elif command == "step":
        step(state)
    elif command == "fill":
        fill(state, argv[2:])
    elif command == "reveal":
        reveal(state)
    elif command == "finish":
        finish(run, state)
    elif command == "route":
        compact = "--compact" in argv
        nums = [int(a) for a in argv[2:] if not str(a).startswith("--")][:2]
        return route_view(state, *nums, compact=compact)
    elif command == "review-begin":
        review_begin(state, argv[2:])
    elif command == "review-step":
        review_step(state)
    elif command == "review-reveal":
        review_reveal(state)
    elif command == "review-finish":
        review_finish(run, state)
    else:
        raise SystemExit("commands: guide | editor-guide | show | cands | step | fill | reveal | finish | route | review-step | review-reveal | review-finish")
    save(run, state)


if __name__ == "__main__":
    main(sys.argv[1:])

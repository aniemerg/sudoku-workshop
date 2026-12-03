"""Answer-blind board actions and frozen, replayable solving records.

This module validates public puzzle structure and direct rule satisfaction. It
never calls a search solver, reads a solution, or supplies automatic candidates.
Recorded explanations are a solver's claims, not proof certificates.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import re

from .engine import validate

VERSION = 1
CELL = re.compile(r"r[1-9]c[1-9]\Z")
SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,90}\Z")
COLOR = re.compile(r"#[0-9a-fA-F]{6}\Z")
CELLS = [f"r{r}c{c}" for r in range(1, 10) for c in range(1, 10)]
STATE_KEYS = {"digits", "centerNotes", "cornerNotes", "colors", "selection"}
PUBLIC_KEYS = {"schemaVersion", "id", "title", "author", "kind", "rules", "grid", "constraints", "appearance"}
BOARD_ACTIONS = {"select", "place", "notes", "color", "clear"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _id(value):
    if not isinstance(value, str) or not SAFE_ID.fullmatch(value):
        raise ValueError("Use a lowercase run/puzzle ID with letters, digits, hyphens or underscores (up to91 characters)")
    return value


def _text(value, name, limit=12000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must be nonempty text, at most {limit} characters")
    return value.strip()


def _cell(value):
    if not isinstance(value, str) or not CELL.fullmatch(value):
        raise ValueError("Cell must be r1c1 through r9c9")
    return value


def _cells(value):
    if not isinstance(value, list) or not value or len(value) > 81:
        raise ValueError("cells must contain1–81 distinct cell references")
    if len(set(_cell(c) for c in value)) != len(value):
        raise ValueError("Duplicate cells are not allowed")
    return value


def _digit(value):
    if type(value) is not int or not 1 <= value <= 9:
        raise ValueError("Digit must be an integer from1 through9")
    return value


def basis(puzzle):
    return {"grid": deepcopy(puzzle["grid"]), "constraints": deepcopy(puzzle["constraints"])}


def basis_hash(puzzle):
    return hashlib.sha256(json.dumps(basis(puzzle), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _public(puzzle):
    checked = validate(puzzle)
    if not checked["ok"]:
        raise ValueError("Invalid puzzle: " + "; ".join(checked["errors"]))
    _id(puzzle["id"])
    # In particular, withhold design.intendedOpening and construction provenance.
    return {k: deepcopy(v) for k, v in puzzle.items() if k in PUBLIC_KEYS}


def givens(puzzle):
    return {f"r{r+1}c{c+1}": int(value) for r, row in enumerate(puzzle["grid"])
            for c, value in enumerate(row) if value not in ".0"}


def empty_state():
    return {"digits": {}, "centerNotes": {}, "cornerNotes": {}, "colors": {}, "selection": []}


def new_session(puzzle, run_id, actor=None):
    """Start from public puzzle data only; actor blindness is self-reported."""
    public = _public(puzzle)
    actor = deepcopy(actor or {"name": "Unspecified solver", "kind": "unknown", "answerAccess": "not-recorded"})
    if not isinstance(actor, dict) or set(actor) - {"name", "kind", "answerAccess", "model"}:
        raise ValueError("actor accepts name, kind, answerAccess and optional model")
    actor["name"] = _text(actor.get("name"), "actor.name", 200)
    if actor.get("kind") not in ("agent", "human", "unknown"):
        raise ValueError("actor.kind must be agent, human or unknown")
    if actor.get("answerAccess") not in ("withheld", "available", "not-recorded"):
        raise ValueError("actor.answerAccess must be withheld, available or not-recorded")
    if "model" in actor:
        actor["model"] = _text(actor["model"], "actor.model", 200)
    return {"schemaVersion": VERSION, "runId": _id(run_id), "puzzleId": public["id"],
            "puzzle": public, "basis": basis(public), "basisHash": basis_hash(public),
            "actor": actor, "answerAccessEvidence": "Solver declaration; not an audit of outside access.",
            "createdAt": _now(), "updatedAt": _now(), "status": "in-progress", "summary": "",
            "initialState": empty_state(), "state": empty_state(), "events": [], "undoStack": []}


def _validate_state(state, puzzle):
    if not isinstance(state, dict) or set(state) != STATE_KEYS:
        raise ValueError("Invalid board state")
    fixed = givens(puzzle)
    for name in STATE_KEYS - {"selection"}:
        if not isinstance(state[name], dict):
            raise ValueError("Invalid board state map: " + name)
        for c, value in state[name].items():
            _cell(c)
            if name == "digits":
                _digit(value)
                if c in fixed:
                    raise ValueError("Solve entries cannot overwrite or duplicate givens")
            elif name.endswith("Notes"):
                if c in fixed or not isinstance(value, list) or not value or len(value) != len(set(value)):
                    raise ValueError("Invalid note list")
                for d in value:
                    _digit(d)
            elif not isinstance(value, str) or not COLOR.fullmatch(value):
                raise ValueError("Cell color must be a six-digit hex color")
    if state["selection"]:
        _cells(state["selection"])
    elif state["selection"] != []:
        raise ValueError("selection must be a list")


def _check_session(session, puzzle=None):
    if not isinstance(session, dict) or session.get("schemaVersion") != VERSION:
        raise ValueError("Unsupported agent session")
    public = _public(session.get("puzzle"))
    if session.get("basis") != basis(public) or session.get("basisHash") != basis_hash(public):
        raise ValueError("Session basis is invalid")
    if session.get("puzzleId") != public["id"]:
        raise ValueError("Session puzzle identity is invalid")
    if puzzle is not None and (puzzle.get("id") != public["id"] or basis(puzzle) != session["basis"]):
        raise ValueError("The puzzle revision changed; open a new agent session")
    _id(session.get("runId"))
    _validate_state(session.get("state"), public)
    return public


def _board_action(state, action, puzzle):
    if not isinstance(action, dict):
        raise ValueError("An action must be an object")
    kind = action.get("type")
    allowed = {"select": {"type", "cells"}, "place": {"type", "cell", "digit"},
               "notes": {"type", "cells", "mode", "digits"}, "color": {"type", "cells", "color"},
               "clear": {"type", "cells"}}
    if kind not in allowed or set(action) != allowed[kind]:
        raise ValueError("Unknown action type, missing field or unsupported action field")
    fixed = givens(puzzle)
    if kind == "place":
        cells = [_cell(action["cell"])]
        _digit(action["digit"])
    else:
        cells = _cells(action["cells"])
    if kind in {"place", "notes", "clear"} and any(c in fixed for c in cells):
        raise ValueError("Given cells are immutable; select only editable cells")
    if kind == "select":
        state["selection"] = list(cells)
    elif kind == "place":
        state["digits"][cells[0]] = action["digit"]
        state["centerNotes"].pop(cells[0], None)
        state["cornerNotes"].pop(cells[0], None)
        state["selection"] = list(cells)
    elif kind == "notes":
        if action["mode"] not in ("center", "corner"):
            raise ValueError("Note mode must be center or corner")
        digits = action["digits"]
        if not isinstance(digits, list) or len(digits) > 9 or len(digits) != len(set(digits)):
            raise ValueError("Notes must be an array of distinct digits")
        for d in digits:
            _digit(d)
        if any(c in state["digits"] for c in cells):
            raise ValueError("Clear an entered digit before adding notes to its cell")
        for c in cells:
            if digits:
                state[action["mode"] + "Notes"][c] = sorted(digits)
            else:
                state[action["mode"] + "Notes"].pop(c, None)
    elif kind == "color":
        color = action["color"]
        if color is not None and (not isinstance(color, str) or not COLOR.fullmatch(color)):
            raise ValueError("Use a six-digit hex color or null to clear it")
        for c in cells:
            if color is None:
                state["colors"].pop(c, None)
            else:
                state["colors"][c] = color
    elif kind == "clear":
        for c in cells:
            for field in ("digits", "centerNotes", "cornerNotes", "colors"):
                state[field].pop(c, None)


def _rule_violations(puzzle, values):
    """Check only displayed entries, with no propagation/search or hidden answer."""
    failures = []
    houses = [(f"row-{r}", [f"r{r}c{c}" for c in range(1, 10)]) for r in range(1, 10)]
    houses += [(f"column-{c}", [f"r{r}c{c}" for r in range(1, 10)]) for c in range(1, 10)]
    houses += [(f"box-{b+1}", [f"r{r+1}c{c+1}" for r in range(b//3*3, b//3*3+3)
                               for c in range(b%3*3, b%3*3+3)]) for b in range(9)]
    for name, cells in houses:
        shown = [values[c] for c in cells if c in values]
        if len(shown) != len(set(shown)):
            failures.append({"id": name, "reason": "A digit repeats in this house.", "cells": cells})
    for clue in puzzle["constraints"]:
        cells = clue["cells"]
        kind = clue["type"]
        shown = [values[c] for c in cells if c in values]
        complete = len(shown) == len(cells)
        bad = False
        if kind in ("odd", "even"):
            bad = any(v % 2 != (1 if kind == "odd" else 0) for v in shown)
        elif kind == "nonrepeat":
            bad = len(shown) != len(set(shown))
        elif kind == "killer":
            bad = len(shown) != len(set(shown)) or sum(shown) > clue["sum"] or (complete and sum(shown) != clue["sum"])
        elif kind == "renban":
            bad = len(shown) != len(set(shown)) or (bool(shown) and max(shown)-min(shown) >= len(cells))
        elif kind == "nabner":
            bad = any(abs(a-b) < 2 for i, a in enumerate(shown) for b in shown[i+1:])
        elif kind in ("thermo", "whisper", "kropki-white", "kropki-black"):
            for a, b in zip(cells, cells[1:]):
                if a in values and b in values:
                    x, y = values[a], values[b]
                    bad |= {"thermo": x >= y, "whisper": abs(x-y) < clue.get("difference", 5),
                            "kropki-white": abs(x-y) != 1, "kropki-black": max(x,y) != 2*min(x,y)}[kind]
        elif kind == "palindrome":
            bad = any(a in values and b in values and values[a] != values[b] for a, b in zip(cells, reversed(cells)))
        elif kind == "xv":
            missing = len(cells)-len(shown)
            bad = not sum(shown)+missing <= clue["sum"] <= sum(shown)+9*missing
        elif kind == "quadruple":
            # Each written occurrence needs its own surrounding cell. Unfilled
            # cells can still supply missing occurrences; no search is done.
            required = {digit: clue["digits"].count(digit) for digit in clue["digits"]}
            missing_occurrences = sum(max(0, count-shown.count(digit)) for digit, count in required.items())
            bad = missing_occurrences > len(cells)-len(shown)
        elif kind == "diagonal":
            bad = len(shown) != len(set(shown))
        elif kind == "between":
            inside = [values[c] for c in cells[1:-1] if c in values]
            bad = any(v in (1, 9) for v in inside)
            for endpoint in (cells[0], cells[-1]):
                if endpoint in values:
                    signs = {(v > values[endpoint])-(v < values[endpoint]) for v in inside}
                    bad |= 0 in signs or (-1 in signs and 1 in signs)
            if cells[0] in values and cells[-1] in values:
                lo, hi = sorted((values[cells[0]], values[cells[-1]]))
                bad |= hi-lo < 2 or any(not lo < v < hi for v in inside)
        elif kind in ("entropic", "modular"):
            for i in range(len(cells)-2):
                categories = [(values[c]-1)//3 if kind == "entropic" else values[c] % 3
                              for c in cells[i:i+3] if c in values]
                bad |= len(categories) != len(set(categories))
        elif kind == "zipper":
            middle = len(cells)//2
            center = cells[middle]
            bounds = [(values[center], values[center])] if center in values else [(1, 9)]
            for a, b in zip(cells[:middle], reversed(cells)):
                pair = [values[c] for c in (a, b) if c in values]
                missing = 2-len(pair)
                bounds.append((sum(pair)+missing, sum(pair)+9*missing))
            bad = max(lo for lo, _ in bounds) > min(hi for _, hi in bounds)
        elif kind == "region-sum":
            # Deliberately repeat the direct geometric definition instead of
            # calling the engine's compiler or support calculation.
            segments = []
            previous = None
            for cell in cells:
                box = ((int(cell[1])-1)//3, (int(cell[3])-1)//3)
                if box != previous:
                    segments.append([])
                segments[-1].append(cell)
                previous = box
            bounds = []
            for segment in segments:
                total = sum(values[c] for c in segment if c in values)
                missing = sum(c not in values for c in segment)
                bounds.append((total+missing, total+9*missing))
            bad = max(lo for lo, _ in bounds) > min(hi for _, hi in bounds)
        elif kind == "arrow":
            bulb = clue["bulb"]
            if bulb in values:
                bad = sum(shown) > values[bulb] or (complete and sum(shown) != values[bulb])
            cells = [bulb] + cells
        if bad:
            failures.append({"id": clue["id"], "reason": "Displayed digits violate this " + kind + " rule.", "cells": cells})
    return failures


def progress(session):
    puzzle = session["puzzle"]
    values = {**givens(puzzle), **session["state"]["digits"]}
    violations = _rule_violations(puzzle, values)
    return {"filledCells": len(values), "complete": len(values) == 81,
            "validComplete": len(values) == 81 and not violations, "visibleConflicts": violations,
            "scope": "Direct checks of displayed digits only; no candidate propagation or hidden solution."}


def snapshot(session):
    _check_session(session)
    return {k: deepcopy(session[k]) for k in ("runId", "puzzleId", "puzzle", "basis", "basisHash", "actor", "state", "status", "summary")} | {
        "progress": progress(session), "eventCount": len(session["events"]),
        "explanationsAre": "Recorded solver claims, not independently certified proofs."}


def inspect(session, request=None):
    """Read selected public cells/house/clue; notes are exactly the solver's notes."""
    puzzle = _check_session(session)
    request = request or {}
    if not isinstance(request, dict) or set(request) - {"cell", "house", "clue"} or len(request) > 1:
        raise ValueError("Inspect accepts exactly one cell, house or clue, or no filter")
    cells, clue = CELLS, None
    if "cell" in request:
        cells = [_cell(request["cell"])]
    elif "house" in request:
        house = request["house"]
        match = re.fullmatch(r"(row|column|box)-([1-9])", house) if isinstance(house, str) else None
        if not match:
            raise ValueError("House must be row-1..9, column-1..9 or box-1..9")
        kind, number = match[1], int(match[2])
        cells = [c for c in CELLS if (int(c[1]) if kind == "row" else int(c[3]) if kind == "column"
                  else ((int(c[1])-1)//3)*3 + (int(c[3])-1)//3 + 1) == number]
    elif "clue" in request:
        clue = next((c for c in puzzle["constraints"] if c["id"] == request["clue"]), None)
        if clue is None:
            raise ValueError("Unknown clue ID")
        cells = ([clue["bulb"]] if "bulb" in clue else []) + clue["cells"]
    fixed, state = givens(puzzle), session["state"]
    return {"runId": session["runId"], "puzzleId": puzzle["id"], "clue": deepcopy(clue),
            "cells": [{"cell": c, "given": fixed.get(c), "digit": state["digits"].get(c),
                       "centerNotes": list(state["centerNotes"].get(c, [])),
                       "cornerNotes": list(state["cornerNotes"].get(c, [])), "color": state["colors"].get(c)} for c in cells],
            "relatedClues": [deepcopy(c) for c in puzzle["constraints"] if set(cells) & set(c["cells"] + ([c["bulb"]] if "bulb" in c else []))],
            "note": "No candidates were calculated. Notes and entries are the solver's own work."}


def apply_action(session, action, puzzle=None):
    """Return a new session, preserving original on failure. No solver is called."""
    public = _check_session(session, puzzle)
    if session["status"] != "in-progress":
        raise ValueError("This attempt has ended; start a new run to continue")
    if len(session["events"]) >= 2000:
        raise ValueError("This run has reached its2000-event limit")
    if not isinstance(action, dict):
        raise ValueError("Action must be an object")
    out = deepcopy(session)
    before = deepcopy(out["state"])
    kind = action.get("type")
    explanation = None
    if kind in BOARD_ACTIONS:
        _board_action(out["state"], action, public)
    elif kind == "step":
        keys = {"type", "title", "observation", "rule", "reasoning", "conclusion", "focusCells", "actions"}
        if set(action) != keys:
            raise ValueError("A step needs title, observation, rule, reasoning, conclusion, focusCells and actions")
        explanation = {k: _text(action[k], k) for k in ("title", "observation", "rule", "reasoning", "conclusion")}
        focus = action["focusCells"]
        if focus:
            _cells(focus)
        elif focus != []:
            raise ValueError("focusCells must be an array")
        actions = action["actions"]
        if not isinstance(actions, list) or len(actions) > 100:
            raise ValueError("A step accepts at most100 board actions")
        for item in actions:
            _board_action(out["state"], item, public)
        out["state"]["selection"] = list(focus)
        explanation["focusCells"] = deepcopy(focus)
    elif kind == "undo":
        if set(action) != {"type"}:
            raise ValueError("undo accepts no other fields")
        if not out["undoStack"]:
            raise ValueError("No board action to undo")
        out["state"] = out["undoStack"].pop()
    elif kind == "finish":
        if set(action) != {"type", "summary"}:
            raise ValueError("finish requires a summary")
        out["summary"] = _text(action["summary"], "summary")
        out["status"] = "complete" if progress(out)["validComplete"] else "stopped"
    else:
        raise ValueError("Unknown action type")
    _validate_state(out["state"], public)
    if kind not in ("undo", "finish") and before != out["state"]:
        out["undoStack"].append(before)
    event = {"index": len(out["events"]), "at": _now(), "type": kind,
             "action": deepcopy(action), "before": before, "after": deepcopy(out["state"]),
             "explanation": explanation}
    out["events"].append(event)
    out["updatedAt"] = event["at"]
    return out


def freeze(session, puzzle=None):
    """Export recorded actions as readable replay steps; it does not invent prose."""
    _check_session(session, puzzle)
    steps = []
    for event in session["events"]:
        explanation = event["explanation"]
        if explanation:
            text = deepcopy(explanation)
        else:
            kind = event["type"]
            text = {"title": {"undo": "Undo the previous board change", "finish": "End this attempt"}.get(kind, "Board action: " + kind),
                    "observation": "", "rule": "", "reasoning": "",
                    "conclusion": session["summary"] if kind == "finish" else "No explanation was recorded for this action.",
                    "focusCells": list(event["after"]["selection"])}
        steps.append({"index": event["index"], "at": event["at"], **text,
                      "explanationRecorded": bool(explanation), "action": deepcopy(event["action"]),
                      "before": deepcopy(event["before"]), "after": deepcopy(event["after"])})
    return {"schemaVersion": VERSION, "id": session["puzzleId"] + "--" + session["runId"],
            "runId": session["runId"], "puzzleId": session["puzzleId"], "puzzleTitle": session["puzzle"]["title"],
            "basis": deepcopy(session["basis"]), "basisHash": session["basisHash"], "actor": deepcopy(session["actor"]),
            "answerAccessEvidence": session["answerAccessEvidence"], "createdAt": session["createdAt"],
            "frozenAt": _now(), "status": session["status"], "summary": session["summary"],
            "initialState": deepcopy(session["initialState"]), "finalState": deepcopy(session["state"]),
            "steps": steps, "events": deepcopy(session["events"]), "progress": progress(session),
            "review": {"explanations": "unreviewed solver claims", "humanDifficulty": "unrated", "humanEnjoyment": "unmeasured"}}

#!/usr/bin/env python3
"""Write and review the five opening hints a play-ready puzzle needs (docs/play-ready.md).

    hints.py guide                 author instructions, with two worked examples
    hints.py packet ID             author: rules, clues, the reviewed opening of the recorded solve
    hints.py write ID < JSON       author: save the five hints (claims are checked against the solution)
    hints.py review-guide          reviewer instructions
    hints.py review-packet ID      reviewer: rules, clues and the five hints only
    hints.py review ID < JSON      reviewer: verdict on the saved hints

Files: hints/<id>.json. The author works from the reviewed solve; the reviewer is a
different agent, in a fresh context, that sees only the puzzle and the hints.
"""
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "playtest"))
import play_steps as ps  # noqa: E402

OUT = ROOT / "hints"
CELL = re.compile(r"r[1-9]c[1-9]")
EQUATION_TERM = rf"\b(?:{CELL.pattern}|[0-9]+)\b"
EQUATION_SIDE = rf"{EQUATION_TERM}(?:\s*[+-]\s*{EQUATION_TERM})*"
EQUATION = re.compile(rf"({EQUATION_SIDE})\s*=\s*({EQUATION_SIDE})")
EXAMPLES = """EXAMPLE A (Amber Snail, hints/path-garden-amber-snail.json; a cage, thermometer and dot puzzle)
 1. Start with the 44-cage, which covers the whole thermometer. The cage has eight different digits, and all nine Sudoku digits add to 45. The missing digit is 1, so the cage contains 2 through 9.
 2. Read those eight digits in increasing order from the bulb to the tip. The first four cells are r3c5=2, r2c5=3, r2c4=4 and r2c3=5. The final four are r3c3=6, r4c3=7, r4c4=8 and r4c5=9.
 3. Follow the black dot from the 6 at r3c3. Its partner must be half of 6, since doubling 6 would go above 9. That gives r3c2=3. The 5-cage needs two more to reach its total, so r4c2=2.
 4. The X below the thermometer tip pairs the 9 at r4c5 with r5c5=1. The black dot from that 1 doubles it, giving r5c4=2. These two digits contribute 3 to the 6-cage, so its remaining cell is r5c3=3.
 5. Follow the V down from the 1 at r5c5 to get r6c5=4. The next black dot could halve or double that 4. The 2 already at r3c5 rules out halving in column 5, so r7c5=8.

EXAMPLE B (Pebble Brook, hints/path-garden-pebble-brook.json; a region-sum line puzzle)
 1. Start where the blue line and the thermometer share the 7-cage. Its cells r2c2, r3c2 and r3c3 must use 1, 2 and 4, the only three distinct digits that sum to 7. Since they form the whole segment in box 1, every blue segment totals 7.
 2. Now read the thermometer from its bulb at r2c2 through r3c2 to its tip at r3c3. The digits must increase in that order, so r2c2=1, r3c2=2 and r3c3=4.
 3. In box 5 the blue segment is just r4c4, so r4c4=7. The same applies to r6c2 in box 4 and r7c7 in box 9, so r6c2=7 and r7c7=7. This leaves 8 for r6c1 to complete the 15-cage.
 4. The blue segment in box 3 uses 1, 2 and 4 in r1c7, r2c7 and r3c8, since three distinct digits must sum to 7. The 4-cage at r3c8 and r3c9 needs 1 and 3. Only 1 fits both clues at r3c8, so r3c8=1 and r3c9=3.
 5. In box 7 the blue segment uses 1, 2 and 4 in r7c1, r7c2 and r8c3. If r7c2 were 1 or 2, its partner r8c2 would need more than 9 to reach 12. So r7c2=4 and r8c2=8, leaving 1 and 2 for r7c1 and r8c3.
"""
GUIDE = """HINT AUTHOR GUIDE

You write the five opening hints published with one variant sudoku. A solver who is stuck
reads them in order, one at a time, and stops as soon as they can carry on alone.

COMMANDS (the only commands you may run)
  PREFIX guide
  PREFIX packet ID
  PREFIX write ID <<'H'
  {"items": ["Hint 1 text.", "Hint 2 text.", "Hint 3 text.", "Hint 4 text.", "Hint 5 text."],
   "claims": [{"cell": "r4c6", "value": 7}, {"cell": "r5c6", "candidates": [1, 3]}, {"cell": "r2c2", "notValue": 9}],
   "author": "your model name"}
  H
  JSON: one line per string, plain ASCII, no double quotes or backslashes inside strings.

WHAT THE FIVE HINTS ARE
 - Five numbered paragraphs, no titles. Together they walk the solver through the OPENING of the
   solve, starting from the printed puzzle with nothing filled in. They are a sequence: hint 2 may
   rely on what hint 1 established, and so on. They are not a full walkthrough.
 - Hint 1 points the solver at the right clues and gives the first fact (often a digit set for a
   cage or line), usually without placing a digit yet. Placements normally begin by hint 2 or 3.
 - By the end of hint 5 the solver should have a real foothold: several placed digits and the
   key idea of the puzzle in hand. Hint 5 may end by pointing at what to do next.
 - Each hint is one paragraph of roughly 25 to 65 words; the tool refuses fewer than 18 or more
   than 80. Plain, direct sentences. Name cells as
   rNcM, cages by their total ("the 17-cage"), boxes by number, lines and arrows by where they
   are. An occasional question ("Could it be 6?") followed by its answer is welcome.
 - Each hint gives the reasoning, not just the result: which clue, which cells, why the other
   options fail. A reader must be able to check every statement against the grid.
 - Use the shortest sound argument. Do not use a long case split in a hint. If the recorded
   solve needed one in its opening, find a shorter argument or choose a different way in; if
   you truly cannot, say so in your final reply and do not write hints.

ACCURACY
 - Work from the packet: the rules, the clue list, and the opening of a recorded solve whose
   steps a second model has already checked. You may reorder or merge those steps, but every
   statement you print must be true of the puzzle and must follow from the printed puzzle plus
   your earlier hints. Do not rely on a digit your hints have not established.
 - A claim's cell must appear in a hint by its rNcM name. "The circle" or "the two cells in
   column 3" names nothing: write r5c5. The tool rejects a claim about a cell no hint names.
 - List in "claims" every cell fact your hints state: {"cell","value"} for a placed digit,
   {"cell","candidates":[..]} for "is one of", {"cell","notValue"} for "is not". The tool checks
   each against the unique solution and rejects the hints if one is false. At least three
   placed digits are required across the five hints.
 - Do not read project files or run code. Use only the commands above.

""" + EXAMPLES + """
FINAL REPLY: use the format your brief asks for. If it gives none, at most 4 lines: puzzle id,
whether write succeeded, how many digits the five hints place, and anything you were unsure of.
"""
REVIEW_GUIDE = """HINT REVIEWER GUIDE

Five opening hints have been written for a variant sudoku that will be published. You
did not write them. Check them as a careful, sceptical solver would: starting from the printed
puzzle with nothing filled in, read hint 1, then 2, and so on.

COMMANDS (the only commands you may run, plus the one under SUPPOSITIONS)
  PREFIX review-guide
  PREFIX review-packet ID
  PREFIX review ID <<'R'
  {"verdict": "sound",
   "hintNotes": ["note on hint 1", "note on hint 2", "note on hint 3", "note on hint 4", "note on hint 5"],
   "summary": "One or two sentences.", "reviewer": "your model name"}
  R
  JSON: one line per string, plain ASCII, no double quotes or backslashes inside strings.

FOR EACH HINT, CHECK
 1. Every statement about the puzzle is true: the cells named are in the clue named, cage totals
    and line cells are as printed, arithmetic is right.
 2. Every conclusion follows from the rules, the printed clues and what EARLIER hints
    established. Nothing may rely on a digit or fact not yet established. Work each elimination
    yourself: confirm that every other candidate really is impossible.
 3. Nothing important is skipped. If a step needs an unstated reason, that is a gap.
 4. It reads as a hint a person can follow: one paragraph, plain wording, no long case split.

VERDICT
  "sound"    every hint passes all four checks. Wording nitpicks alone do not fail a hint; put
             them in the notes.
  "unsound"  any hint states something false, draws a conclusion that does not follow, or leaves
             a real gap. Say exactly which hint and what is wrong, so an author can fix it.
The digits stated in the hints have already been checked against the solution, so a wrong
digit is not what you are looking for: you are checking the REASONS. Do not read project files or
run code. Never mark sound unless you completed every check yourself.

SUPPOSITIONS
A hint that makes the solver carry more than five supposed digits before a clash, or a second
guess inside a supposition, or that splits one supposition across two hints, is unsound. Count
as the five-move rule defines: after "if ... were" or "suppose", each digit that is only true
inside the supposition is one move, including the clashing one and excluding the supposed digit
and facts already true on the board. After recording your verdict, record the counts in one
more command. List every hint (1-5) that supposes anything; use "steps":[] when none does:
  python3 scripts/chain_count.py record-hints ID '{"by":"your model name","steps":[{"step":4,"moves":1,"nested":false,"options":1}]}'
"step" is the hint number. "nested" is true only when a second "if" inside the supposition is
followed for two or more moves. "options" is how many alternatives each need two or more moves
to kill; use 1 for an ordinary supposition or a list of cases that each die at once.

FINAL REPLY: use the format your brief asks for. If it gives none, at most 4 lines: puzzle id,
verdict, the weakest hint and why, whether review succeeded.
"""


def tracker():
    path = ROOT / "tracker/play-ready.json"
    if not path.exists():
        raise SystemExit("No tracker yet: run python3 scripts/play_ready.py first.")
    data = json.loads(path.read_text())
    return {p["id"]: p for p in data["puzzles"]}


def load(pid):
    row = tracker().get(pid)
    if not row or not row.get("reviewedRun"):
        raise SystemExit(f"{pid}: no reviewed solve on record; run the editor review, then python3 scripts/play_ready.py.")
    state = json.loads((ROOT / row["reviewedRun"] / "state.json").read_text())
    return row, state


def puzzle_view(state):
    start = dict(state, board=dict(ps.base.board_of(state["full"])), harness="play_steps-1")
    print(f"PUZZLE {state['puzzleId']}: {state['full'].get('title')}")
    ps.show(start)


def packet(pid):
    row, state = load(pid)
    puzzle_view(state)
    review = state["review"]
    print("\nOPENING OF THE RECORDED SOLVE")
    print("Each entry shows what was placed and its accepted argument, preferring the editor's correction when present. "
          "Stop reading where your five hints will stop.")
    shown = 0
    for kind, item, board in ps.replay(state):
        if len(board) >= 30 or shown >= 12:
            break
        if kind == "step":
            cells = " ".join(f"{c}={d}" for c, d in item["cells"].items()) or "no digits"
            prose = "\n  ".join(ps.step_prose(ps.reviewed_step_record(state, item)))
            print(f"\n- Step {item['n']} (board at {len(board)}/81): {cells}\n  {prose}")
            shown += 1
        elif kind == "reveal":
            e = (review.get("reveals") or {}).get(item["cell"])
            print(f"\n- The blind solver was stuck here and was given {item['cell']}={item['digit']} (board at {len(board)}/81)."
                  + (f"\n  Editor's proof: {e.get('reason') or e.get('deduction', '')}" if e and e["verdict"] == "proved" else "\n  No proof on record."))
            shown += 1
        elif kind == "fill":
            print("\n- Plain sudoku fills: " + " ".join(f"{c}={d}" for c, d in item["cells"].items()))
    prior = OUT / f"{pid}.json"
    if prior.exists():
        h = json.loads(prior.read_text())
        if (h.get("review") or {}).get("verdict") == "unsound":
            print("\nAN EARLIER SET OF HINTS FOR THIS PUZZLE WAS REJECTED BY THE REVIEWER. Fix these problems:")
            for i, (text, note) in enumerate(zip(h["items"], h["review"]["hintNotes"]), 1):
                print(f" {i}. {text}\n    Reviewer: {note}")
            print(" Summary:", h["review"].get("summary"))
    print(f"\nNow write the five hints with: PREFIX write {pid}")


def write(pid):
    row, state = load(pid)
    try:
        data = json.loads(sys.stdin.read())
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Could not read JSON: {exc}. Nothing was saved.")
    items = data.get("items")
    if not isinstance(items, list) or len(items) != 5 or any(not isinstance(t, str) for t in items):
        raise SystemExit('"items" must be exactly five strings. Nothing was saved.')
    for i, text in enumerate(items, 1):
        words = len(text.split())
        if not 18 <= words <= 80:
            raise SystemExit(f"Hint {i} has {words} words; keep each hint between about 25 and 65 (limits 18-80). Nothing was saved.")
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        raise SystemExit('"claims" must list every cell fact the hints state. Nothing was saved.')
    solution, text_all, placed, bad = state["solution"], " ".join(items), 0, []
    for claim in claims:
        cell = claim.get("cell") if isinstance(claim, dict) else None
        if cell not in solution:
            raise SystemExit(f"Claim {claim}: needs a cell like r4c6. Nothing was saved.")
        if cell not in text_all:
            raise SystemExit(f"Claim about {cell}: that cell is not named in any hint. Nothing was saved.")
        actual = solution[cell]
        if "value" in claim:
            placed += 1
            ok = actual == claim["value"]
        elif "candidates" in claim:
            ok = actual in claim["candidates"]
        elif "notValue" in claim:
            ok = actual != claim["notValue"]
        else:
            raise SystemExit(f"Claim {claim}: use value, candidates or notValue. Nothing was saved.")
        if not ok:
            bad.append(cell)
    if bad:
        raise SystemExit(f"FALSE CLAIMS at {', '.join(bad)}: the hints state something untrue about these cells. Recheck the reasoning. Nothing was saved.")
    stated = {left for hint in items for left, right in EQUATION.findall(hint)
              if CELL.fullmatch(left) and re.fullmatch(r"[1-9]", right)}
    missing = sorted(stated - {c["cell"] for c in claims if "value" in c})
    if missing:
        raise SystemExit(f"The hints place {', '.join(missing)} but those placements are not in claims. Nothing was saved.")
    if placed < 3:
        raise SystemExit("The five hints must place at least three digits between them. Nothing was saved.")
    design = ROOT / "designs" / f"{pid}.json"
    OUT.mkdir(parents=True, exist_ok=True)
    record = {"id": pid, "kind": "opening-hints", "schemaVersion": 1, "title": state["full"].get("title"),
              "items": items, "claims": claims, "claimsChecked": True, "placedDigits": placed,
              "sourceRun": row["reviewedRun"], "designSha256": hashlib.sha256(design.read_bytes()).hexdigest(),
              "author": str(data.get("author") or "unnamed model"), "writtenAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "provenance": "Agent-written from an agent-reviewed blind solve. Stated cell facts are checked against the proved unique "
                            "solution; the reasoning is checked by a separate agent review, recorded under review."}
    (OUT / f"{pid}.json").write_text(json.dumps(record, indent=1) + "\n")
    print(f"Saved five hints for {pid}: {placed} placed digits, {len(claims)} claims checked. Awaiting review.")


def review_packet(pid):
    _, state = load(pid)
    path = OUT / f"{pid}.json"
    if not path.exists():
        raise SystemExit(f"{pid}: no hints written yet.")
    puzzle_view(state)
    print("\nTHE FIVE OPENING HINTS TO CHECK (read in order, from the empty grid)")
    for i, text in enumerate(json.loads(path.read_text())["items"], 1):
        print(f"\n {i}. {text}")
    print(f"\nNow record your verdict with: PREFIX review {pid}")


def review(pid):
    path = OUT / f"{pid}.json"
    if not path.exists():
        raise SystemExit(f"{pid}: no hints written yet.")
    try:
        data = json.loads(sys.stdin.read())
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Could not read JSON: {exc}. Nothing was recorded.")
    notes = data.get("hintNotes")
    if data.get("verdict") not in ("sound", "unsound") or not isinstance(notes, list) or len(notes) != 5 or any(not isinstance(n, str) or len(n.strip()) < 10 for n in notes):
        raise SystemExit('"verdict" must be sound or unsound and "hintNotes" five strings saying what you checked or found. Nothing was recorded.')
    record = json.loads(path.read_text())
    record["review"] = {"verdict": data["verdict"], "hintNotes": notes, "summary": str(data.get("summary") or ""),
                        "reviewer": str(data.get("reviewer") or "unnamed model"), "type": "agent-review",
                        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    record.setdefault("reviewHistory", []).append(record["review"])
    path.write_text(json.dumps(record, indent=1) + "\n")
    print(f"Review recorded for {pid}: {data['verdict']}, by {record['review']['reviewer']}, with {len(notes)} notes "
          f"({', '.join(str(len(n.split())) for n in notes)} words). Now record the supposition counts (see the guide).")


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    if argv[0] == "guide":
        return print(GUIDE)
    if argv[0] == "review-guide":
        return print(REVIEW_GUIDE)
    if len(argv) < 2:
        raise SystemExit(__doc__)
    {"packet": packet, "write": write, "review-packet": review_packet, "review": review}[argv[0]](argv[1])


if __name__ == "__main__":
    main(sys.argv[1:])

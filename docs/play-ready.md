# Play ready: what a puzzle needs before it is finished

`scripts/play_ready.py` checks every design in `designs/` against this list and
writes `tracker/play-ready.json` and `tracker/play-ready.md`. It only collects
evidence that already exists; it never runs a model.

## The eight requirements

1. **Finished puzzle.** A title, the rules in plain sentences and the artwork, in one
   design file.
2. **One solution, proved.** The engine finds exactly one completion and exhausts the
   search.
3. **Solution grid.** The full answer, kept apart from the design file.
4. **Renders correctly.** The renderer draws every rule type the puzzle uses. This is
   checked once per rule type (`tracker/render-checks.json`), not afresh for every
   edit.
5. **A complete recorded solve.** At least one blind agent solve that reaches 81/81
   with every digit checked. The tracker verifies the recorded grid against the
   current givens and typed clues, and the run must have been started from a puzzle
   with the same givens and clues. A title or colour change keeps the match; a
   changed clue does not. Digits revealed to the solver along the way are acceptable
   provided requirement 6 still holds.
6. **No long trial and error.** A second agent has read the whole solve and judged
   that every deduction a solver needs, including any spot where the blind solver got
   stuck, has a complete argument a person could find. A puzzle fails here if any
   needed step is only provable by a long case split, or if a needed digit has no
   proof at all. "Long" is defined by the five-move rule in
   [contradiction-length.md](contradiction-length.md): a supposition may carry at
   most five supposed digits, with no inner "if". The editor records the count for
   every supposition with `scripts/chain_count.py`.
7. **Difficulty estimate.** The editor's 1 to 10 estimate from the reviewed solve:
   1-2 trivial, 3-4 approachable, 5-6 moderate, 7-8 challenging, 9-10 expert only.
8. **Five opening hints, reviewed.** See below.

Not required: a human test solve, human-calibrated difficulty, a "fun" rating or a
print proof.

A puzzle that has been set aside (parked, dropped or superseded) stays in the tracker
with all its evidence. See [process.md](process.md).

## The five opening hints

The five hints are a **sequence of opening deductions**, each building on the last.
They are not five ever-stronger versions of one deduction and not a walkthrough.
Hint 1 usually establishes digit sets and points at the right clues; placements
begin by hint 2 to 4; hint 5 often ends with a direction for what to do next.

File: `hints/<puzzle-id>.json`, written and reviewed through `scripts/hints.py`
(author: `guide`, `packet`, `write`; reviewer: `review-guide`, `review-packet`,
`review`).

    {"id": "<puzzle-id>", "kind": "opening-hints", "schemaVersion": 1,
     "items": ["hint 1", "hint 2", "hint 3", "hint 4", "hint 5"],
     "claims": [{"cell": "r4c6", "value": 7}, {"cell": "r5c6", "candidates": [1, 3]}],
     "claimsChecked": true, "placedDigits": 5,
     "sourceRun": "<the reviewed solve the hints were written from>",
     "designSha256": "<hash of the design file the hints describe>",
     "review": {"verdict": "sound", "hintNotes": [x5], "reviewer": "<model>", "at": "..."}}

Rules:

- **Five numbered paragraphs, no titles**, about 25 to 65 words each.
- **A sequence from the initial puzzle.** Hint 2 may rely on hint 1, and so on.
  Nothing may rely on a digit the hints have not established or that is not a printed
  given in that exact edition.
- **Opening only.** By the end of hint 5 the solver has a real foothold: at least
  three placed digits and the puzzle's key idea.
- **Reasoning included, shortest sound argument.** No long case split inside a hint.
  A ruled-out case in a hint should carry at most three supposed digits.
- **True.** Every cell fact stated is listed in `claims` and checked against the
  unique solution when the hints are saved; a false claim rejects the whole set.
- **Reviewed.** A separate agent that sees only the puzzle and the five hints checks
  each one step by step and records `sound` or `unsound`. Unsound hints go back to an
  author with the reviewer's notes. Checked claims show the digits are right; the
  review shows the reasons are right.
- **Current.** Hints are tied to the design file's hash. Any edit to the design file
  makes them a draft again until they are rewritten or re-saved against the new file.

## Rendering

A rule type counts as checked once a puzzle using it has been drawn by the renderer
(`web/render.js`) and looked at. All twenty rule types are checked today. Two
caveats: cages without totals and the extra diagonal are faint, and several line
types are told apart by colour and dash style, which would need attention in a
black-and-white edition.

When you add a rule type, or change how one is drawn, render a puzzle that uses it,
look at it, and add or update its entry in `tracker/render-checks.json`.

The tick is per rule type, not per puzzle. It does not cover a new arrangement of
familiar clues: several arrows sharing one circle, two lines along the same cells, a
mark inside a bulb. Those are looked at when the puzzle is constructed and again
before it is called finished (`skills/1-construct`, `skills/8-play-ready`).

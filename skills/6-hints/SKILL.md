---
name: hints
description: Write the five sequential opening hints for a puzzle from its reviewed solve route, with every stated digit checked against the solution. Use when the tracker's next action is write-hints.
---

# 6. Hints

Outcome: `hints/<id>.json` with five opening hints whose stated digits have all been
checked. They still need the independent review in `skills/7-hint-review`.

The hints are a **sequence of opening deductions**: a solver who is stuck reads them
one at a time and stops as soon as they can carry on. They are not a walkthrough and
not five strengths of one hint. Standard and examples: `docs/play-ready.md`,
`hints/path-garden-amber-snail.json`.

The author works from the reviewed route, so it is answer-aware. A subagent keeps
your context clean and is the normal choice; you may also write them yourself.

## Steps

1. Make sure the tracker is current: `python3 scripts/play_ready.py`.
2. Start a subagent with the brief below.
3. Confirm the write succeeded: the tracker shows 5 hints as `~` (drafted, awaiting
   review).

## Brief for the hint author

Replace ID with the puzzle id.

> ROLE: writer of the five opening hints published with one variant sudoku.
>
> Every call is a fresh shell, run from the project root.
>
>     PREFIX = python3 scripts/hints.py
>
> Run `PREFIX guide` and follow it exactly, then `PREFIX packet ID` to get the rules,
> clues, the solution-checked opening of the reviewed route and the format. Write the
> hints and submit them with `PREFIX write ID` as the guide describes (JSON on stdin
> via a heredoc). If the write is rejected, fix what it names and resubmit. One
> command per tool call, no pipes. Do not read other files, run other programs, or
> write scripts or scratch files.
>
> Each hint must be a true, checkable deduction that a solver could follow from the
> printed puzzle plus the earlier hints. State the reason for every elimination, name
> boxes correctly, and name every cell explicitly: "the two cells in column 3" does
> not name them. When a hint rules out a case, give the short chain that kills it and
> state the result; never leave the solver an unguided case test. A ruled-out case
> may carry at most three supposed digits before the clash and no second "if". State
> a hypothetical placement in conditional prose ("would put 8 at r4c5"), never as
> r4c5=8: the tool reads any rNcM=d text as a claimed placement. List every cell fact
> the hints state in `claims`; claims are established facts, never the rejected
> assumptions of a contradiction. At least three distinct digits must be placed.
> Do not assert anything you have not verified by hand against the packet. If a
> command is denied or fails in a way you cannot fix, stop and report.
>
> FINAL REPLY, two lines: whether the write succeeded; anything in the route you found
> unsound or had to argue differently.

## Notes

- If the author reports that the opening cannot be explained without a long case
  split, that is a finding about the puzzle. Go to `skills/5-refine`; do not accept
  weaker hints.
- Hints are tied to the design file's hash. If the design file changes afterwards,
  they become a draft and must be rewritten or re-saved against the new file.
- After a reviewer rejects a set, run the brief again: `packet` shows the author the
  rejected hints with the reviewer's notes.

Next: `skills/7-hint-review`.

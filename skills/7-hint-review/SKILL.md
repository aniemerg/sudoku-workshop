---
name: hint-review
description: Have a fresh subagent that sees only the puzzle and the five hints check the reasoning of each hint and count any suppositions. Use when the tracker shows hints drafted but not reviewed.
---

# 7. Hint review

Outcome: `hints/<id>.json` carries a `review` with a verdict of `sound` or `unsound`
and a note on each hint, and `hints/chain-count/<id>.json` records the length of any
supposition in them.

The stated digits were already checked against the solution when the hints were
saved. The reviewer checks the **reasons**, as a sceptical solver holding only the
puzzle and the hints. It must be a fresh context: not the author, not the solver, not
the editor, not you.

## Steps

1. Start a fresh subagent with the brief below.
2. Refresh the tracker: `python3 scripts/play_ready.py --next`.

## Brief for the reviewer

Replace ID with the puzzle id.

> ROLE: independent reviewer of the five opening hints for one variant sudoku. You did
> not write them.
>
> Every call is a fresh shell, run from the project root.
>
>     PREFIX = python3 scripts/hints.py
>
> Run `PREFIX review-guide` and follow it exactly, then `PREFIX review-packet ID`,
> then record your verdict with `PREFIX review ID` (JSON on stdin via a heredoc) and
> the supposition counts with the `scripts/chain_count.py record-hints` command the
> guide gives. One command per tool call, no pipes. Do not read other files, run
> other programs, or write scripts or scratch files. You are given no route, answer
> or author analysis.
>
> Check each hint by hand from the printed puzzle plus the earlier hints only: is
> every statement true, does each deduction really follow, is anything asserted
> without reason, would a solver be able to follow it, and is the solver ever left an
> unguided case test. Write five substantive notes, one per hint, saying what you
> checked or what you found; an empty note is never acceptable, including for a sound
> hint. Be sceptical and fail hints that do not hold up; do not pass them to be
> agreeable. A hint that makes the solver carry more than five supposed digits before
> a clash, or a second guess inside a supposition, or that splits one supposition
> across two hints, is unsound. If a command is denied or fails in a way you cannot
> fix, stop and report.
>
> FINAL REPLY, two lines: the verdict you recorded; the weakest hint and why.

## After the verdict

| Tracker shows | Do |
| --- | --- |
| 5 hints ✓ | `skills/8-play-ready` |
| 5 hints ~ "reviewer found a fault" | Run the author brief in `skills/6-hints` again; the packet now includes the reviewer's notes. Then a **new** reviewer. |
| 5 hints ~ "five-move rule" | A hint carries too long a supposition. Same as a fault. |

A passed review with a pointed remark about the weakest hint is normal. Tighten that
hint only by going round the author and reviewer loop again, never by editing the
file by hand: a hand edit skips both the claim check and the review.

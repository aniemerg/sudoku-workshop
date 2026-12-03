---
name: edit
description: Have a second fresh subagent review a recorded solve step by step, correct weak arguments, count every supposition under the five-move rule and estimate difficulty. Use when the tracker's next action is review-route.
---

# 4. Edit

Outcome: the run has a recorded review (`final-route.md`) with a readiness verdict
and a difficulty estimate, and `chain-count.json` with the length of every
supposition.

The editor is answer-aware: it can see the solver's digits, which were all checked.
Its job is the *reasons*. It must be a different context from the solver and from
you, the constructor.

## Steps

1. **Start a fresh subagent** with the brief below. Give it the run name, the model
   name to record as reviewer and, if you have them, neutral pointers such as "the
   solver flagged step 14". Do not give it your intended route.
2. **When it returns,** refresh the tracker:

   ```sh
   python3 scripts/play_ready.py --next
   ```

## Brief for the editor

Replace RUN with the run folder name.

> ROLE: editor reviewing one recorded blind solve of a variant sudoku, to decide
> whether a person could follow the route.
>
> Every call is a fresh shell, run from the project root.
>
>     PREFIX = python3 playtest/play_steps.py playtest/runs/RUN
>
> First run `PREFIX editor-guide` and follow it exactly. Then use `PREFIX route`
> (page with `PREFIX route FROM TO` if long) to read the rules, clues and recorded
> route, and record your work with `PREFIX review-step`, `PREFIX review-reveal` (for
> any revealed digit: find a real hand proof from the board at that moment, or mark
> it unproved) and finally `PREFIX review-finish`. One command per tool call, no
> pipes. Do not read other files, do not run other programs or write scripts or
> scratch files, and do not look for the solution; check each deduction by hand from
> the board shown. Where the solver used a proof by contradiction, look for a shorter
> direct argument; if there is none, count it by the five-move rule as the guide
> describes and write the count in the corrected step. Be sceptical: mark steps that
> assert a digit without a reason, check every stated clash really involves cells
> that share a row, column, box or clue, and check each step's digits are provable at
> the moment they are placed. After review-finish, record the supposition counts with
> the `scripts/chain_count.py record` command the guide gives. If a command is denied
> or fails in a way you cannot fix, stop and report; do not work around it.
>
> FINAL REPLY, four lines: the readiness you recorded; how many steps you corrected or
> flagged; whether any step needs long trial and error (which); your difficulty
> estimate 1-10.

## What the verdict means

| Tracker shows | Meaning | Do |
| --- | --- | --- |
| No long T&E ✓, Difficulty ✓ | The route is sound and short enough. | `skills/6-hints` |
| No long T&E ✗ | A step breaks the five-move rule, a digit has no proof, or the editor said needs-work. The note names the step. | `skills/5-refine` |
| No long T&E · | The review was finished but no supposition count was recorded. | Have a fresh subagent count it with the count-only brief below. |
| readiness `not-suitable` | The editor thinks the puzzle is not worth repairing. | Read the reasons. Refine, or set the puzzle aside with them. |

If the editor's difficulty is far from your target, believe the editor. Do not ask a
second editor in the hope of a lower number.

## Count-only brief

Use this when a reviewed run has no `chain-count.json`, or to audit counts you doubt.
Replace RUNS with one or more run folder names.

> ROLE: auditor counting the length of every proof by contradiction in reviewed
> sudoku solve routes.
>
> First run `cat docs/contradiction-length.md` and learn the rule. Then for each RUN:
> 1. `cat playtest/runs/RUN/final-route.md` (use `sed -n A,Bp` to page if long). Read
>    every step's reason.
> 2. For every step that supposes, assumes or tests a digit or option ("suppose",
>    "if ... were", "assume", "test", "try", "otherwise", "cannot be X because then
>    ..."), count the moves exactly as the rule defines: digits (or narrowed pairs)
>    true only inside the supposition, including the final clashing one, excluding the
>    supposed digit and excluding facts already true on the board. Count from the text
>    as written; do not shorten it yourself. If a step tests several options, record
>    the longest branch as moves and the number of options that each need two or more
>    moves as options (1 for plain one-move enumeration). nested = true only when an
>    inner "if" is followed for two or more moves.
> 3. Record once per run:
>    `python3 scripts/chain_count.py record playtest/runs/RUN '{"by":"your model name","steps":[{"step":N,"moves":M,"nested":false,"options":1}]}'`
>
> Do not edit any file, do not run other programs, do not judge whether the puzzle is
> good; only count. Be strict and literal: when unsure whether a digit is forced only
> inside the supposition, count it.
>
> FINAL REPLY: one line per run: design, longest count, passes or fails (which steps).

Next: `skills/6-hints`, or `skills/5-refine` after a failure.

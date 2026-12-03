---
name: refine
description: Repair a design that failed verification or editorial review, by one targeted change saved as a new edition. Use when the tracker's next action is refine-route or repair-mathematics.
---

# 5. Refine

Outcome: a new edition, under a new id, that addresses one recorded failure and
nothing else. The parent file is never edited.

Read the failure first: the note in `tracker/play-ready.md`, then the step itself in
the run's `final-route.md`. Name it in one sentence ("step 23 rules out r2c6=9 only
by noticing a cage pair empties r1c4").

## Choose the smallest repair

In order of preference:

1. **A better argument, no change to the puzzle.** If a short direct proof of the
   step exists and the editor missed it, the fix is a second edit pass with that step
   pointed out, not a new clue.
2. **One local clue in the existing vocabulary, at the failing step.** The Copper
   Vine example does this: one two-cell thermometer inside an existing cage, no new
   rule family, cage shapes and colours untouched. See
   `examples/refine_copper_vine_upper_bud.py` and the recorded reasoning in
   `examples/copper-vine-upper-bud-refinement.json`.
3. **A clue proposed by the repair tool.** It reads candidates from the unique
   solution (dots, V/X, small quadruples, parity marks) and keeps the first that
   makes plain propagation decide the stalled cell at that board position:

   ```sh
   python3 scripts/repair_clue.py targeted playtest/runs/<run>:23 --max-clues 1
   python3 scripts/repair_clue.py publish <id>        # writes designs/repair-<id>.json
   ```

   Look at what it chose before publishing. A clue that works for the machine can
   still be visual noise or add a fourth rule family.
4. **Revised geometry.** Move a mark, shorten a line, reshape a cage, within the
   design's `admissibleRepairs`.
5. **A given digit**, only for a puzzle that is otherwise worth keeping and only after
   the above have been considered: `--max-givens 1`. Record the failure, why the
   puzzle merits rescue and how the digit addresses it. Never describe the result as a
   zero-given puzzle.

For a puzzle with several solutions, compare the alternatives privately, identify the
relationship they differ on and fix that relationship. Do not add clues until the
count happens to reach one.

## Record why

In the new edition's file:

```json
"provenance": {"refinementOf": "<parent id>",
               "refinementSummary": "What changed, which recorded step it addresses, and what was preserved."},
"design": {"editionOf": "<parent id>"}
```

Write down the alternative you considered and rejected, as the example does. Update
`compositionContract` if the picture changed.

## Then start again from verification

A changed clue invalidates the parent's proof, solve, difficulty and hints for the
new edition. Run `skills/2-verify`, then a **fresh** blind solve (a new subagent, not
the one that solved the parent), edit and hints. Do not copy the parent's evidence
across.

A repair is a hypothesis. If the fresh solve does not get easier at the named step,
say so and try a different repair; do not stack clues.

## Choose the edition

When the new edition is play ready, keep one:

```sh
python3 scripts/play_ready.py --set-aside <parent id> --outcome superseded --by <new id> --reason "..."
```

If nothing works after a real attempt, park the puzzle with the unresolved question,
or drop it with the reason. Both are acceptable outcomes.

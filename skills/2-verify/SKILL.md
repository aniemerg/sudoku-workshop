---
name: verify
description: Establish that a design is valid, has exactly one solution by two independent solvers, and uses only rule types the renderer draws. Use after constructing or changing a design's clues.
---

# 2. Verify

Outcome: the tracker shows Finished, Unique, Solution and Renders as met for the
design, with a proof tied to the exact file.

```sh
python3 scripts/preflight.py designs/<id>.json --seconds 10
python3 scripts/play_ready.py --verify 5 --seconds 20     # proves any design without a current proof
python3 scripts/independent_check.py designs/<id>.json    # second opinion from Z3 (pip install z3-solver)
```

## Reading the result

| Result | Meaning | Do |
| --- | --- | --- |
| `unique` | One solution, search exhausted. | Go on. |
| `multiple` | At least two solutions. | Back to construction or `skills/5-refine`. Compare the alternatives privately and fix the unresolved relationship. |
| `unsatisfiable` | No solution. | A clue is wrong. `scripts/analyze.py --ablation` can help locate the conflict. |
| `budget-exhausted` | Unknown. | Rerun with more `--seconds` (up to 120). It is not a failure and not a pass. |
| validation error | An unsupported or malformed clue. | Fix the file. Never work around it by moving a rule into prose. |

If the engine and Z3 disagree, stop and report it: one of them has a bug, and
nothing downstream can be trusted until it is found.

## Rendering

The tracker marks Renders `?` when a design uses a rule type that is not in
`tracker/render-checks.json`. All twenty current types are listed. If you added a
type or changed how one is drawn, render a design that uses it
(`node scripts/render_svg.mjs designs/<id>.json`, or the gallery), look at it in a
browser, and add or update the entry with what you saw.

## Notes

- A proof is tied to the design file's SHA-256. Any edit to the file, even to its
  title, needs the proof run again. That is quick; do it.
- Do not print solutions here. `analyze.py` hides them unless asked, and the tracker
  never stores them.

Next: `skills/3-blind-solve`.

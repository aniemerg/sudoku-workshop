# The pipeline

The goal is good puzzles: attractive, with a complete solve a person can follow,
useful opening hints and an honest difficulty estimate. [Play ready](play-ready.md)
is the name for a puzzle that has all of that, with evidence.

Every puzzle goes through the same stages. A puzzle advances when the evidence for
the next stage exists. There are no batches, quotas or fixed shortlists, and a
puzzle never waits for unrelated puzzles to finish.

## Stages

| Stage | Work | Evidence it leaves | Skill |
| --- | --- | --- | --- |
| 1. Construct | Develop a visual idea and a promising opening using variant clues and no given digits. Keep the typed clues and the written rules in step. | `designs/<id>.json` | `skills/1-construct` |
| 2. Verify | Establish that the rules are supported and consistent and that exactly one solution exists. Multiple solutions, a contradiction and an exhausted search budget are three different outcomes. | `tracker/proofs.json` | `skills/2-verify` |
| 3. Blind solve | A fresh agent that has seen nothing but the public puzzle solves it step by step, with one checkable reason per step. | `playtest/runs/<run>/state.json`, `route.md` | `skills/3-blind-solve` |
| 4. Edit | A second agent checks every step, repairs gaps in the explanation, counts every supposition and estimates difficulty. | `final-route.md`, `chain-count.json` | `skills/4-edit` |
| 5. Refine | Only when stage 2 or 4 fails. Address the recorded failure and nothing else, as a new edition. | a new design file | `skills/5-refine` |
| 6. Hints | Write five sequential opening hints from the reviewed route. Stated digits are checked against the solution. | `hints/<id>.json` | `skills/6-hints` |
| 7. Hint review | A fresh agent that sees only the puzzle and the hints checks the reasoning. | `review` inside the hints file | `skills/7-hint-review` |
| 8. Play ready | All eight requirements hold. | `tracker/play-ready.md` | `skills/8-play-ready` |

This is a graph with refinement loops, not a ritual to repeat in order. The tracker
places each puzzle at the furthest point its evidence supports and names the next
action:

```sh
python3 scripts/play_ready.py --next
```

Different tasks for one puzzle can run together when their dependencies allow. A
missing hint review does not need another solve. A changed colour does not need
another proof.

## Outcomes other than play ready

At any stage a puzzle may be **parked** with a concrete unresolved question,
**dropped** because it does not meet quality expectations, or **superseded** by a
better edition of the same design. Record the outcome and the reason:

```sh
python3 scripts/play_ready.py --set-aside ID --outcome parked --reason "What is unresolved"
python3 scripts/play_ready.py --set-aside ID --outcome superseded --by NEW_ID --reason "Why the new edition is better"
python3 scripts/play_ready.py --reopen ID
```

Setting a puzzle aside holds its work. It deletes nothing and changes nothing about
what its evidence says. A parked puzzle resumes when there is a useful new approach,
not because a queue is empty. Do not retire a puzzle after some fixed number of
attempts; repeat work only for a concrete new hypothesis.

Normally keep one edition per visual design. When an original and a repaired edition
are both ready, choose one and supersede the other. A different difficulty rating
alone is not a reason to keep both. A shared subject, line shape or rule type alone
does not make two puzzles duplicates.

## Construct without given digits

Start every new construction from an empty grid, and aim in particular for
approachable puzzles at 2, 3 and 4 out of 10. Do not sprinkle given digits to make a
first construction work, to improve engine propagation or to fill a quota. Cage
totals and quadruple labels are counted separately from givens. A numbered one-cell
cage is a given in another notation and is rejected. `lab/construction_policy.py`
enforces this for any design that declares the policy.

Without givens, ease has to be designed in. Adding clues until the engine's
propagation finishes does not make a puzzle easy for a person. Plan the middle as
carefully as the opening. A useful draft screen allows only ordinary Sudoku singles,
simple line bounds, short cage sums with at most two unknown cells and visible
extreme-sum sets, and reports where that restricted repertoire stops. The two
example builders (`examples/build_sundial.py`, `examples/build_copper_vine.py`) do
exactly this. The screen guides construction. A blind solver may still miss the
local route, find a harder one or find the solve repetitive, and the editor's
judgement, not the screen, sets the rating.

## Late rescue with a given digit

A later refinement may add given digits to rescue a puzzle that is failing but
otherwise worth keeping. Record the specific failure, why the motif or the solving
experience merits rescue, and how the chosen digit addresses that failure. Prefer a
small purposeful change to scattered anchors. Save the rescue as a new edition, and
check its mathematics and its actual changed solve, including whether the digit
removes an intended discovery. Do not present a rescue as a successful zero-given
construction, and do not carry the parent's solve or difficulty over to it. Givens
are an available later repair, not the default route to the easier tiers.

## Blind means blind

Keep three kinds of knowledge apart: what the constructor knows, what a blind solver
sees, and what an answer-aware editor sees.

- Start every blind solve in a **fresh, isolated agent context**. Never reuse an
  agent that built, solved or reviewed this or another puzzle: similarly named cells
  and clues leak across tasks. Give it only the solve tool and the run name.
- The same goes for the hint reviewer, who must see only the puzzle and the hints.
- A contaminated attempt is process evidence, not difficulty evidence. Keep it,
  label it and run a clean one.
- Correct digits alone do not show that the written reasoning is sound or findable.
- A stalled agent does not prove a puzzle is hard or unfinishable.

## Edit from the actual route

Review the whole chronological record, not just the final grid. Notice where the
solver starts, changes clue families, returns to an earlier relation, gets stuck,
uses a conditional argument or spends a long stretch copying candidates. Apply the
[five-move rule](contradiction-length.md) to every supposition. Send sound, suitable
routes on to hints; send concrete failures to refinement with the failing step
named. If a solver names one difficult handoff, prefer a specific local repair to
unrelated clues scattered across the drawing.

## Review visual changes in proportion

A small local mark, a purposeful given or a wording correction keeps the earlier
visual assessment when it leaves the composition and legibility materially
unchanged. Rerouting the principal lines, reshaping cages, changing the motif or an
important symmetry, adding a visually dominant rule family or altering contrast
enough to affect reading justifies a fresh look. Judge cumulative edits against the
last reviewed drawing, so that a run of small changes cannot hide a large one.

## Reuse evidence

Mathematical validity, appearance, recorded reasoning and difficulty are separate
evidence. Mathematical checks depend on the givens and the typed clues. Visual checks
depend on the drawing. Hints depend on the exact initial board. Reuse a piece of
evidence only within its scope and rerun only what a change can affect. The tracker
does this bookkeeping: a proof is tied to the design file's hash, a recorded solve to
the grid and clues, and a hint set to the design file's hash.

Keep recorded mistakes, reveals and later corrections. Do not rewrite an attempt to
make it look cleaner. Keep answers out of design files; solution grids live in the
run folder and in spoiler-marked files under `work/`.

## What is not required

A human test solve, a human-calibrated difficulty, a "fun" score or a printed proof
per puzzle. Agent solves and independent editorial review are the evidence. Human
feedback is welcome when it exists and is recorded in the person's own words. A
model's opinion about enjoyment is not a measurement of human enjoyment.

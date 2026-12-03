# The example puzzles, stage by stage

Five finished puzzles and one superseded original. Every file named here is in the
repository; open them as you read. Nothing in this folder is needed to run the
pipeline.

| Puzzle | id | Editor's difficulty | Blind solve | Longest supposition |
| --- | --- | --- | --- | --- |
| Sundial | `atelier-easy-sundial` | 2/10 | 19 reasoned steps, 47 plain fills, 0 reveals, 0 wrong | none |
| Copper Vine | `atelier-easy-copper-vine` | 4/10 | 24 steps, 38 fills, 0 reveals, 0 wrong | 2 moves |
| Copper Vine · Upper Bud | `atelier-easy-copper-vine-upper-bud` | 3/10 | 19 steps, 42 fills, 0 reveals, 0 wrong | 1 move |
| Amber Snail | `path-garden-amber-snail` | 4/10 | 18 steps, 38 fills, 0 reveals, 0 wrong | none |
| Pebble Brook | `path-garden-pebble-brook` | 6/10 | 25 steps, 39 fills, 0 reveals, 0 wrong | 1 move |
| Compass Rose | `atelier-compass-rose` | 6/10 | 24 steps, 11 fills, 0 reveals, 0 wrong | 5 moves |

For the first five rows, the solver, the editor, the hint author and the hint reviewer
were separate runs of the same model, each in its own context; the files record its
name. Compass Rose used different models for different jobs and is described below. The two solver
ratings that differ from the editor's are Amber Snail (solver 3, editor 4) and Pebble
Brook (solver 4, editor 6). The editor's number is the one the tracker uses.

## Where each stage's evidence lives

For a puzzle with id `ID`:

| Stage | File | What to look at |
| --- | --- | --- |
| 1 Construct | `designs/ID.json` | `design.motif`, `design.compositionContract`, the typed `constraints`, the plain `rules` |
| 2 Verify | `tracker/proofs.json` | status `unique`, `exhausted: true`, tied to the design file's hash |
| 3 Blind solve | `playtest/runs/ID-solve/route.md` | the solver's own steps and its closing assessment |
| 4 Edit | `playtest/runs/ID-solve/final-route.md`, `chain-count.json` | the editor's verdict on every step, the difficulty reasons, the count for each supposition |
| 6 Hints | `hints/ID.json` | `items`, and `claims`: every digit the hints state |
| 7 Hint review | `hints/ID.json` → `review`, `hints/chain-count/ID.json` | a note per hint and the verdict |
| 8 Play ready | `tracker/play-ready.md` | one row, eight ticks |

`playtest/runs/ID-solve/state.json` is the machine record behind the two Markdown
files. It contains the solution; do not read it in a context that will solve blind.

## Sundial: building an easy puzzle on purpose

`python3 examples/build_sundial.py` (needs `z3-solver`) rebuilds the design.

The published design is what the builder produces with `z3-solver==4.15.4`. Which
completed grid Z3 returns for a seed depends on the Z3 version, so another version
stops at a different, equally valid Sundial with other cage totals. The same holds
for Copper Vine. The seed numbers below are for 4.15.4.

- `skeleton()` draws the picture with no numbers: a nine-cell spiral thermometer in
  the centre box, four three-cell corner curls, and sixteen cage shapes as rays and
  petals. Colours are assigned so that touching cages differ.
- `TOTALS` fixes the four corner cages at 6 and 24, the extreme sums for three cells.
  That is the planned opening: each must be 1-2-3 or 7-8-9, and its thermometer
  orders them.
- For each seed, Z3 returns a completed grid and the remaining cage totals are read
  off it.
- `elementary()` then tries to solve the result using only thermometer bounds, Sudoku
  singles, cages with at most two unknown cells and the extreme triples. The first
  seed reaches 77 cells, the second 67, the third all 81. The third is kept.
- The candidate is written to `work/atelier-easy-sundial/candidate.json` once the
  engine proves it unique and it passes the zero-givens policy.

The blind solver then found that route without help and rated it 2; the editor agreed.
The screen did not rate the puzzle. It only chose which witness to send to a solver.

## Copper Vine and Upper Bud: one targeted repair

`python3 examples/build_copper_vine.py` builds the original the same way, around one
long diagonal thermometer with an even square at its tip.

Its blind solve was clean (no reveals, no wrong entries, longest supposition two
moves) and the editor rated it 4 against a target of 2 to 3. The record shows where
the extra difficulty sat: at step 23 the solver ruled out a 9 at r2c6 by working out
that the cage would then need 8 and 2 in its other cells, leaving r1c4, a cell
outside the cage, with no digit.

`examples/refine_copper_vine_upper_bud.py` makes the repair and checks it:

- one two-cell thermometer, r2c6 to r1c6, inside an existing cage. No new rule
  family, no cage or colour changed.
- the script asserts the new edition is unique in both solvers, has the same solution
  as the parent, and that the local candidates recorded just before step 23 now admit
  one assignment instead of two.
- [copper-vine-upper-bud-refinement.json](copper-vine-upper-bud-refinement.json) is
  the reasoning it records: the target step, why this clue, and the alternative that
  was considered and rejected.

The repair was a hypothesis until a **fresh** blind solve of the new edition, which
both the solver and the editor rated 3. The original was then set aside as superseded
(`tracker/set-aside.json`). Both stay in the repository with all their evidence.

## Amber Snail and Pebble Brook

No builders are included for these two; their designs, solves and hints are. They are
here for range.

- **Amber Snail** (4/10). Read hint 1 in `hints/path-garden-amber-snail.json`: an
  eight-cell 44-cage must be missing exactly the digit 1, and the thermometer inside
  it then orders 2 to 9. One observation places eight digits, and the dots, the X and
  the V carry it outward. Its route has no supposition at all.
- **Pebble Brook** (6/10). Twelve clues, one of them a region-sum line that visits
  every box once. The editor's difficulty reasons in `final-route.md` name step 8 as
  the hard discovery. Step 19 is the one supposition: assume r3c7 is 8, one digit is
  forced, and a box has nowhere left for its 8. One move, well inside the five-move
  rule.

## Compass Rose: a cold start

This one was not made by the project's author. A fresh agent was given this repository
and one sentence, "Make a new puzzle and take it to play ready", and nothing else.

- **Construct and verify** (Claude Opus). Four drafts. The first three had several
  solutions or no foothold; the fourth added a second ring of two-cell cages and came
  out unique. Its builders were scratch and are not included, which the design file's
  `provenance` says.
- **Blind solve** (Claude Sonnet, fresh context). Complete, no reveals, no wrong
  entries. It rated the puzzle 7 and said two of its written reasons were loose.
- **Edit** (Claude Opus, fresh context). All 24 steps had correct digits; five had
  weak reasons, which the editor replaced. Two case splits, of 4 and 5 moves. The
  second was 6 moves as the solver wrote it; the editor removed an unneeded move, and
  found no direct argument. Difficulty 6.
- **Hints** (Claude Sonnet). The author found a direct argument for the step the
  editor had left as a 4-move case split, so the five hints contain no supposition.
- **Hint review** (Claude Opus, fresh context). Sound; hint 5 named as the weakest.

What it shows:

- **The target was missed and the pipeline said so.** The constructor aimed for 3 to 5
  and its own restricted screen filled all 81 cells. The blind solver said 7 and the
  editor 6. The screen is a construction aid; only the reviewed solve rates a puzzle.
- **It passes the five-move rule with nothing to spare.** A sixth move at step 7 would
  have sent it to refinement.
- **Later stages can improve on earlier ones.** The hint author's direct argument is
  better than the editor's case split. The route on file still records the split.
- **The intended opening was not the one found.** The constructor planned a sum down
  column 5; the solver used the same sum along row 5. Both fix the circle at 5.

The run also turned up eight places where this repository's instructions or tools
were unclear. Those have since been fixed.

## About the builders

The two builders and the refinement script are kept as they were written while making
the puzzles: terse, and specific to one puzzle each. Read them for the method, not as
a library. They use `examples/witness.py` for their Z3 encoding and, with the Z3
version noted above, reproduce the published designs exactly. For a new builder, start from
`lab.construction_z3.build_solver`, which covers every clue type.

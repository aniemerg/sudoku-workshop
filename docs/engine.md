# The design file and the engine

A puzzle is one JSON design file in `designs/`. The engine (`lab/engine.py`, Python
standard library only) validates it, propagates candidates and searches for up to
two distinct complete grids. A `unique` result requires exhausting the remaining
search space. The typed clues are the authority on what the puzzle means; the
written rules and the artwork must agree with them.

```sh
python3 scripts/analyze.py designs/atelier-easy-sundial.json --validate
python3 scripts/analyze.py designs/atelier-easy-sundial.json --seconds 10
python3 scripts/analyze.py designs/atelier-easy-sundial.json --claim r4c6 5
python3 scripts/analyze.py designs/atelier-easy-sundial.json --ablation --seconds 10
python3 scripts/preflight.py designs/atelier-easy-sundial.json
python3 scripts/independent_check.py designs/atelier-easy-sundial.json
```

The command line omits full solution grids unless `--include-solutions` is passed.
A propagation trace still contains deductions and may solve the whole puzzle, so an
analysis report is a spoiler even without a solution grid. Never show one to an
agent that is about to solve blind.

## Design file, schema version 1

```json
{
  "schemaVersion": 1,
  "id": "first-experiment",
  "title": "First experiment",
  "author": "Sudoku Workshop",
  "kind": "draft",
  "rules": ["Normal Sudoku rules apply.", "Digits increase along the thermometer from its bulb."],
  "grid": [".........", ".........", ".........", ".........", ".........", ".........", ".........", ".........", "........."],
  "constraints": [
    {"id": "thermo-a", "type": "thermo", "cells": ["r1c1", "r1c2", "r1c3"]}
  ],
  "appearance": {"byClue": {"thermo-a": {"color": "#4D8B57"}}, "cellColors": {"r1c1": "#E1EFDC"}},
  "provenance": {"origin": "Original experiment"},
  "design": {"motif": "A long thermometer supplies a small-domain foothold."}
}
```

- `grid` always has nine strings of nine characters; `.` or `0` means empty.
- `kind` is `draft`, `exercise` or `reference`.
- `rules` are the plain sentences a solver reads. They add no mathematics.
- `provenance` and `design` are optional descriptive objects. `design` is where the
  motif, the composition contract and the construction policy live (see
  [design.md](design.md) and the example designs).
- Unknown top-level or constraint fields, unknown types, duplicate or reserved house
  IDs (`row-1`, `column-1`, `box-1`, and so on), repeated cells, malformed
  coordinates, impossible cage-sum ranges and answer-bearing fields are rejected.
  This is structural validation; a well-formed set of clues can still be
  inconsistent.

Normal rows, columns and 3×3 boxes always contain 1 to 9 once each. Cells are named
`r1c1` (top-left) to `r9c9`.

## The twenty clue types

Every clue has a unique `id`, a `type` and a nonempty array of distinct `cells`.

| Type | Extra fields | Exact meaning |
| --- | --- | --- |
| `thermo` | | 2 to 9 cells, strictly increasing in listed order; the first is the bulb. |
| `killer` | `sum` | 1 to 9 cells, all different, totalling `sum`. |
| `nonrepeat` | | 1 to 9 cells, all different. No total. A cage without a number. |
| `renban` | | 2 to 9 cells holding a non-repeating consecutive set, in any order. |
| `whisper` | optional `difference` | Each consecutive listed pair differs by at least `difference` (default 5; 1 to 8 allowed). |
| `arrow` | `bulb` | The circle digit equals the sum of the shaft `cells`. The shaft excludes the bulb. Repeats are allowed where Sudoku permits. |
| `kropki-white` | | Two orthogonally adjacent cells whose digits differ by one. |
| `kropki-black` | | Two orthogonally adjacent cells whose digits are in a 1:2 ratio. |
| `xv` | `sum`: 5 or 10 | Two orthogonally adjacent cells totalling 5 (V) or 10 (X). |
| `odd` | | Each listed cell independently holds 1, 3, 5, 7 or 9. Drawn as a circle. |
| `even` | | Each listed cell independently holds 2, 4, 6 or 8. Drawn as a square. |
| `palindrome` | | Equal digits at opposite positions along the ordered path. |
| `quadruple` | `digits`: 1 to 4 digits | The four cells around one grid intersection. Every listed occurrence appears among them; a repeated listed digit needs separate occurrences. |
| `diagonal` | | All nine cells of the main or the anti-diagonal; digits 1 to 9 once. Two marked diagonals need two clues. |
| `between` | | A path of at least three cells. Every interior digit is strictly between the two end digits. Either end may be larger. |
| `entropic` | | A path of at least three cells. Every three consecutive cells hold one digit from 1-3, one from 4-6 and one from 7-9. |
| `region-sum` | | A path crossing at least one box border. Box borders cut it into segments and every segment has the same sum. Re-entering a box starts a new segment. |
| `nabner` | | 2 to 5 cells. Every pair of digits anywhere on the line differs by at least 2. |
| `modular` | | A path of at least three cells. Every three consecutive cells hold one digit from each of {1,4,7}, {2,5,8} and {3,6,9}. |
| `zipper` | | An odd-length path. The middle cell is the centre, and each pair of cells equally far from it sums to the centre's digit. |

Notes that matter when constructing:

- **Missing marks mean nothing.** An edge without a dot, V or X carries no negative
  rule, and an unmarked cell has no parity restriction.
- **Paths.** Every consecutive pair in a line must be horizontally, vertically or
  diagonally adjacent, including an arrow's bulb-to-shaft step. A path cannot skip
  or revisit a cell or close into a loop. Only listed cells take part.
- **Lines do not add distinctness.** Between, entropic, region-sum, modular and
  zipper lines, and quadruples, do not make their cells all different. Sudoku may
  still forbid a particular repeat.
- **A cage without a total** is `nonrepeat`, never a `killer` with its `sum`
  removed. A `nonrepeat` with a `sum` is also invalid.
- **Counting families.** V and X share the `xv` type; odd and even are one parity
  family with two sets; white and black dots are one visual family with two
  relations.
- **Not supported:** anti-knight, negative dot rules, fog, custom regions,
  multi-digit arrows, looping paths, even-length zippers, aggregate-by-box region
  sums. Never encode an unsupported rule as decoration or prose and then treat the
  resulting solve as verification.

Examples, each valid alone (together they are not a puzzle):

```json
[
  {"id":"v-edge","type":"xv","cells":["r1c2","r1c3"],"sum":5},
  {"id":"seeds","type":"quadruple","cells":["r3c3","r3c4","r4c3","r4c4"],"digits":[1,1,3]},
  {"id":"slash","type":"diagonal","cells":["r1c9","r2c8","r3c7","r4c6","r5c5","r6c4","r7c3","r8c2","r9c1"]},
  {"id":"return","type":"region-sum","cells":["r3c2","r3c3","r4c3","r4c2","r3c1"]},
  {"id":"zip","type":"zipper","cells":["r5c1","r5c2","r5c3"]}
]
```

The `return` line has three segments, `[r3c2,r3c3]`, `[r4c3,r4c2]` and `[r3c1]`.
Digits `1,3,1,3,4` satisfy it because each segment totals 4. A three-cell zipper
`a,b,c` means `a+c=b`, not `a+b=c`.

## Appearance

`appearance.byClue` maps a clue id to exactly `{"color":"#RRGGBB"}`.
`appearance.cellColors` maps cells to six-digit hex fills. Unknown ids, arbitrary
CSS and extra fields are rejected. Appearance has no mathematical effect: a
coloured renban is a renban because its type says so, not because the line is
purple. Kropki dots keep their white or black fill; their colour affects the
outline only. Authored fills are separate from a player's own solving highlights.

## Python API

```python
from lab.engine import validate, analyze, check_claim, ablation

review = validate(puzzle)
report = analyze(puzzle, seconds=5, max_nodes=100000)
claim = check_claim(puzzle, "r4c6", 7, assumptions={}, seconds=5)
removed = ablation(puzzle, seconds=10, max_nodes=20000, max_clues=12)
```

`validate` returns `ok`, `errors`, `warnings` and the supported type names. The
other operations raise `InvalidPuzzle` on invalid input.

| `analyze` field | Meaning |
| --- | --- |
| `status` | `unique`, `multiple`, `unsatisfiable` or `budget-exhausted`. |
| `uniquenessProved` | True only for one found solution with exhaustive alternative search. |
| `solutionCountFound` | A lower bound when search stops early; capped at two. |
| `searchExhausted`, `terminatedBy` | Whether the proof is complete, and why the search stopped. |
| `statistics` | Search nodes, branches, depth, propagation passes. Implementation metrics, not difficulty. |
| `solutions`, `solution` | The grids found. Spoilers. |
| `rootDomains`, `steps` | Candidates after plain propagation and the ordered propagation events, without branch guesses. |
| `inputHash`, `engineVersion` | Input identity and version, for reproducible reports. |

Five results are different things and must not be merged: **unique**, **multiple**,
**unsatisfiable**, **unsupported** (validation fails) and **budget-exhausted**. A
timeout proves nothing about uniqueness. The maximum budget is 120 seconds and ten
million search nodes.

If propagation stalls, that says the implemented propagation stalled. The puzzle
may still have a good human deduction the engine lacks, and a puzzle the engine
solves by propagation alone may still be hard for a person. **Machine propagation,
search nodes and run time are diagnostics, never a difficulty rating.**

## What a checked claim shows

`check_claim(puzzle, cell, digit, assumptions)` asks whether every solution
satisfying the assumptions has that digit. Results are `entailed`, `refuted` (with a
counterexample), `unresolved` or `inconsistent-assumptions`. On a unique puzzle
every correct digit is globally entailed, so this check alone does **not** show that
an explanation follows from the premises a person was shown. That is what the
editor review is for.

`ablation` removes each clue in turn. From a proved-unique baseline, a `multiple`
result means the clue is necessary for uniqueness; a `unique` result means it is
redundant for uniqueness. Neither says whether the clue improves the opening,
carries the motif or makes the puzzle more enjoyable. A redundant clue can be a
useful signpost.

## Preflight

`scripts/preflight.py` answers, in one call and with no model, the questions that
otherwise cost a build and several debugging turns: is the typed model valid, is the
picture inside its declared composition budget, can the clue geometry ever be
satisfied (a palindrome whose mirrored cells share a house cannot), does the design
keep the zero-givens policy it declares, and does the exact search find zero, one or
many completions. It is a construction tool, not a visual or editorial judgement.

## Independent check

`lab/construction_z3.py` encodes all twenty types a second time for the Z3 solver.
It shares schema validation with the engine and nothing else. `verify(puzzle)` finds
a grid, blocks all 81 of its digits and solves again, returning `unique`,
`multiple`, `unsatisfiable` or `budget-exhausted`. `build_solver(puzzle, seed=...)`
returns a solver and its 81 digit variables for construction work: add your own
hypotheses, ask for a witness, then re-verify the finished answer-free puzzle. It
needs `pip install z3-solver`; nothing else in the project does.

```sh
python3 scripts/independent_check.py designs/atelier-easy-sundial.json --seconds 20
```

## Tests

```sh
python3 -m unittest discover -s tests
```

`tests/test_engine.py`, `tests/test_extended_rules.py` and
`tests/test_newer_rules.py` cover all twenty types: exact local supports compared
against exhaustive small-domain enumeration, real unique, multiple and impossible
cases, repeats and quadruple multiplicities, region re-entry, strict schema and
appearance validation, zero-budget behaviour and exact trace replay. The Z3 tests
are skipped when `z3-solver` is not installed. Run the suite before and after any
change to rule semantics or the schema. Add a new rule type only together with
validation, independent tests, rendering and documentation.

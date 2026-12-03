---
name: construct
description: Design a new variant sudoku with no given digits, from a visual idea to a design file that passes preflight. Use when asked to make, build or construct a puzzle.
---

# 1. Construct

Outcome: a new file `designs/<id>.json` with no given digits, one solution, a motif a
person can see and an opening a person can find.

Read first: `docs/design.md` (what makes a design good), `docs/engine.md` (file format
and the twenty clue types). Look at one example design and its builder:
`designs/atelier-easy-sundial.json`, `examples/build_sundial.py`.

## Steps

1. **See what exists.** `python3 scripts/play_ready.py --next` and a glance at
   `designs/`. Your puzzle needs a one-sentence reason to exist beside them: a
   different subject, shape, featured relation or opening.
2. **Choose a featured rule and a visual idea together.** Name the interaction, not
   the decoration: "the nine-cell coil fixes box 5, and each short ray subtracts from
   it" is a design; "a sun with some cages" is not. Two or three clue families.
3. **Write the composition contract** (`identity`, `clueRoles`, `emptySpace`,
   `admissibleRepairs`) before placing numbers. Sketch two or three cell-level
   layouts and pick one.
4. **Prove the opening by hand** from the rules and houses alone, with no digits on
   the grid. If you cannot write it in two or three sentences, it is not an opening.
5. **Build a skeleton design file.** All lines, cage shapes and colours, with the
   numbers you have not decided left open: write an undecided summed cage as
   `nonrepeat` for now. Use an id like `<collection>-<name>`, lowercase with hyphens.
6. **Find a witness and read the open numbers off it.** Write a small builder in
   `work/` (or copy the pattern in `examples/build_sundial.py`):

   ```python
   from lab.construction_z3 import build_solver, model_digits
   solver, cells = build_solver(skeleton, seed=seed, seconds=5)
   # add any totals you have fixed, then:
   if solver.check() == z3.sat:
       grid = model_digits(solver, cells)   # private witness, row-major
   ```

   Turn each open `nonrepeat` cage into a `killer` with the witness's sum. Try several
   seeds; different witnesses give different totals and very different solves.

   **A seed is not a recipe.** The grid Z3 returns for a seed changes with the Z3
   version, and changes from run to run when a timeout is involved. Save every
   candidate worth a second look to a file under `work/` the moment you have it, and
   build the design file from that saved candidate. Do not expect to regenerate it.
7. **Screen for the route you intended.** For an easy target (2 to 4), run a
   restricted-repertoire screen like `elementary()` in the example builders: only
   Sudoku singles, simple line bounds, cages with at most two unknowns and extreme
   sums. Keep the seed whose route stays inside that repertoire, and note where the
   others stop. The screen is a construction aid, not a difficulty rating.
8. **If the draft has several solutions,** compare the alternatives privately, name
   the unresolved relationship and make one thematic change from your admissible
   repairs. Do not add a given digit. Do not sprinkle true relations from the witness.
9. **Write the rules** as plain sentences, one per clue family, starting with
   "Normal Sudoku rules apply: place 1-9 once in every row, column and 3x3 box." If
   colour is decoration, say so ("Color follows whole cages and adds no rule.").
10. **Preflight and look.**

    ```sh
    python3 scripts/preflight.py designs/<id>.json --seconds 10
    node scripts/render_svg.mjs designs/<id>.json      # or: python3 serve.py
    ```

    Preflight must end `OK · unique`. Fix every ERROR. Read every warning: answer a
    composition flag by changing the drawing or by declaring an entry in
    `design.compositionContract.budgetExceptions` whose reason describes the
    composition (`docs/design.md` lists the keys). Then look at the rendering. Can you
    name the subject at thumbnail size? Are any two marks on top of each other? Is
    there room for pencil marks?

    The tracker's Renders tick only says each rule *type* has been looked at once. An
    arrangement nobody has drawn before (several arrows sharing one circle, two lines
    along the same cells, a mark inside a bulb) still needs eyes. If you cannot view
    the picture yourself, say so in your report and name the arrangement, so the user
    knows what to look at.

## The design file's `design` block

```json
"design": {
  "collection": "atelier-easy",
  "motif": "One sentence a person would use to describe the picture.",
  "featuredRules": ["thermo", "killer"],
  "constructionPolicy": {"id": "zero-givens-v1", "maximumGivens": 0},
  "difficultyTarget": {"range": [2, 3], "status": "unassessed-target"},
  "compositionContract": {"identity": "...", "clueRoles": "...", "emptySpace": "...",
                          "admissibleRepairs": "...", "cages": {"requireSums": true}}
}
```

`provenance.origin` says in a sentence where the design came from and how its numbers
were chosen. `work/` is not committed, so a builder left there cannot be cited. If the
builder is worth keeping, save it as `examples/build_<name>.py` and record that path in
`provenance.generator` with `provenance.constructionSeed`. Otherwise leave `generator`
out and let `origin` carry the method.

## Do not

- Add given digits, or a numbered one-cell cage, to make a construction work.
- Claim a difficulty. `difficultyTarget` is an aim; only the editor's review rates it.
- Keep the witness, the builder's trace or any solution in the design file. Scratch
  goes in `work/`, with `SPOILERS` in the file name.
- Solve it yourself afterwards and call that a test. You know the answer.

Next: `skills/2-verify`.

# Sudoku Workshop

You make original variant sudoku here and take each one to **play ready**: a puzzle
with one proved solution, a recorded blind solve, an independent editorial review, a
difficulty estimate and five reviewed opening hints. Everything runs from this
folder with Python 3.10 or newer. There is no model harness and there are no API
keys: you do the constructing, and you hand the blind work to fresh subagents.

If the user says only "make a puzzle" or "make some puzzles", start at
`skills/1-construct/SKILL.md` and carry each puzzle through the stages below without
asking for permission at each one. Report what the tracker says at the end.

## Before you construct anything

Stages 3, 4 and 7 each need a fresh, isolated agent context. Check now that you can
start one (a subagent, or a separate session you can launch and read back from). If
you cannot, say so before you begin: you can still construct and verify a puzzle,
but it will stop at "record-solve" until someone with that ability carries it on.
Tell the user that is what they will get, and let them decide.

## Where to look first

```sh
python3 scripts/play_ready.py --next    # every puzzle's status and next action
```

| Read | For |
| --- | --- |
| `docs/process.md` | The pipeline: stages, outcomes, policies. |
| `docs/play-ready.md` | The eight requirements. |
| `docs/design.md` | What makes a design good; what the owner's eye rewards. |
| `docs/engine.md` | The design file format and the twenty clue types. |
| `docs/contradiction-length.md` | The five-move rule for trial and error. |
| `examples/README.md` | Four finished puzzles traced through every stage. |

## The stages

Each stage has a skill. Read the skill before doing the stage.

| # | Stage | Who does it | Skill |
| --- | --- | --- | --- |
| 1 | Construct a design with no given digits | You | `skills/1-construct` |
| 2 | Verify: valid, one solution, independent check | You | `skills/2-verify` |
| 3 | Blind solve, step by step | A **fresh subagent** | `skills/3-blind-solve` |
| 4 | Edit: check every step, count suppositions, rate difficulty | A **second fresh subagent** | `skills/4-edit` |
| 5 | Refine, only after a failure | You | `skills/5-refine` |
| 6 | Write five opening hints | A subagent (or you) | `skills/6-hints` |
| 7 | Review the hints | A **fresh subagent** | `skills/7-hint-review` |
| 8 | Confirm play ready | You | `skills/8-play-ready` |

## Rules that do not bend

- **Blind means blind.** A blind solve or a hint review must run in a fresh, isolated
  context that has seen nothing about the puzzle: a subagent in Claude Code, a
  separate session or `codex exec` in Codex. Never solve a puzzle you constructed,
  and never reuse a subagent across puzzles or stages. If you cannot start an
  isolated context, stop and say so. A contaminated run is kept and labelled, not
  counted.
- **Zero given digits in new constructions.** A given is a later, justified rescue
  for a specific recorded failure (`docs/process.md`), saved as a new edition.
- **The typed clues are the puzzle.** Written rules and artwork must agree with them.
  Never infer a rule from colour. Never describe a rule the engine does not support.
- **Five results are five things.** Unique, multiple, unsatisfiable, unsupported and
  budget-exhausted are different. A timeout proves nothing.
- **Machine effort is not human difficulty.** Propagation, search nodes and run time
  are diagnostics. Only a reviewed solve supports a difficulty estimate.
- **Five-move rule.** A step that supposes a digit may carry at most five supposed
  digits before the clash, with no second guess inside it. Longer is long trial and
  error and fails the puzzle until it is repaired.
- **Evidence matches its edition.** Never edit a design file that already has a
  solve or hints in order to change its clues; save a new edition under a new id. An
  edit to a design file makes its proof and hints stale, and the tracker will say so.
- **Keep the record honest.** Do not rewrite a recorded attempt, delete a failed run
  or tidy away a reveal. Do not mark a requirement met by hand: the tracker reads
  evidence.
- **Keep answers out of sight.** Design files carry no solution. Do not print a
  solution, an analysis trace or a run's `state.json` in a context that will go on to
  solve or review blind.

## Layout

| Path | Holds |
| --- | --- |
| `designs/` | One JSON file per puzzle edition. Answer-free. |
| `lab/` | The engine, the independent Z3 check, composition and policy checks. |
| `scripts/` | Command-line tools: `preflight`, `analyze`, `verify`, `independent_check`, `repair_clue`, `chain_count`, `hints`, `play_ready`. |
| `playtest/` | The step-by-step solve tool, its solver and editor guides, and `runs/`. |
| `hints/` | Five opening hints per puzzle, with their review. |
| `tracker/` | Generated status (`play-ready.md`, `play-ready.json`), proofs, render checks, set-aside records. |
| `examples/` | Two builders, one refinement script and a walkthrough of the example puzzles. |
| `web/`, `serve.py` | Gallery, review page and player: `python3 serve.py`. |
| `player/` | Source of the player. Only needed to change it. |
| `work/` | Scratch for builders and repairs. Not committed. May hold spoilers. |
| `tests/` | `python3 -m unittest discover -s tests` |

## Working habits

- Run one command per call when working a solve run; the run log is not safe for
  parallel writes.
- A cheaper, faster model is fine for the blind solve, the edit, the hints and the
  hint review. Say which model did each job when the tool asks for your name.
- After changing rule semantics or the schema, read `docs/engine.md` and run the
  whole test suite. After changing the player source, rebuild it (`player/build.mjs`)
  and look at it in a browser.
- When something fails in a way you cannot fix, stop and report it. Do not work
  around a tool that refuses an action.
- Report what you actually checked. Do not claim a visual check you did not make.

# Sudoku Workshop

A pipeline for making original variant sudoku with coding agents, and for checking
that each one is worth a person's time before calling it finished.

Open this folder in Claude Code or Codex and ask for a puzzle:

> Make a new puzzle and take it to play ready.

The agent reads [AGENTS.md](AGENTS.md), designs a puzzle with no given digits, proves
it has one solution, hands it to a fresh subagent to solve blind, has a second
subagent check that solve step by step, writes five opening hints, has those reviewed
and reports what the evidence says. There is no harness to install and there are no
API keys: the tools are plain Python scripts, and the agent you already have does the
thinking.

## The idea

A constraint solver can tell you a puzzle has exactly one solution. It cannot tell
you whether a person can find it, or whether they would want to. So every puzzle here
is solved by an agent that has seen nothing but the printed puzzle, one small step at
a time with a stated reason for each, and that record is then read by a second agent
whose only job is to doubt it.

A puzzle is **play ready** when it has all eight of these, with evidence on disk:

1. a finished design: title, rules in plain sentences, artwork
2. exactly one solution, proved by exhaustive search
3. the solution grid, kept apart from the puzzle
4. artwork the renderer draws correctly
5. a complete blind solve with every digit checked
6. no long trial and error: no step makes a solver carry more than five supposed
   digits ([the five-move rule](docs/contradiction-length.md))
7. a difficulty estimate from the reviewed solve
8. five opening hints, independently reviewed

`python3 scripts/play_ready.py` reads the evidence and says where every puzzle
stands. Nothing is marked done by hand.

## The stages

| # | Stage | What happens | Skill |
| --- | --- | --- | --- |
| 1 | Construct | A picture and a featured rule become a design file with no given digits. | [skills/1-construct](skills/1-construct/SKILL.md) |
| 2 | Verify | The engine proves there is exactly one solution; an independent Z3 encoding confirms it. | [skills/2-verify](skills/2-verify/SKILL.md) |
| 3 | Blind solve | A fresh subagent solves it step by step, with a human player's pencil marks and nothing else. | [skills/3-blind-solve](skills/3-blind-solve/SKILL.md) |
| 4 | Edit | A second subagent checks every step, counts every supposition and rates the difficulty. | [skills/4-edit](skills/4-edit/SKILL.md) |
| 5 | Refine | Only after a failure: one targeted change, saved as a new edition. | [skills/5-refine](skills/5-refine/SKILL.md) |
| 6 | Hints | Five sequential opening hints; every stated digit is checked. | [skills/6-hints](skills/6-hints/SKILL.md) |
| 7 | Hint review | A fresh subagent that sees only the puzzle and the hints checks the reasoning. | [skills/7-hint-review](skills/7-hint-review/SKILL.md) |
| 8 | Play ready | The tracker confirms all eight requirements. | [skills/8-play-ready](skills/8-play-ready/SKILL.md) |

[docs/process.md](docs/process.md) explains the policies behind them, and
[docs/design.md](docs/design.md) what makes a design good.

## Five finished puzzles

| Puzzle | Rules | Difficulty | What it shows |
| --- | --- | --- | --- |
| **Sundial** | thermometers, cages | 2/10 | An easy puzzle built on purpose: [the builder](examples/build_sundial.py) keeps only a seed whose whole route stays inside simple deductions. |
| **Copper Vine · Upper Bud** | thermometers, cages, black dots, an even square | 3/10 | A repair. The original Copper Vine solved cleanly at 4/10 but one step was awkward; [one small clue](examples/refine_copper_vine_upper_bud.py) aimed at that step made a new edition. Both are here. |
| **Amber Snail** | thermometer, cages, black dots, V and X | 4/10 | One 44-cage wrapped around a thermometer opens the puzzle. |
| **Pebble Brook** | region-sum line, thermometer, cages | 6/10 | Twelve clues. A harder puzzle that still passes the five-move rule. |
| **Compass Rose** | arrows, whispers, cages | 6/10 | Made from a cold start: an agent given only this repository and the request above. It aimed for 3 to 5 and the blind solve said otherwise. |

None has a given digit. [examples/README.md](examples/README.md) follows each one
through every stage, file by file. The first four come from a private collection of
150 made this way.

## Look at them and play

```sh
python3 serve.py
```

Then open http://127.0.0.1:4186. The gallery shows every design with its status.
Open one to read its rules and checklist, reveal its hints one at a time and step
through its recorded solve. **Play** opens the player, with digits, centre and corner
marks, colours, undo and a check button.

## Requirements

- Python 3.10 or newer. The engine, the solve tool, the tracker and the server use
  only the standard library.
- Optional: `pip install z3-solver` for the independent uniqueness check and for the
  example builders.
- Optional: Node 20 or newer for `scripts/render_svg.mjs`, and to rebuild the player
  after changing its source (`cd player && npm install && npm run build`).

```sh
python3 -m unittest discover -s tests
```

## What this does and does not establish

- The difficulty numbers are one model's estimate from one reviewed solve. They are
  not calibrated against people.
- No human solve is required, and "play ready" does not mean a person has played it.
- Nothing here measures whether a puzzle is fun. The design notes record one person's
  taste, which is a brief and not a metric.
- The blind solver is told not to read files or run code, and the tools check every
  digit it enters. Isolation still depends on the agent following its brief in a
  fresh context; nothing sandboxes it.

## Credits

This project began as an attempt to make puzzles in the manner of James Sinclair's
[Artisanal Sudoku](https://artisanalsudoku.substack.com/). His puzzles set the
standard this project aims at: few given digits, familiar rules, symmetry and a page
you can read at a glance. Go and solve them.

[SudokuPad](https://sudokupad.app/) is an excellent tool for solving variant sudoku,
and the standard the player here was measured against.

## License

[MIT](LICENSE). Code, documentation and the example puzzles.

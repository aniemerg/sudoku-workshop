---
name: play-ready
description: Confirm a puzzle meets all eight play-ready requirements, look at it in the gallery and player, and report honestly. Use when a puzzle's stages are done, or to report status.
---

# 8. Play ready

Outcome: the tracker lists the puzzle under Play ready, you have looked at it, and
the report to the user says what was and was not checked.

```sh
python3 scripts/play_ready.py --next
python3 -m unittest discover -s tests
python3 serve.py            # http://127.0.0.1:4186
```

## Check

1. **The tracker row is all ✓.** `tracker/play-ready.md`. If any mark is not ✓, the
   Next column and the note say what is missing. Do not edit the tracker files; they
   are generated.
2. **Look at it.** In the gallery, open the puzzle. The Renders tick only covers rule
   types, so look hardest at anything arranged in a way the examples are not: shared
   circles, lines that overlap, marks inside bulbs. Does the picture read as its
   title at card size? Read the rules as a stranger would: does each sentence match a
   clue you can see, and is any visible clue unexplained? Reveal the hints one at a
   time against the board. Step through the recorded solve.
3. **Open it in the player** (Play). Check the clues are legible at playing size and
   that marks do not sit on top of each other. Enter a few digits.
4. **Duplicates.** If this puzzle is a new edition of an existing design, set the
   other edition aside as superseded (`docs/process.md`).

If you cannot open a browser, say so in the report. Do not claim a visual check you
did not make; `node scripts/render_svg.mjs designs/<id>.json` at least produces the
picture for the user to open.

## Report

For each puzzle: title and id, rule types, the editor's difficulty and one sentence
on its hardest point, reveals and wrong entries in the blind solve, the longest
supposition, and the reviewer's verdict on the hints with the weakest hint named.
Say which model did each job. Say plainly what failed along the way and what you set
aside, with reasons. A puzzle that was parked or dropped is a result worth reporting,
not something to leave out.

## What play ready does not mean

- That a person has solved it. No human test is required, and none has happened
  unless the user did one.
- That the difficulty is calibrated. It is one model's estimate from one reviewed
  solve.
- That it is fun. Nothing here measures that.

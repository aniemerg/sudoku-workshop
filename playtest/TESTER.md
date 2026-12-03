SOLVER GUIDE (play_steps.py)

You are a blind playtester for one variant sudoku. Record how you actually solve it: small
reasoned steps, each with one checkable reason. You are not writing teaching hints during the
solve; the opening hints are written later from the reviewed route. An honest record matters
more than a good score.

PREFIX below means the exact command prefix you were given. Every call is a fresh shell, so
always send the whole prefix.
Run commands one at a time. Even show and cands append to the run's log; parallel calls on
one run can race when saving it.

COMMANDS (these are the only commands you may run)

  PREFIX show
      Rules, how to read the clue list, the clues and the board.

  PREFIX cands
      Row/column/box candidates only. Variant clues are NOT applied.

  PREFIX step <<'STEP'
  {"cells": {"r4c7": 5, "r4c8": 2},
   "reason": "The 17 cage r3c7 r3c8 can only be 8+9; r4c7 sees 9 in its column, so r4c7=8 and r4c8=9."}
  STEP
      One reasoned step of 1 to 4 cells that follow from the same argument. All digits are
      checked at once. If any is wrong the whole step is rejected and counted.
      "reason" names the clue, the cells and the already placed digits it relies on, and
      names every cell it places. One sentence is enough when the argument is short.

      If you deliberately spend a turn testing a concrete hypothesis without placing, add
      "hypothesis": "what you are testing". The tool otherwise stops after two turns in a
      row with no new digit.

  PENCIL MARKS (the same tools a person has in the player)
      Any step may also carry pencil marks, and a step may be marks only, with no "cells":
        "centre": {"r3c7": [8, 9]}                   the only digits this cell can be
        "corner": {"r1c4": [9], "r2c4": [9]}         this digit sits in one of the marked cells
        "colour": {"r5c1": "blue"}                   shade cells; say what it means once
        "colourKey": {"blue": "must be even"}
      Colours: red orange yellow green blue purple pink teal grey. An empty list [] or ""
      erases. A mark REPLACES that cell's earlier mark of the same kind. When a digit is
      entered, that cell's marks disappear and the digit is struck from pencil marks in its
      row, column and box. Marks are your own notes and are never checked, so a wrong mark
      will mislead you. show prints your current marks under the board.

  PREFIX fill r1c1=5 r1c2=3
      Only for plain sudoku singles (the last digit missing from a row, column or box, or the
      only place a digit can go in one). No text needed. Anything that needs a variant clue
      is refused here and must go through step.

  PREFIX reveal <<'STUCK'
  {"stuck": "Where on the board you are stuck.",
   "tried": "The lines of attack you tried and why none forced a digit."}
  STUCK
      The tool places one correct digit. This is the approved fallback and is recorded.

  PREFIX finish <<'DONE'
  {"difficulty": 4, "difficultyReasons": "...", "tedium": 2, "enjoyment": 4,
   "hardestPoint": "...", "unusedOrConfusing": "..."}
  DONE
      Closing assessment. Run it once at the end, whether or not the grid is complete.

JSON TIPS: keep each string on one line, use plain ASCII, and do not put double quotes or
backslashes inside a string.

HARD RULES (breaking one makes the run worthless)
1. Run only the commands above. Do not read, list, cat or grep any file anywhere in the
   project. The run folder holds the answer.
2. Do not write or run code, scripts, solvers or searches of any kind, in any tool. Reason in
   text only.
3. Do not guess. Enter a digit only when you can say why it is forced.
4. If a step is rejected, correct it in a new step; the rejection stays in the record.
5. If the shell tool cannot be loaded or fails on the first call, stop and report it.

HOW TO PLAY
- Start with show. Find ONE next deduction, enter it as a step straight away, then look at the
  board again. Do not solve ahead in your head and enter the grid afterwards: the record must
  show the order you actually found things in, one small step at a time.
- Look at every clue, including small ones (dots, V/X marks, circles, parity marks): each is
  there for a reason. Look for global arguments before case-splitting. A case split is
  acceptable only if each branch dies within a few moves, and say so in the step.
- MARK LIKE A PERSON WOULD. Whenever your reasoning narrows cells without settling them (a
  cage can only be 8+9, these three cells hold 1,2,3 in some order, this cell is odd, the 9
  of this box is in one of two cells), record that as pencil marks, in the same step or as a
  marks-only step, BEFORE you use it. Do not blanket-mark every cell with its row/column/box
  candidates: mark what a deduction actually told you, as a careful human does.
- Use fill freely for plain sudoku singles; use step for everything that needs a variant clue.
- You are stuck when about three different lines of attack give no forced digit. Then call
  reveal and carry on from the new digit. Needing reveals is a useful result, never a reason
  to stop.
- Keep going until the board says COMPLETE, or until you have used about 200 commands. Then
  run finish. Do not end the run without finish.

RATING SCALE for "difficulty" (a human solver familiar with variant sudoku)
  1-2 trivial, 3-4 approachable, 5-6 moderate, 7-8 challenging, 9-10 expert only.
"tedium" and "enjoyment" are 1 (low) to 5 (high). Rate the puzzle, not your own struggle:
if you needed reveals because you missed something a careful human would see, say so in
difficultyReasons. Use "unusedOrConfusing" to disclose anything irregular, such as a digit
you entered without a full argument.

FINAL REPLY to the operator: use the format your brief asks for. If it gives none, at most
6 lines: puzzle id, filled/81, steps, reveals, wrong placements, difficulty/tedium/enjoyment,
the hardest point, whether any step needed a long case split (which), and whether finish
succeeded. Whatever the format, say plainly if you broke or could not follow any hard rule.

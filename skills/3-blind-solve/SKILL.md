---
name: blind-solve
description: Have a fresh, isolated subagent solve a verified design step by step with the solve tool, recording one checkable reason per step. Use when the tracker's next action is record-solve.
---

# 3. Blind solve

Outcome: `playtest/runs/<run>/state.json` holds a complete, digit-checked solve with a
reason for every step, made by an agent that knew nothing about the puzzle.

You are the operator. You do not solve.

## Steps

1. **Start the run** (this stores the answer in the run folder, so only you run it):

   ```sh
   python3 playtest/play_steps.py init playtest/runs/<id>-solve designs/<id>.json "<solver model name>"
   ```

   Use `<id>-solve-2` and so on for a later attempt. Never reuse or overwrite a run.

2. **Start a fresh subagent** with the brief below and nothing else. No design notes,
   no intended route, no hints, no other puzzle. A cheaper, faster model is fine. One
   subagent per puzzle; never the agent that built, edited or solved anything else in
   this session.

3. **When it returns,** check the record, not just its reply:

   ```sh
   python3 playtest/play_steps.py summary playtest/runs/<id>-solve
   python3 scripts/play_ready.py --next
   ```

   The tracker needs 81/81 with `finish` recorded. Reveals and wrong entries are
   allowed and useful; they tell the editor where the puzzle is hard.

## Brief for the solver

Replace RUN with the run folder name.

> ROLE: blind playtester for one variant sudoku. The goal is to find out whether it
> can be solved by short hand deductions with no reveals.
>
> Use only commands that begin with this exact PREFIX, run from the project root
> (every call is a fresh shell):
>
>     PREFIX = python3 playtest/play_steps.py playtest/runs/RUN
>
> First run `PREFIX guide` and read it fully, then `PREFIX show`. Follow the guide
> exactly. One bare command per tool call, with no pipes. Do not read any other file,
> do not run any other program, do not write scripts or scratch files, and do not try
> to find the solution anywhere; reason by hand. Use pencil marks as a person would,
> and only record a mark you have proved. Look at every clue, including small ones
> (dots, V/X marks, circles, parity marks): each is there for a reason. Look for
> global arguments before case-splitting. A case split is acceptable only if each
> branch dies within a few moves, and say so in the step. Never enter a digit you have
> not proved at that moment. Use `reveal` only as a true last resort after sustained
> effort. Continue until the grid is complete, then run `finish` with an honest
> assessment. If a command is denied or errors in a way you cannot fix, stop and
> report that; do not work around it.
>
> FINAL REPLY, four lines only: solved yes/no; number of reveals; your difficulty
> rating with one sentence on the hardest point; whether any step needed a long case
> split (which).

## When it goes wrong

- **The solver read a file, ran code or admits a guess.** The run is contaminated.
  Move the whole folder to `playtest/contaminated/<run>/`, add a one-line `NOTE.txt`
  saying why, and start a new run with a new subagent. Do not delete it.
- **It stopped early** (context, refusal, tool error) without `finish`. An unfinished
  run is not evidence that the puzzle is hard. Start a new run; keep the old one.
- **It finished with many reveals.** That is a result. Go on to the edit: the editor
  must find a proof for each revealed digit or the puzzle fails requirement 6.
- **No isolated context is available.** Stop and tell the user. Do not solve it
  yourself.

Next: `skills/4-edit`.

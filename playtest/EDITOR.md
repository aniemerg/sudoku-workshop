EDITOR GUIDE (play_steps.py)

You are a separate, answer-aware editor. You did not solve the puzzle blindly. Check the
recorded route and decide whether a person could find each needed deduction. Do not rewrite
the solver's history.

PREFIX below means the exact command prefix you were given. Every call is a fresh shell, so
always send the whole prefix. One command per call.

COMMANDS (these are the only commands you may run)

  PREFIX route [FROM TO]            the rules, clues and the whole route with boards and reasons
  PREFIX route [FROM TO] --compact  the same without per-step board drawings
  PREFIX review-step <<'JSON'       one verdict for a step you checked
  PREFIX review-reveal <<'JSON'     proof for a digit the solver had revealed
  PREFIX review-finish <<'JSON'     closing assessment; writes final-route.md

review-step JSON:
  {"n": 4, "verdict": "sound|gap|wrong",
   "issue": "required for gap or wrong: what is missing or mistaken",
   "reason": "corrected argument, when needed, naming every placed cell"}
  Omit "reason" when the recorded reason is already sound. Do not write presentation hints;
  opening hints are produced separately from the accepted route.
  A gap or wrong verdict may remain unresolved while recording a needs-work review, but
  readiness cannot be ready until that step has a corrected argument. Corrections must
  contain at least 40 characters and name every placed cell. The original stays in history.

review-reveal JSON:
  {"cell": "r4c6", "verdict": "proved|unproved",
   "reason": "the proof, or explanation of the unresolved gap, naming r4c6"}
  A revealed digit still needs a proof before the puzzle can be play ready.
  The reason must contain at least 40 characters.

review-finish JSON:
  {"difficulty": 1-10, "difficultyReasons": "...", "techniques": "...",
   "readiness": "ready|needs-work|not-suitable", "readinessReasons": "...",
   "reviewer": "your model name"}
  Review every step that carries necessary reasoning, including pencil-mark deductions.
  A sound step needs only its n and verdict. The tool can exempt a placement-only
  cleanup step when replay independently proves all its placements are ordinary row,
  column or box singles; variant-clue propagation is never such an exemption. The
  route listing marks those steps PLAIN SINGLES ONLY, and review-finish lists the ones
  it accepted without a verdict. No per-step rewrite is expected.

HOW TO REVIEW
- Check EVERY recorded step and revealed digit against the board BEFORE it, by hand. Check
  that every stated clash really involves cells that share a row, column, box or clue, and
  that each step's digits are provable at the moment they are placed. Do not treat engine
  propagation as human reasoning.
- Be sceptical: mark steps that assert a digit without a reason. Correct digits alone do not
  show that the written reasoning is sound or findable.
- A rejected submission told the solver something. Do not use that correctness feedback as a
  deduction; prove every later placement independently from its actual preceding board, and
  weigh the failed attempts when you judge how findable the route is.
- The solver's closing notes are a self-report, not proof. If they disclose a digit entered
  without a full argument, prove that step yourself or mark it as a gap.
- Where the solver used a proof by contradiction, look for a shorter direct argument. If
  there is none, COUNT it by the five-move rule (docs/contradiction-length.md): after
  "suppose", each digit that is only true inside the supposition is one move. The supposed
  digit itself is not counted; the last, clashing digit is. A pair narrowed but not placed
  counts as one. A stepping-stone note immediately turned into placements is not counted
  separately. A final empty cell is not a move. Facts true on the real board do not count,
  so state them before "suppose". At most 5 moves is acceptable. 6 or more, a second guess
  followed for two or more moves inside the supposition, or more than 3 options that each
  need two or more moves, is long trial and error and the readiness must be needs-work.
  A supposition whose written argument is sound and already as short as you can make it
  keeps the verdict "sound": its count goes in the chain_count command below, not in a
  correction. Mark it "gap" only when you replace the argument, for example to remove an
  unneeded move, and then write the count in the correction ("Case split, N moves").
  When a cage is narrowed to a pair and placing that pair is the clash, that is the
  stepping-stone case above: count the placement, not the note.
- Judge every needed deduction, including spots where the solver stalled. Any unproved
  necessary digit or unresolved gap must receive needs-work, not ready.
- Difficulty is your own 1-10 estimate of discovering the route (1-2 trivial, 3-4
  approachable, 5-6 moderate, 7-8 challenging, 9-10 expert only), not the solver's.

AFTER review-finish, record the supposition counts in one more command, run from the
project root. List every step that supposes anything; use "steps":[] when none does:

  python3 scripts/chain_count.py record RUN '{"by":"your model name","steps":[{"step":7,"moves":3,"nested":false,"options":1}]}'

Do not read other files, do not run other programs or write scripts or scratch files, and do
not look for the solution. If a command is denied or fails in a way you cannot fix, stop and
report; do not work around it.

FINAL REPLY: use the format your brief asks for. If it gives none, four lines: the
readiness you recorded; how many steps you corrected or flagged; whether any step needs
long trial and error (which); your difficulty estimate.

# How long is too long? Counting the moves in a contradiction

Applied in the editor guide, recorded per run by `scripts/chain_count.py` and enforced by `scripts/play_ready.py`.

## The rule

A step may say "suppose this cell is X" and show that it breaks. It is printable when the reader has to
carry **at most five supposed digits** before the clash. Six or more is long trial and error, and the
puzzle needs another clue (or a direct argument) before it is play ready.

## What counts as a move

Start counting after the word "suppose".

- **One move = one digit that is only true inside the supposition.** The supposed digit itself is not
  counted; every digit forced after it is, including the last one that clashes.
- A pair or set that stays unresolved ("these two are 3 and 7") counts as one move. A stepping-stone note
  that is immediately turned into placements ("these three hold 3, 4, 7, so r1c6=3 ...") is not counted
  separately; count the placements.
- When the chain ends on a cell with no digit left, the empty cell is not a move.
- Facts that are true on the real board do not count, however many there are. Good write-ups state them
  before "suppose".
- **A second guess inside the supposition fails the step outright**, whatever the count. A second guess
  means following an inner "if" for two or more moves. Listing a second cell's options where each one
  dies on its first move is allowed, and each such option counts as one move.
- **Listing options is not guessing.** Running through the candidates of one cell or the combinations of
  one cage, where each dies in one move or none, is ordinary enumeration and has no cap. The cap of three
  options applies only when the options need two or more moves each.
- A case split where every branch reaches the same digit is counted like any other: the longest branch
  must be within five.

The last four points were settled after a first audit read them unevenly. Apply them literally.

A quick test: can a solver do it with a finger on the page and no pencil marks they will have to rub
out? Up to five, yes. Past that they are filling in a second grid.

## Three real examples

**Short: 3 moves. Tangram Swan (second repair), step 7.**
Suppose r4c6 is 8. The 29 cage then needs r3c7 = 2 (1) and r2c6 = 9 (2). Box 5 then puts its 9 at
r6c6 (3), a second 9 in column 6. Three digits, one line of thought, one clash.

**Long: 13 moves. Crescent (second repair), step 24.**
Suppose r1c6 is 7. Then r3c5 = 9, r6c6 = 9, r1c2 = 9, r1c1 = 6, r1c8 = 8, r2c8 = 9, r3c8 = 6,
r5c8 = 7, r3c3 = 8, r3c1 = 7, r4c3 = 7, r6c1 = 8, r6c7 = 7, which repeats the 7 in box 6. No
branching, every move forced, and the editor passed it as "about eight forced moves". Under this rule it
fails: it runs through rows 1, 3 and 6, three boxes and a cage before anything goes wrong.

**Long, with an inner check: about 10 moves. Anchor (second repair), step 16.**
Suppose r6c8 is 6. Inside that, "if r7c8 = 5 the cage repeats, so r7c8 = 9" is a one-move inner check
(allowed, and counted as one move). Then r8c8 = 5, r8c6 = 2, r9c6 = 7, r9c4 = 1, r8c4 = 6, r7c4 = 5,
r7c6 = 4, r7c7 = 3, r8c7 = 7, and finally a check of six possible sums for the 26 cage. It fails on
length alone.

For reference, Folded Sash (second repair) step 19 was 14 moves ending in two 7s in row 2. One more clue
(an odd mark on r1c5) removed the step entirely.

## What the signs look like in a write-up

- The word "then" more than five times after "suppose".
- The clash is in a different box, row and column from the supposed cell.
- The chain needs a cage total recomputed part-way.
- The editor writes "no direct argument was found" and "followable".

## What happened when it was applied

The rule replaced a looser "a handful of moves" wording. Of 84 designs that had
passed under the old wording, 50 passed a strict count. The rest were repaired with
one added clue aimed at the offending step, or re-solved with an instruction to
prefer direct arguments. Most repaired routes ended with no supposition at all.

Hint text is counted separately (`scripts/chain_count.py record-hints`). A hint may
not carry a longer chain than the solve route allows, and a supposition split across
two hints counts as one.

# atelier-compass-rose — reviewed walkthrough

Solved blind by claude-sonnet; the route was checked by a separate model editor (unnamed editor) who could see the solver's digits. Opening hints are written later from the accepted route.
A model review, not a human one: difficulty is an estimate, not calibration.

- Solver: 0 revealed digits, 0 wrong placements, 24 reasoned steps
- Editor's verdicts on the solver's original steps: 19 sound, 5 with a gap, 0 wrong; available corrected arguments are shown below
- Difficulty 6/10: The row-5 sum trick that fixes the circle at 5 is a clean entry. The hard part is step 3: it needs low/high parity counting across whispers, column 3, row 6 and box 6, then a short case split (4 moves). Step 7 is a second case split at the five-move limit. The rest is steady cage, whisper and single logic.
- Techniques: row sum (45 rule) on arrows and cages; whisper low/high alternation; low-digit counting in rows, columns and boxes; cage combinations; short case splits (4 and 5 moves); hidden and naked singles
- Readiness: ready. All 24 steps reviewed with no reveals and no wrong entries. Five steps (3, 7, 10, 11, 17) had loose or incomplete written reasons and now carry corrected arguments. The two suppositions (step 3: 4 moves, step 7: 5 moves) are within the five-move rule, and no step needs long trial and error.

## Route

### Step 1: r5c5=5 (board at 0/81)

Reason: Row 5 holds the circle C, the two arrow pairs r5c3+r5c4=C and r5c6+r5c7=C, plus the cages r5c1+r5c2=14 and r5c8+r5c9=16. So row sum 45 = 3C+30 and C=5. 16 can only be 7+9. 14 cannot use 5 (circle in row) so it is 6+8.

### Step 2:  (board at 1/81)

Reason: Arrow pairs sum to 5 so every arrow cell is 1-4 (pairs 1+4 or 2+3). Cage r6c1+r6c2=4 is 1+3. r6c5 sees 1,3 in row 6 so it is 2 or 4 and r7c5 is 3 or 1. r5c3 sees 1,3 in box 4 so it is 2 or 4, and r5c4 is 3 or 1.

### Step 3: r5c3=2 r5c4=3 r5c6=4 r5c7=1 (board at 1/81)

Reason: Facts on the real board: every arrow pair sums to 5, so r4c5,r5c4,r5c6,r6c5 are box 5's four lows and its corners r4c4,r4c6,r6c4,r6c6 are 6-9; whisper digits alternate low (1-4) and high (6-9), so r3c3, r7c3, r3c7, r7c7 are low. Column 3 has lows r3c3, r5c3, r7c3, and cage r1c3+r2c3=9 (1+8, 2+7, 3+6 or 4+5) holds exactly one low, so r6c3 is not low. Row 6 has 1,3 in r6c1/r6c2 and r6c5 in {2,4}; its fourth low (the other of 2/4) must be in r6c7-r6c9. Box 6 lows are then r4c8,r4c9 (cage 5, both low), r5c7 and that row-6 low; since r4c8+r4c9=5, r5c7 plus the row-6 low also sum to 5. Case split, 4 moves: suppose r6c5=4. Then r7c5=1 (1); the row-6 low is 2, so r5c7=3 (2); r5c6=2 (3); column 6 now has 2, so cage r8c6+r9c6=6 is 1+5 (4), putting a 1 in box 8 beside r7c5=1. Contradiction, so r6c5=2, the row-6 low is 4, r5c7=1, r5c6=4, and row 5's pair r5c3+r5c4 is 2+3 with r5c3 in {2,4}: r5c3=2, r5c4=3.

*Editor: step had a gap: The recorded argument is muddled: it says r5c6 is 2 or 4 (unproved; it can be any of 1-4 at this point), claims a 'box-8/box-2 column 4/6 argument' forces both 6-cages to be 2+4 without showing it, and asserts r6c3 is high with no reason. The digits are right but the written reasoning does not prove them.*

### Step 4: r6c5=2 r7c5=3 r4c5=1 r3c5=4 (board at 5/81)

Reason: Box 5 has r5c4=3 and r5c6=4, so r4c5 and r6c5 are 1 and 2 in some order; r6c5 is 2 or 4 so r6c5=2, r4c5=1. Arrows: r7c5=5-2=3, r3c5=5-1=4.

### Step 5:  (board at 9/81)

Reason: Column 6 has r5c6=4 so cage r8c6+r9c6=6 is 1+5. Row 7 already has lows r7c3, r7c5=3, r7c7 (whisper low cells) and its cage r7c1+r7c2=7 must contribute a low, so r7c4 and r7c6 cannot be 1-4; box 8 then has 3,{1,5},{6,7} and the left digits 2,4,8,9 put 8,9 in r7c4,r7c6 and 2,4 in r8c4,r9c4. Column 4 then has 2,4 low, so cage r1c4+r2c4=6 is 1+5. Row 4 has 1, so cage r4c8+r4c9=5 is 2+3.

### Step 6: r3c4=7 r3c6=6 (board at 9/81)

Reason: Box 2 holds 8,9 (r1c5,r2c5), 1,5 (r1c4,r2c4) and r3c5=4, so r3c4,r3c6 are 6 and 7 (the only whisper-free highs left, r3 cells there are not 1-4 because row 3 lows are used). Box 5 corners are 6,7,8,9; a 6 on a whisper needs a neighbour of 1. r4c6's neighbour r3c7 is 2 or 3 (col 7 has 1, row 3 has 4) and r6c6's neighbour r7c7 is 2 or 4 (row 7 has 3, col 7 has 1), so neither corner on column 6 can be 6. So the corner 6 is in column 4 (r4c4 or r6c4), hence r3c4 is not 6, r3c4=7, r3c6=6.

### Step 7: r6c6=7 (board at 11/81)

Reason: Facts on the real board: box 5's 7 is in r4c6 or r6c6 (column 4 has 7 at r3c4); r3c7 is 2 or 3 and r7c7 is 2 or 4; cage r3c8+r3c9=10 is 1+9 or 2+8 (row 3 has 4,6,7); cage r5c8+r5c9 is 7+9. Case split, 5 moves: suppose r4c6=7. Its whisper neighbour r3c7=2 (1); column 7 now has 1,2 so r7c7=4 (2); whisper r7c7=4 to r8c8 gives r8c8=9 (3); column 8 has 9 so r5c9=9 (4); now 9 is in column 8 and column 9, so cage r3c8+r3c9 cannot be 1+9 and must be 2+8 (5), clashing with r3c7=2 in row 3. So r4c6 is not 7 and r6c6=7.

*Editor: step had a gap: Valid proof by contradiction but uncounted and padded: r6c6=9 is not needed and the chain as written runs to 6 moves. A tightened version fits the five-move limit; no direct argument found.*

### Step 8: r7c7=2 r7c3=4 r6c4=9 (board at 12/81)

Reason: Whisper r6c6=7 to r7c7 needs r7c7 <=2, and column 7 has 1 at r5c7, so r7c7=2. Row 7 needs a 1-4 digits 1,2,3,4 once each: r7c5=3, r7c7=2, and r7c3 is a whisper low that cannot be 2 (column 3 has r5c3=2) or 3, so r7c3 is 1 or 4; the cage r7c1+r7c2=7 holds the other low and cannot be 2+5 or 3+4, so it is 1+6 and r7c3=4. Whisper r7c3=4 to r6c4 needs r6c4=9.

### Step 9: r7c4=8 r4c4=6 r7c6=9 r4c6=8 (board at 15/81)

Reason: Column 4: r3c4=7 and r6c4=9, and r4c4,r7c4 must be 6 and 8 (box 5 corner and box 8 cell are the 6-9 digits left); r7c4 is 8 or 9 so r7c4=8, r4c4=6. Then r7c6 is 8 or 9 and row 7 has 8, so r7c6=9, and box 5 corners 6,7,9 used so r4c6=8.

### Step 10: r3c3=1 r6c3=5 r3c7=3 (board at 19/81)

Reason: Whisper r4c4=6 to r3c3 needs r3c3=1. Box 4 is missing 4,5,7,9; r6c3 cannot be 4 (column 3 has r7c3=4) nor 7 or 9 (row 6 has r6c6=7, r6c4=9), so r6c3=5. Cage r3c8+r3c9=10 cannot be 1+9, 3+7 or 4+6 (row 3 has 1,4,6,7), so it is 2+8; whisper low r3c7 then cannot be 1,2 or 4, so r3c7=3.

*Editor: step had a gap: For r6c3 the reason silently drops 4 from box 4's missing digits; the exclusion of 4 (column 3 has r7c3=4) is never stated.*

### Step 11: r4c7=5 (board at 22/81)

Reason: Row 4 has 6,1,8 and cage r4c8+r4c9=2+3, so r4c7 is 4,5,7 or 9; box 6 has 7 and 9 in r5c8/r5c9, so r4c7 is 4 or 5. Row 6 cells r6c1-r6c6 are 1/3,1/3,5,9,2,7, so row 6's 4 lies in r6c7-r6c9, which is box 6; hence r4c7 is not 4 and r4c7=5.

*Editor: step had a gap: The exclusion of 4 from r4c7 is buried in a confused parenthesis (mentions box 4 having 5 at r6c3, which is irrelevant); the actual reason is not stated cleanly.*

### Step 12: r8c2=9 r4c3=9 (board at 23/81)

Reason: Whisper r7c3=4 to r8c2 needs r8c2=9 (only digit 5 or more away from 4). Column 3 then: 1,2,4,5 placed, cage r1c3+r2c3 is 3+6 (the low missing is 3), so r4c3,r8c3,r9c3 are 7,8,9; box 7 already has 9 at r8c2 so r8c3,r9c3 are not 9, hence r4c3=9.

### Step 13: r3c2=5 r3c1=9 r8c1=5 (board at 25/81)

Reason: Row 3 has r3c1,r3c2 = 5,9 (rest of row is 7,4,6,1,3 and cage 2+8). Column 2 has 9 at r8c2, so r3c2=5 and r3c1=9. Box 7: r7c3=4, r7c1/r7c2 = 1,6, r8c2=9, r8c3,r9c3 = 7,8, so 2,3,5 go in r8c1,r9c1,r9c2; r9c1 is a whisper low (2 or 3), and column 2 has 5 at r3c2 so r9c2 is not 5, so r8c1=5.

### Step 14: r1c1=2 r9c1=3 r9c2=2 (board at 28/81)

Reason: Box 1 already has 9,5,1 and cage 3+6 in r1c3/r2c3, so r1c1,r1c2,r2c1,r2c2 are 2,4,7,8. Whisper r1c1 is a low (1-4) so 2 or 4, and r2c2 (whisper next to r3c3=1, so 6+) is 7 or 8; r2c2-r1c1>=5 rules out r1c1=4, so r1c1=2. Box 7 then needs 2,3 in r9c1,r9c2 (r8c1=5, rest known); column 1 has 2 so r9c1=3, r9c2=2.

### Step 15: r6c1=1 r6c2=3 r7c1=6 r7c2=1 (board at 31/81)

Reason: Column 1 has 3 at r9c1, so r6c1=1 and r6c2=3 (cage 4). Then column 1 has 1, so r7c1+r7c2=7 as 6+1 gives r7c1=6, r7c2=1 (r7c2 cannot be 6 because... r7c1 sees 1 in column 1 so it is 6).

- Plain fills: r5c2=6

### Step 16: r5c1=8 r9c4=4 r8c4=2 r8c6=1 (board at 36/81)

Reason: r5c1+r5c2=14 with r5c2=6 gives r5c1=8. Cage r8c4,r9c4 is 2+4 and row 9 has 2 at r9c2, so r9c4=4, r8c4=2. Cage r8c6,r9c6 is 1+5 and row 8 has 5 at r8c1, so r8c6=1 (r9c6=5).

### Step 17: r9c6=5 r9c9=1 r8c7=4 r9c7=9 (board at 40/81)

Reason: Cage r8c6+r9c6 is 1+5 with r8c6=1, so r9c6=5. Row 9 has 3,2,4,5, so whisper low r9c9=1. Row 8 is missing 3,4,6,7,8: r8c3 is 7 or 8 (column 3 has 1,2,4,5,9 and cage 3+6), r8c5 is 6 or 7 (cage 6+7), and r8c8 is a whisper high, so 3 and 4 can only go in r8c7 and r8c9. Cage r8c7+r9c7=13 cannot have r8c7=3 (would need 10), so r8c7=4 and r9c7=9.

*Editor: step had a gap: The argument for r8c7=4 and r9c7=9 is garbled (an unfinished '6+7 would put a 7 or 6...' clause and a circular remark about the cage); r9c6 and r9c9 are fine.*

### Step 18: r8c9=3 r8c8=8 r9c8=6 r9c5=7 (board at 44/81)

Reason: Row 8 needs a 3 and its only home is r8c9. Box 9 then has 4,3,2,1,9 and r7c8,r7c9 = 5,7 (row 7), so r8c8,r9c8 are 6,8; whisper r7c7=2 to r8c8 needs 7+, so r8c8=8, r9c8=6. Row 9 then has 6 so r9c5=7 (cage r8c5+r9c5=6+7).

- Plain fills: r8c5=6 r9c3=8 r8c3=7

### Step 19: r3c8=2 r3c9=8 r2c8=9 r5c8=7 (board at 51/81)

Reason: Cage r3c8+r3c9 is 2+8 and column 8 has 8 at r8c8, so r3c8=2, r3c9=8. Whisper r3c7=3 to r2c8 needs 8 or 9, and 8 is in column 8, so r2c8=9. Then r5c8 cannot be 9, so r5c8=7 (r5c9=9).

- Plain fills: r5c9=9 r4c8=3 r4c9=2 r7c8=5 r7c9=7

### Step 20: r6c8=4 r6c9=6 r6c7=8 (board at 60/81)

Reason: Row 6 needs 4,6,8 in c7-c9. Column 8 already has 6 and 8 so r6c8=4; column 9 has 8 (r3c9) so r6c9=6; then r6c7=8.

### Step 21: r1c8=1 r1c9=4 r2c9=5 r1c4=5 (board at 63/81)

Reason: Column 8 is missing only 1 so r1c8=1. Whisper r2c8=9 to r1c9 needs r1c9<=4; box 3 then needs 4,5,6,7 in r1c9,r2c9,r1c7,r2c7 with column 7 holding 1-5,8,9 so r1c7,r2c7 are 6,7; so r1c9=4, r2c9=5. Row 1 has 1, so cage r1c4+r2c4=6 gives r1c4=5, r2c4=1.

### Step 22: r2c4=1 r2c5=8 r1c5=9 r1c6=3 (board at 67/81)

Reason: r2c4=1 from cage 1+5 with r1c4=5. Cage r1c5+r2c5=17 is 8+9 and row 2 has 9 at r2c8, so r2c5=8, r1c5=9. Box 2 then needs 2,3 in r1c6,r2c6 and row 1 has 2, so r1c6=3.

### Step 23: r2c6=2 r1c3=6 r2c3=3 r1c7=7 (board at 71/81)

Reason: r2c6=2 completes box 2. Cage r1c3+r2c3=9 is 3+6 and row 1 has 3 at r1c6, so r1c3=6, r2c3=3. Row 1 needs 6 or 7 at r1c7 (column 7 has 6? r1c7,r2c7 are 6,7) and row 1 has 6, so r1c7=7.

- Plain fills: r2c7=6 r1c2=8

### Step 24: r2c2=7 r2c1=4 r4c1=7 r4c2=4 (board at 77/81)

Reason: Row 2 is missing 4 and 7 in r2c1,r2c2; r2c2 is a whisper high next to r1c1=2 needing >=7, and r1c2=8 is in column 2 so r2c2=7, r2c1=4. Column 1 then forces r4c1=7 and box 4 gives r4c2=4.


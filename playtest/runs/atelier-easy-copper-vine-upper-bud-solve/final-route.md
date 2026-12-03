# atelier-easy-copper-vine-upper-bud — reviewed walkthrough

Solved blind by gpt-6.2-sol; the route was checked by a separate model editor (gpt-6.2-sol) who could see the solver's digits. Opening hints are written later from the accepted route.
A model review, not a human one: difficulty is an estimate, not calibration.

- Solver: 0 revealed digits, 0 wrong placements, 19 reasoned steps
- Editor's verdicts on the solver's original steps: 18 sound, 0 with a gap, 1 wrong; available corrected arguments are shown below
- Difficulty 3/10: The even tip fixes the entire eight-cell thermometer and gives several immediate black-dot placements. The main discoveries are how the upper-right cage pair restricts the box and how the short thermometer narrows the 19 cage.
- Techniques: Thermometer bounds, black-dot ratios, cage arithmetic and distinctness, pair restrictions, short contradictions, and ordinary Sudoku singles.
- Readiness: ready. The corrected argument proves step 16. All eight plain-fill groups after steps 14, 15, 16, 18 and 19 replay as ordinary row, column or box singles in the listed order. There were no reveals or nested suppositions. Step 14 checks three ordered thermometer pairs, each of which determines the remaining cage digit in one move.

## Route

### Step 1: r9c1=1 r8c2=2 r7c3=3 r6c4=4 (board at 0/81)

Reason: The eight-cell thermometer must end at 8 or 9. Its tip r2c8 is shaded even, so it ends at 8 and uses exactly 1 through 8 in order. Its first four cells are r9c1=1, r8c2=2, r7c3=3 and r6c4=4.

### Step 2: r5c5=5 r4c6=6 r3c7=7 r2c8=8 (board at 4/81)

Reason: The eight-cell thermometer has an even tip r2c8, so it uses 1 through 8 in order. The remaining positions are r5c5=5, r4c6=6, r3c7=7 and r2c8=8.

### Step 3: r2c9=4 r3c9=2 r4c9=1 (board at 8/81)

Reason: The three dots from r2c8=8 force r2c9=4. Its next dot forces r3c9=2 because the alternative 8 repeats r2c8 in the top-right box. The last dot forces r4c9=1 because the alternative 4 repeats r2c9 in column 9.

### Step 4: r6c5=2 r6c6=1 (board at 11/81)

Reason: The row 6 dot chain starts at r6c4=4. If r6c5 were 8, r6c6 would have to repeat the 4 in the same row. Hence r6c5=2 and r6c6=1, since its alternative is again 4.

### Step 5: r7c4=6 r8c4=3 (board at 13/81)

Reason: The dot from r7c3=3 forces r7c4=6, and the dot from that 6 forces r8c4=3 because 12 is unavailable.

### Step 6: r4c7=3 r5c7=6 (board at 15/81)

Reason: The black dot from r4c6=6 must go to r4c7=3, and the black dot from that 3 must go to r5c7=6.

### Step 7: r3c6=4 (board at 17/81)

Reason: The 17 cage has r3c7=7 and r4c6=6, leaving 4 at r3c6.

### Step 8: r5c4=7 (board at 18/81)

Reason: The 18 cage in the center has r5c5=5, r6c4=4 and r6c5=2, so r5c4=18−5−4−2=7.

### Step 9: r8c3=5 (board at 19/81)

Reason: The 14 cage has r7c3=3 and r7c4=6, leaving 5 at r8c3.

### Step 10: r6c7=5 r7c7=2 (board at 20/81)

Reason: In the 8 cage, r6c6=1 leaves 7 for r6c7 and r7c7. Each must be at least 2 by cage distinctness, so each is at most 5. The middle-right box already contains 1, 3 and 6, and row 6 already contains 2 and 4, leaving r6c7=5 and r7c7=2.

### Step 11: r3c8=6 (board at 22/81)

Reason: The 20 cage at the top right has r2c8=8 and r2c9=4, leaving 8 for r1c8 and r1c9. The box's r3c7=7 and r3c9=2 exclude 1+7 and 2+6, so the cage pair is 3 and 5. Column 7 already has 2, 3, 5, 6 and 7, so the remaining top-box pair r1c7 and r2c7 must be 1 and 9. The last box cell r3c8 is 6.

### Step 12: r2c3=2 (board at 23/81)

Reason: The 6 cage r1c2/r2c2/r2c3 must use 1, 2 and 3. Since r8c2=2 rules 2 out of both column 2 cells, r2c3 is 2.

### Step 13: r1c2=1 r2c2=3 r1c7=9 r2c7=1 (board at 24/81)

Reason: The cage pair r1c8/r1c9 contains 3 and 5, so the 1/3 cage pair r1c2/r2c2 has to be r1c2=1 and r2c2=3. The top-right box pair r1c7/r2c7 is 1/9, and r1c2=1 now forces r1c7=9 and r2c7=1.

### Step 14: r2c6=5 r1c6=8 r1c5=6 (board at 28/81)

Reason: In the 19 cage, the short thermometer requires r2c6<r1c6. Row 1 already contains 1, 9 and the 3/5 cage pair, and column 6 has 1, 4 and 6, so r1c6 is in {2,7,8}. Row 2 has 1, 2, 3, 4 and 8, so with the same column restrictions r2c6 is in {5,7,9}. An upper digit of 2 is too small, and 7 below 8 would leave r1c5=4, ruled out by r3c6=4 in the same box. Thus r2c6=5. If r1c6=7, r1c5 would also be 7, which repeats within the cage. Hence r1c6=8 and r1c5=6.

- Plain fills: r1c4=2 r2c4=9 r2c5=7 r2c1=6 r3c4=1 r3c5=3

### Step 15: r4c3=7 r3c1=5 (board at 37/81)

Reason: The 24 cage r3c2/r3c3/r4c3 can only use 7, 8 and 9. The 7 at r3c7 leaves the 8/9 pair in r3c2 and r3c3, so r4c3=7. With that pair and the six placed digits of row 3, r3c1=5.

- Plain fills: r1c3=4 r1c1=7

### Step 16: r4c2=5 (board at 41/81)

Reason: The 15 cage leaves 6 for r4c8 and r5c8. Both cells see r4c9=1, and cage distinctness excludes 3+3, so they hold 2 and 4. In row 4, r4c4 and r4c5 see r5c5=5 in the center box, and r4c1 sees r3c1=5 in column 1. Every other cell in row 4 is filled with a different digit or belongs to the 2/4 pair, so r4c2=5.

*Editor: step had a wrong argument: The center box contains 1, 2, 4, 5, 6 and 7 at this point. The recorded argument incorrectly includes 3 in that box.*

- Plain fills: r4c4=8 r4c5=9 r5c6=3 r5c3=1 r6c1=3 r9c6=2

- Plain fills: r9c4=5

### Step 17: r9c5=4 (board at 49/81)

Reason: The 12 cage has r8c4=3 and r9c4=5, leaving 4 for r9c5.

### Step 18: r5c1=9 r6c2=6 (board at 50/81)

Reason: In the left 18 cage, r6c1=3 leaves 15 for r5c1 and r6c2, so the pair is 6+9 or 7+8. Row 5 already has 6 at r5c7 and 7 at r5c4, while r6c2 sees 7 at r6c3's box neighbor r4c3. This rules out 7+8 in either order and gives r5c1=9 and r6c2=6.

- Plain fills: r5c9=8 r5c2=4 r5c8=2 r4c8=4 r4c1=2 r6c3=8 r3c3=9 r3c2=8

- Plain fills: r9c3=6 r9c7=8 r8c7=4

### Step 19: r8c1=8 r9c2=9 (board at 63/81)

Reason: In the lower-left 20 cage, r8c2=2 and r9c1=1 leave 17 for r8c1 and r9c2, so they are 8 and 9. Column 1 already has r5c1=9, thus r8c1=8 and r9c2=9.

- Plain fills: r7c1=4 r7c2=7 r7c6=9 r8c6=7 r8c5=1 r7c5=8 r8c8=9 r8c9=6

- Plain fills: r7c8=1 r7c9=5 r1c9=3 r1c8=5 r9c9=7 r9c8=3 r6c9=9 r6c8=7


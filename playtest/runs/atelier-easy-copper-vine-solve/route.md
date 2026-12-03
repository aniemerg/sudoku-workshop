# atelier-easy-copper-vine — step route by gpt-6.2-sol

Model-written draft. Every placement was checked against the solution, but the wording of each
hint is unreviewed, and the ratings are the tester's opinion, not calibrated difficulty.

- Filled 81/81 · 24 reasoned steps (43 cells) · 38 plain fills · 0 reveals · 0 wrong placements
- Stepped cells that plain propagation had not already forced: 0

## Tester assessment

- Difficulty 4/10 (tedium 2/5, enjoyment 4/5): The even tip on the eight-cell thermometer fixes the entire line, and the black-dot chains turn that opening into 17 placements quickly. Most remaining variant moves use cage complements or pairs reserved in a row or box. The 18 cage required noticing where 3 could go in row 6, and the 19 cage required checking several sums. Once the 19 cage was resolved, the 12 cage and a run of standard singles finished the grid.
- Hardest point: The 19 cage at r1c5, r1c6 and r2c6 was the first place where I needed to check several distinct candidate cases explicitly. The case r2c6=9 enables a legal sum of 8+2 in the two row 1 cage cells, so the next step is easy to miss: that pair exhausts both options of the cell outside the cage at r1c4. The earlier 3+5 reservation in r1c8/r1c9 is needed to see r1c4's two options. I would show that reservation clearly in any explanation.
- Unused or confusing: All active clue types contributed. The cage colors were explicitly decorative in the public rules and were unnecessary. There was no need to infer anything from missing black dots. The coordinate list and the reminder that cands shows Sudoku-only candidates were clear.

## Route

### Step 1: r2c8=8 r2c9=4 r3c9=2 r4c9=1 (board at 0/81)

Reason: Eight strictly increasing thermometer cells require a tip of at least 8. The even shading makes r2c8=8, so its black-dot neighbor r2c9=4. The next black dot allows 2 or 8 in r3c9, but r2c8 already has 8 in the box, so r3c9=2. The last black dot allows 1 or 4 in r4c9, but r2c9 already has 4 in the column, so r4c9=1.

### Step 2: r9c1=1 r8c2=2 r7c3=3 r6c4=4 (board at 4/81)

Reason: With tip r2c8=8, the eight strictly increasing thermometer cells must contain exactly 1 through 8 in order. The first four cells from the bulb are r9c1=1, r8c2=2, r7c3=3 and r6c4=4.

### Step 3: r5c5=5 r4c6=6 r3c7=7 (board at 8/81)

Reason: The eight-cell thermometer with r2c8=8 has exactly 1 through 8 in order. Its remaining interior cells are r5c5=5, r4c6=6 and r3c7=7, in positions five through seven.

### Step 4: r4c7=3 r5c7=6 (board at 11/81)

Reason: The black dot from thermometer r4c6=6 forces r4c7=3. The next black dot from 3 forces r5c7=6, since half of 3 is not a Sudoku digit.

### Step 5: r6c5=2 r6c6=1 (board at 13/81)

Reason: The two black dots from r6c4=4 run through r6c5 to r6c6. The middle cell is 2 or 8. If r6c5 were 8, r6c6 would have to repeat the 4 already in r6c4, so r6c5=2. Then r6c6=1 since 4 is taken in the row.

### Step 6: r7c4=6 r8c4=3 (board at 15/81)

Reason: The black dot from r7c3=3 gives r7c4=6, and the black dot from that 6 gives r8c4=3. Doubling is the only valid option from 3 and halving is the only valid option from 6.

### Step 7: r8c3=5 (board at 17/81)

Reason: The 14 cage at r7c3, r7c4 and r8c3 has r7c3=3 and r7c4=6, so r8c3=14−3−6=5.

### Step 8: r5c4=7 (board at 18/81)

Reason: The 18 cage at r5c4, r5c5, r6c4 and r6c5 contains 5, 4 and 2 in the three placed cells, so r5c4=18−5−4−2=7.

### Step 9: r3c6=4 (board at 19/81)

Reason: The 17 cage at r3c6, r3c7 and r4c6 has r3c7=7 and r4c6=6, so r3c6=17−7−6=4.

### Step 10: r6c7=5 r7c7=2 (board at 20/81)

Reason: In the 8 cage at r6c6, r6c7 and r7c7, r6c6=1 leaves 7 for the other two. The distinct pairs avoiding 1 are 2+5 and 3+4. r6c7 sees r6c5=2, r4c7=3 and r6c4=4, so r6c7=5 and r7c7=2.

### Step 11: r3c8=6 (board at 22/81)

Reason: In the 20 cage at r1c8, r1c9, r2c8 and r2c9, the 8 and 4 leave 8 for r1c8 and r1c9. The distinct options are 1+7, 2+6 and 3+5. The box has 7 at r3c7 and 2 at r3c9, leaving 3+5. The three other missing box digits are 1, 6 and 9, and r5c7=6 rules out 6 in both r1c7 and r2c7, so r3c8=6.

- Pencil marks made: r1c8 centre 35, r1c9 centre 35, r1c7 centre 19, r2c7 centre 19

### Step 12: r4c3=7 (board at 23/81)

Reason: The only distinct triple summing to 24 in the cage r3c2, r3c3 and r4c3 is 7+8+9. r3c7=7 rules out 7 in the two cage cells in row 3, so r4c3=7.

- Pencil marks made: r3c2 centre 89, r3c3 centre 89

### Step 13: r3c1=5 (board at 24/81)

Reason: The 6 cage at r1c2, r2c2 and r2c3 reserves 1, 2 and 3 in the top-left box. In row 3, the 24 cage reserves 8 and 9 at r3c2 and r3c3, and r3c6–r3c9 are 4, 7, 6 and 2. The remaining row digits for r3c1, r3c4 and r3c5 are 1, 3 and 5, which leaves only 5 at r3c1.

### Step 14: r3c4=1 r3c5=3 (board at 25/81)

Reason: With r3c1=5 and the 24 cage reserving 8 and 9 at r3c2 and r3c3, row 3 needs 1 and 3 at r3c4 and r3c5. r8c4=3 rules out 3 at r3c4, so r3c4=1 and r3c5=3.

- Plain fills: r4c2=5 r5c6=3

### Step 15: r5c1=9 (board at 29/81)

Reason: In row 6, 3 can only go in r6c1 or r6c2 because r4c7=3 blocks the three right box cells, r6c4–r6c7 are filled, and r7c3=3 blocks r6c3. Both available cells belong to the 18 cage with r5c1. With 3 assigned, the only distinct pairs totaling 15 are 6+9 and 7+8. r4c3=7 blocks 7 across the cage, and r5c7=6 rules out 6 at r5c1, so r5c1=9 and r6c1/r6c2 hold 3 and 6.

- Pencil marks made: r6c1 centre 36, r6c2 centre 36

### Step 16: r6c3=8 (board at 30/81)

Reason: The 18 cage forces 3 and 6 into r6c1 and r6c2, so the still-missing digits in row 6 are 7, 8 and 9. At r6c3 the box already contains r4c3=7 and r5c1=9, leaving r6c3=8.

- Plain fills: r5c9=8 r3c3=9 r3c2=8

### Step 17: r8c1=8 r9c2=9 (board at 34/81)

Reason: The 20 cage at r8c1, r8c2, r9c1 and r9c2 has r8c2=2 and r9c1=1, leaving 17. The only pair is 8+9, and r5c1=9 prevents 9 in r8c1. Thus r8c1=8 and r9c2=9.

### Step 18: r7c1=4 (board at 36/81)

Reason: The 6 cage at r1c2, r2c2 and r2c3 reserves 1, 2 and 3. With r3c1=5, r3c2=8 and r3c3=9, the top-left box needs 7 in r1c1, r1c3 or r2c1. r4c3=7 blocks r1c3, so one top cell in column 1 must be 7. At r7c1 the row shows 3, 6 and 2, the column shows 5, 9, 8 and 1, and 7 is reserved, leaving r7c1=4.

- Plain fills: r7c2=7 r4c1=2 r9c3=6

### Step 19: r4c8=4 r5c8=2 (board at 40/81)

Reason: The 15 cage at r4c7, r4c8, r5c7 and r5c8 has r4c7=3 and r5c7=6, leaving 6 for the other two cells. The distinct pairs totaling 6 are 1+5 and 2+4. r4c9=1 is in the same box, blocking 1 in both cells, and r4c1=2 rules out 2 in r4c8. Therefore r4c8=4 and r5c8=2.

### Step 20: r1c3=4 (board at 42/81)

Reason: Column 3 needs 1, 2 and 4 at r1c3, r2c3 and r5c3. The 6 cage at r1c2, r2c2 and r2c3 reserves 1, 2 and 3 in the top-left box, leaving r1c3=4.

- Plain fills: r5c3=1 r5c2=4 r2c3=2

### Step 21: r6c2=6 r6c1=3 (board at 46/81)

Reason: Column 2 is missing 1, 3 and 6. The 6 cage already has r2c3=2, so its two cells r1c2 and r2c2 reserve 1+3 in the column, giving r6c2=6. Within the 18 cage r5c1=9 then leaves r6c1=18−9−6=3.

- Already marked before placing: r6c2 centre 36; r6c1 centre 36

### Step 22: r1c2=1 r2c2=3 (board at 48/81)

Reason: The 6 cage with r2c3=2 leaves 1 and 3 at r1c2 and r2c2. Row 1 already has 3 reserved in r1c8 or r1c9 by their 3+5 pair in the 20 cage, so r1c2=1 and r2c2=3.

- Plain fills: r1c7=9 r2c7=1

### Step 23: r1c5=6 r1c6=8 r2c6=5 (board at 52/81)

Reason: The 19 cage sits at r1c5, r1c6 and r2c6. After reserving 3+5 in r1c8/r1c9, Sudoku leaves r1c4={2,8}, r1c5={6,7,8}, r1c6={2,7,8} and r2c6={5,7,9}. If r2c6=7, the first two cells cannot make the required 12. If r2c6=9, they must be r1c5=8 and r1c6=2 to make 10, leaving r1c4 without a digit. Thus r2c6=5, and the only distinct arrangement totaling 14 for the first two cells is r1c5=6 and r1c6=8.

- Plain fills: r1c1=7 r1c4=2 r2c4=9 r7c6=9

- Plain fills: r2c1=6 r2c5=7 r4c4=8 r4c5=9

- Plain fills: r9c4=5 r8c7=4 r9c7=8

### Step 24: r9c5=4 (board at 66/81)

Reason: The 12 cage at r8c4, r9c4 and r9c5 has r8c4=3 and r9c4=5, so r9c5=12−3−5=4.

- Plain fills: r8c5=1 r8c6=7 r9c6=2 r7c5=8

- Plain fills: r7c9=5 r7c8=1 r1c9=3 r1c8=5

- Plain fills: r9c9=7 r9c8=3 r6c9=9 r6c8=7

- Plain fills: r8c8=9 r8c9=6


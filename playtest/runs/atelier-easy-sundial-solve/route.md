# atelier-easy-sundial — step route by gpt-6.2-sol

Model-written draft. Every placement was checked against the solution, but the wording of each
hint is unreviewed, and the ratings are the tester's opinion, not calibrated difficulty.

- Filled 81/81 · 19 reasoned steps (34 cells) · 47 plain fills · 0 reveals · 0 wrong placements
- Stepped cells that plain propagation had not already forced: 0

## Tester assessment

- Difficulty 2/10 (tedium 2/5, enjoyment 3/5): The central nine-cell thermometer and the four corner 6/24 cages with thermometers gave me 21 immediate placements. Eight adjacent two-cell cages then reduced to subtraction. After that I needed ordinary Sudoku singles and two short cage arguments, with no guessing, pencilled trial cases, or reveals. The long final singles run was straightforward.
- Hardest point: The top-middle 15 cage was the first point beyond direct assignment or subtraction. Once r1c5 was 5, the remaining cells r1c4/r2c4 had to be 4/6 because r2c4 could only be 4 or 6. That put the box's 1 in r3c4. The later 13 cage required noticing the hidden 3 at r6c1 and ruling out 5+5 and 7+3 for the cage's other two cells.
- Unused or confusing: All five thermometers and every listed cage contributed to my route. The written clue ordering and color rule were clear. The clue-list view does not show the artwork, so I could assess the clue density but not how busy the printed layout looks. I liked the symmetrical corner openings. The eight successive subtraction cages and the long standard-Sudoku finish offered relatively little variety.

## Route

### Step 1: r5c5=1 r5c4=2 r4c4=3 r4c5=4 (board at 0/81)

Reason: The nine-cell central thermometer must be 1–9 in order, so its first four cells r5c5, r5c4, r4c4 and r4c5 take 1, 2, 3 and 4 respectively.

### Step 2: r4c6=5 r5c6=6 r6c6=7 r6c5=8 (board at 4/81)

Reason: The nine-cell central thermometer must be 1–9 in order, so positions five through eight r4c6, r5c6, r6c6 and r6c5 take 5, 6, 7 and 8 respectively.

### Step 3: r6c4=9 (board at 8/81)

Reason: The nine-cell central thermometer must be 1–9 in order, so its last cell r6c4 takes 9.

### Step 4: r2c1=1 r1c1=2 r1c2=3 (board at 9/81)

Reason: The northwest three-cell 6 cage must use 1, 2, 3. Its thermometer orders them as r2c1=1, r1c1=2 and r1c2=3.

### Step 5: r1c8=7 r1c9=8 r2c9=9 (board at 12/81)

Reason: The northeast three-cell 24 cage must use 7, 8, 9. Its thermometer orders them as r1c8=7, r1c9=8 and r2c9=9.

### Step 6: r8c9=1 r9c9=2 r9c8=3 (board at 15/81)

Reason: The southeast three-cell 6 cage must use 1, 2, 3. Its thermometer orders them as r8c9=1, r9c9=2 and r9c8=3.

### Step 7: r9c2=7 r9c1=8 r8c1=9 (board at 18/81)

Reason: The southwest three-cell 24 cage must use 7, 8, 9. Its thermometer orders them as r9c2=7, r9c1=8 and r8c1=9.

### Step 8: r3c5=7 (board at 21/81)

Reason: The 11 cage r4c5/r3c5 has r4c5=4, so r3c5=7.

### Step 9: r3c6=2 (board at 22/81)

Reason: The 7 cage r4c6/r3c6 has r4c6=5, so r3c6=2.

### Step 10: r5c7=3 (board at 23/81)

Reason: The 9 cage r5c6/r5c7 has r5c6=6, so r5c7=3.

### Step 11: r7c6=3 (board at 24/81)

Reason: The 10 cage r6c6/r7c6 has r6c6=7, so r7c6=3.

### Step 12: r7c5=9 (board at 25/81)

Reason: The 17 cage r6c5/r7c5 has r6c5=8, so r7c5=9.

### Step 13: r7c4=8 (board at 26/81)

Reason: The 17 cage r6c4/r7c4 has r6c4=9, so r7c4=8.

### Step 14: r5c3=9 (board at 27/81)

Reason: The 11 cage r5c4/r5c3 has r5c4=2, so r5c3=9.

### Step 15: r4c3=2 (board at 28/81)

Reason: The 5 cage r4c4/r4c3 has r4c4=3, so r4c3=2.

- Plain fills: r8c6=4

- Plain fills: r9c6=1 r1c6=9 r2c6=8

### Step 16: r9c5=6 (board at 33/81)

Reason: In the bottom 11 cage r9c5/r9c6/r8c6, the placed digits r9c6=1 and r8c6=4 leave 6 for r9c5.

- Plain fills: r1c5=5 r9c4=5 r9c3=4 r9c7=9

- Plain fills: r8c4=7 r8c5=2 r2c5=3

- Plain fills: r3c2=9 r2c3=7 r3c3=8 r8c3=3

### Step 17: r3c4=1 (board at 45/81)

Reason: The 15 cage r1c5/r1c4/r2c4 has r1c5=5, so r1c4 and r2c4 sum to 10. The placed 5 in r9c4 rules out 5 in column 4, and r2c4 has only 4 or 6 available in its row, column and box. Therefore r1c4 and r2c4 are 4/6 and the only place for 1 in the top-middle box is r3c4.

- Plain fills: r1c3=6 r1c4=4 r1c7=1 r2c4=6

- Plain fills: r3c9=3 r6c1=3

### Step 18: r5c1=4 r6c2=6 (board at 52/81)

Reason: In the lower-left 13 cage r5c1/r6c1/r6c2, r6c1=3 leaves 10 for the other two distinct cells. r5c1 can only be 4, 5 or 7. A 5 would require a repeated 5, and a 7 would require the already used 3. This leaves r5c1=4 and r6c2=6.

- Plain fills: r4c1=7 r4c9=6

### Step 19: r4c8=9 (board at 56/81)

Reason: The 18 cage r4c9/r3c9/r4c8 has r4c9=6 and r3c9=3, so r4c8=9.

- Plain fills: r3c1=5 r2c2=4 r7c1=6 r8c2=5

- Plain fills: r4c7=8 r4c2=1 r8c7=6 r8c8=8

- Plain fills: r5c2=8 r5c8=5 r5c9=7

- Plain fills: r6c9=4 r7c9=5 r7c2=2 r7c3=1

- Plain fills: r2c8=2 r2c7=5 r3c7=4 r3c8=6

- Plain fills: r6c3=5 r6c7=2 r6c8=1 r7c8=4

- Plain fills: r7c7=7


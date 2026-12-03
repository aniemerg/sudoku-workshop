# path-garden-pebble-brook — step route by gpt-6.2-sol

Model-written draft. Every placement was checked against the solution, but the wording of each
hint is unreviewed, and the ratings are the tester's opinion, not calibrated difficulty.

- Filled 81/81 · 25 reasoned steps (42 cells) · 39 plain fills · 0 reveals · 0 wrong placements
- Stepped cells that plain propagation had not already forced: 5

## Tester assessment

- Difficulty 4/10 (tedium 2/5, enjoyment 4/5): The 7 thermo cage gives the digits 1,2,4 and sets the brook's common sum. That creates several quick placements, including three one-cell segments. The middle needs some cross-box tracking of 1,2,4 and one short contradiction using the 14 cage. The ending is mostly ordinary singles.
- Hardest point: The 14 cage at r3c7,r4c7 was the main sticking point. Row 3 gives r3c7 the pair 8,9. Testing 8 makes r4c7=6, and then the middle-right box has nowhere for 8 because r5c7 sees r3c7 and row 6 already has r6c1=8. The other substantial deduction was tracking 1,2,4 through both bottom brook segments to confine those digits to row 9 of the bottom-right box.
- Unused or confusing: I used all ten cages, the thermo, and the brook. The written rules made their overlaps clear. Reusing 1,2,4 for several three-cell segments repeated the same arithmetic, but the constraints each time came from different rows, columns or cages. No unsupported accepted entries found. This was a text-only playtest.

## Route

### Step 1: r2c2=1 r3c2=2 r3c3=4 (board at 0/81)

Reason: The top-left thermo cage r2c2–r3c2–r3c3 totals 7. Its only distinct triple is 1,2,4, so from bulb to tip r2c2=1, r3c2=2 and r3c3=4.

### Step 2: r4c4=7 (board at 3/81)

Reason: The brook's segment in the top-left box is its 7 cage at r2c2,r3c2,r3c3. The center box segment consists of r4c4 alone, so r4c4=7.

### Step 3: r3c8=1 r3c9=3 (board at 4/81)

Reason: The top-right brook segment r1c7,r2c7,r3c8 totals 7, so its distinct digits are 1,2,4. In the 4 cage r3c8,r3c9 the digits are 1 and 3, making r3c8=1 and r3c9=3.

### Step 4: r6c2=7 r6c1=8 (board at 6/81)

Reason: The middle-left brook segment is just r6c2, so it equals the 7 established by the top-left cage. That leaves r6c1=8 in the 15 cage at r6c1,r6c2.

### Step 5: r7c7=7 (board at 8/81)

Reason: The bottom-right brook segment is just r7c7. It equals the 7 established by the top-left cage, so r7c7=7.

### Step 6: r7c2=4 r8c2=8 (board at 9/81)

Reason: The bottom-left brook segment r7c1,r7c2,r8c3 totals 7, so it uses 1,2,4. In the 12 cage r7c2,r8c2, a 1 or 2 at r7c2 would leave more than 9. Thus r7c2=4 and r8c2=8.

### Step 7: r5c8=7 (board at 11/81)

Reason: The middle-right brook segment r4c9,r5c9,r6c8 uses 1,2,4. In that box, r4c7,r5c7,r6c7 see r7c7=7, r4c8 sees r4c4=7, and r6c9 sees r6c2=7. The remaining place for 7 is r5c8.

### Step 8: r9c7=1 (board at 12/81 · goes beyond plain propagation)

Reason: The bottom-left brook gives r7c1 and r8c3 the two digits 1,2. The bottom-middle brook must use 1,2,4 too, and r7c6 cannot be 4 because r7c2=4. Thus r7c1 and r7c6 use 1,2 in row 7, and r7c6 equals r8c3. This makes r8c3,r8c4,r8c5 use 1,2,4 in row 8. The bottom-right box therefore places all of 1,2,4 in row 9. The top-right brook already puts 2 and 4 in r1c7,r2c7, so r9c7=1.

### Step 9: r3c5=5 r2c6=2 (board at 13/81)

Reason: The 22 cage r2c5,r3c5,r3c6 needs at least 5 in each cell, since the other two can contribute at most 8+9. The top-middle brook has r3c5+r2c6=7, so r2c6 is 1 or 2. Row 2 already contains r2c2=1, forcing r2c6=2 and r3c5=5.

### Step 10: r1c7=2 r2c7=4 (board at 15/81)

Reason: The top-right brook has r3c8=1 and needs 2 and 4 at r1c7,r2c7. Row 2 already has r2c6=2, forcing r2c7=4 and r1c7=2.

### Step 11: r3c1=7 (board at 17/81)

Reason: In row 3 the 22 cage holds 8 and 9 in r3c6 and r2c5 after r3c5=5. The other empty cells in row 3 are r3c1,r3c4,r3c7. Column 4 contains r4c4=7 and column 7 contains r7c7=7, leaving just r3c1=7.

### Step 12: r7c6=1 r7c1=2 r8c3=1 (board at 18/81 · goes beyond plain propagation)

Reason: The bottom-middle brook puts r7c6 among 1,2,4, and r7c2=4 and r2c6=2 rule out 4 and 2, so r7c6=1. The bottom-left brook has r7c2=4, leaving 1 and 2 for r7c1,r8c3. Row 7 already has the 1 at r7c6, so r7c1=2 and r8c3=1.

### Step 13: r7c4=5 r7c5=3 (board at 21/81)

Reason: The 8 cage r7c4,r7c5 has possible pairs 1+7,2+6,3+5. Row 7 has 1 at r7c6, 2 at r7c1 and 7 at r7c7, so only 3+5 fits. Column 5 has r3c5=5, so r7c5=3 and r7c4=5.

### Step 14: r7c8=8 r8c8=9 (board at 23/81)

Reason: The 17 cage r7c8,r8c8 needs 8 and 9. Row 8 has r8c2=8, so r8c8=9 and r7c8=8.

- Plain fills: r7c9=6

- Plain fills: r7c3=9

### Step 15: r3c4=6 (board at 27/81)

Reason: Row 3 lacks 6,8,9 at r3c4,r3c6,r3c7. With r3c5=5, the 22 cage forces r2c5 and r3c6 to take 8 and 9. Those cells share the top-middle box with r3c4, which therefore takes 6.

### Step 16: r2c4=3 (board at 28/81)

Reason: The top-middle box has 5 at r3c5, 6 at r3c4, 2 at r2c6 and the cage's 8,9 pair at r2c5,r3c6. So r2c4 is among 1,3,4,7. Row 2 contains r2c2=1 and r2c7=4, and column 4 contains r4c4=7, leaving r2c4=3.

### Step 17: r2c9=7 (board at 29/81)

Reason: Row 2 needs a 7. r2c1 and r2c3 share the top-left box with r3c1=7, r2c5 is 8 or 9 in the 22 cage after r3c5=5, and r2c8 sees r5c8=7. This leaves r2c9=7.

### Step 18: r4c8=3 (board at 30/81 · goes beyond plain propagation)

Reason: Column 8 needs a 3. r1c8 and r2c8 are in the box of r3c9=3, and r6c8 is on the middle-right brook with digits 1,2,4. The bottom-right box puts 1,2,4 wholly in row 9 because rows 7 and 8 already use these digits outside the box, so r9c8 cannot be 3 either. Thus r4c8=3.

### Step 19: r3c7=9 r4c7=5 (board at 31/81)

Reason: r3c7 is 8 or 9 because row 3 is missing those two digits at r3c6,r3c7. If r3c7=8, the 14 cage forces r4c7=6. The middle-right box could then put 8 nowhere: r5c7 sees that r3c7=8, row 6 already has r6c1=8, r4c8 is 3, r5c8 is 7 and all other cells are on the 1,2,4 segment. So r3c7=9 and the cage gives r4c7=5.

### Step 20: r5c7=8 (board at 33/81)

Reason: In the middle-right box, r4c7=5, r4c8=3, r5c8=7 and the brook has 1,2,4 at r4c9,r5c9,r6c8. Since row 6 has r6c1=8, the box has just r5c7 for 8.

### Step 21: r6c7=6 r6c9=9 (board at 34/81)

Reason: The middle-right box has 1,2,4 on the brook at r4c9,r5c9,r6c8 and 3,5,7,8 at r4c8,r4c7,r5c8,r5c7. Thus r6c7 and r6c9 are 6,9. In column 7, r3c7=9 forces r6c7=6 and r6c9=9.

- Plain fills: r3c6=8 r2c5=9 r8c7=3

- Plain fills: r1c9=8 r2c3=8

### Step 22: r8c9=5 (board at 41/81)

Reason: The bottom-middle brook is 7 and already has r7c6=1, so r8c4,r8c5 are 2 and 4. In row 8 the placed digits r8c2=8,r8c3=1,r8c7=3,r8c8=9 then leave only 5,6,7 for r8c9. Column 9 has r7c9=6 and r2c9=7, so r8c9=5.

### Step 23: r8c1=6 r8c6=7 (board at 42/81)

Reason: The 7 segment r7c6,r8c5,r8c4 has r7c6=1, so r8c4,r8c5 hold 2,4. The only other blanks in row 8 are r8c1,r8c6 for 6,7. Column 1 contains r3c1=7, so r8c1=6 and r8c6=7.

- Plain fills: r9c3=7

- Plain fills: r2c1=5 r2c8=6 r1c8=5 r9c1=3 r9c2=5 r1c1=9

### Step 24: r4c2=9 r5c2=3 r5c1=4 (board at 51/81)

Reason: The 8 cage r4c3,r5c3 cannot use 1+7 because middle-left already has r6c2=7, and neither 3 nor 5 of 3+5 can go in r4c3 because r4c8=3 and r4c7=5. So those two cage cells use 2 and 6. Column 2 has 1,2,4,5,7,8 at r2c2,r3c2,r7c2,r9c2,r6c2,r8c2, and middle-left's 6 is in the 8 cage. This leaves 3 or 9 for r4c2 and r5c2. Row 4 has r4c8=3, making r4c2=9 and r5c2=3. The 7 cage at r5c1,r5c2 then gives r5c1=4.

- Plain fills: r4c1=1 r5c9=1 r1c2=6 r1c3=3

- Plain fills: r6c6=3 r1c6=4 r1c4=1 r1c5=7 r4c6=6

### Step 25: r4c3=2 r5c3=6 (board at 63/81)

Reason: The 8 cage r4c3,r5c3 needs 2 and 6 since r6c2=7 blocks 1+7, and r4c8=3 and r4c7=5 block 3+5 at r4c3. Now r4c6=6 forces r4c3=2 and r5c3=6.

- Plain fills: r5c5=2 r5c4=9 r5c6=5 r4c9=4 r4c5=8 r6c8=2 r6c3=5 r6c4=4 r6c5=1

- Plain fills: r8c4=2 r8c5=4 r9c4=8 r9c5=6 r9c6=9 r9c8=4 r9c9=2


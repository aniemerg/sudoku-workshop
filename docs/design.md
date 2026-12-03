# Designing a puzzle worth solving

A picture is the design brief, not decoration added after a grid is complete. The
intended sequence is:

**featured rule + visual idea → a digit-free local deduction → cell-level
compositions → a useful handoff → an exact unique prototype → blind solve and edit →
revision.**

Nothing here is a score. These are the habits that produced the puzzles that
survived, and the reasons the others were set aside.

## What the owner's eye rewards

The project's owner looked at every puzzle and compared about fifty pairs by
appearance, with a written reason for most. Models are poor judges of this, so treat
the pattern in his reasons as the brief.

**Rewarded**

- **Symmetry with a deliberate break in it.** "Pleasing symmetry with just enough
  broken symmetry to make it interesting." Perfect symmetry alone reads as bland.
- **A drawing that reads as its subject.** An anchor that looks like an anchor, a
  stack of gifts, lines that evoke rain, a willow, a layout like an underground map.
  A figurative title does not excuse disconnected marks; an abstract pattern should
  stay an abstract pattern.
- **A distinctive clue pattern.** Something the eye has not seen in the last ten
  puzzles: a stair-step of cages with V and X marks, a centre circle with arrows
  going outward, dotted lines used as a visual texture.
- **Colour that draws the eye.** Coordinated fills and a line colour chosen on
  purpose. A dull default thermometer colour can sink an otherwise colourful design.
  A limited palette is fine when the pattern is strong.
- **Clean and no-nonsense.** Clear negative space, room for pencil marks.
- **It makes you want to play.** Being drawn to try a puzzle decided a few close calls.

**Marked down**

- **Bland.** The most frequent complaint. Pleasant, orderly and forgettable.
- **Busy or noisy.** Too many marks, clue families or crossings; hard to decipher at
  a glance.
- **Harsh strokes.** Big slashes across the centre of the grid.
- **Looks unfinished.** Cages without totals read as an incomplete puzzle.
- **Given digits.** "Annoying given numbers." Prefer none.
- **Looks hard.** An intimidating page is a cost even when the design is striking.

## Keep the visual promise separate from the mathematical promise

Decide what each part of the picture *is* in the rules, and say so in the written
rules. For a palm tree, one possible assignment:

| Visual role | Drawn as | Typed clue | Reason to try it |
| --- | --- | --- | --- |
| Trunk | Brown line | `renban` | One structural interval can connect the crown and the lower boxes. |
| Fronds | Green lines | `whisper` | Long leaves can carry low/high information. |
| Coconuts | Filled circles | `odd` | Parity can sharpen a crown interaction with little extra ink. |

Brown is not intrinsically a renban; the rules make that assignment explicit, and
changing the palette must not change the clues. Do not use two indistinguishable
line styles for different rules. Leave out picture features that have no structural
role. If the picture's geometry cannot support a useful interaction, choose a
different rule assignment or a different picture rather than covering it with rescue
clues. If the picture repeatedly fights the mathematics, revise the picture.

The rule should help generate the shape. Palindromes show why: opposite positions
repeat, so they must not see one another in a row, column or box. A literal mirrored
wing may be impossible while an offset ribbon expresses the same idea with valid
equalities.

## Write a composition contract before adding clues

Record it in the design file under `design.compositionContract`. The example designs
all have one.

- **identity:** the few strokes that make the subject readable at thumbnail size.
- **clueRoles:** every line, dot, square and circle belongs to a named part of the
  composition and has a job in the solve.
- **emptySpace:** cells reserved for breathing room and pencil marks.
- **admissibleRepairs:** a finite menu of changes consistent with those roles.
- A stop condition: when to abandon the composition rather than obscure it.

Make two or three cell-level layouts and look at them without digits before chasing
uniqueness. State what each is willing to sacrifice: exact symmetry, one stroke, a
third rule family. Protect the silhouette and the intended insight; let secondary
details move.

### The composition budget

`lab/composition.py` counts what is on the page, and `scripts/preflight.py` reports
it. Defaults: at most 3 conceptual rule families, 4 long strokes, 6 path strokes,
2 thermometers, 3 renbans, 12 small marks, 6 cage labels, 2 cells where paths meet,
no crossings or overlapping segments, no given digits, and at least 24 empty cells.
A flag is a question, not a verdict. When the motif needs more of something, declare
it with a reason, inside the composition contract:

```json
"design": {
  "compositionContract": {
    "budgetExceptions": {
      "cageLabels": {"limit": 16, "reason": "Eight two-cell inner rays and eight three-cell outer petals form one repeated radial composition."}
    }
  }
}
```

The keys are the metric names preflight prints (`cageLabels`, `pathStrokes`,
`longStrokes`, `thermometers`, `renbans`, `conceptualFamilies`, `smallMarks`,
`junctionCells`, `tripleJunctionCells`, `properCrossings`, `overlappingSegments`,
`minimumEmptyCells`). An unknown key is an error. A block placed directly under
`design` is ignored, and preflight warns about it. A reason must describe the
composition. "Needed for uniqueness" is not a reason.

### Colour

- Colour a whole cage uniformly. Ordinary cells are not decorative pixels: do not
  paint bands across cages to rescue a silhouette.
- When a design fills cages, fill all of them unless the composition has a stated
  reason not to.
- Give cages that share an edge different colours. A deliberate continuous motif (two
  cages that read as one drooping leaf) can be a named exception, recorded with the
  exact cage pair and reason in `compositionContract.cages.exceptions`.
- Colour never supplies a rule by itself.
- Turn concrete visual promises into checks: if the cages are gift parcels, each is a
  rectangle with a printed total (`"cages": {"requireSums": true, "requireRectangles": true}`).
  Never leave an unsummed outline behind after deleting a cage total.
- Two or three coordinated colours and one accent for a functional distinction, not
  one arbitrary colour per clue.

## Build a mechanism, then a route

**The brief must name an interaction.** "Even stones force 2/8 along the river" is
testable; "add some parity" is not.

1. **Prove a local opening** using only its actual rules and houses. Write down every
   distinctness premise. A four-cell black-dot chain is 1-2-4-8 only when repeats are
   forbidden by its geometry or another rule.
2. **Remove the featured clue** from that small check. If the inference survives, the
   clue is not doing the job you advertised.
3. **Check digit symmetry before an expensive search.** Replacing every digit `d` with
   `10-d` preserves parity marks, white dots, whispers, renbans and palindromes. A
   design made only of such clues cannot be unique. An oriented thermometer, a
   suitable sum, a ratio dot or a nontrivial arrow breaks the symmetry.
4. **Plan the handoff.** State which other part of the drawing learns from the
   opening. A local trick should feed a different house or clue family and eventually
   return useful information. Avoid several independent islands of identical
   deductions.
5. **Use a three-part arc.** *Opening:* one discoverable observation, ideally without
   filling the board with candidates. *Middle:* information moves into another house
   or family, and the picture shows where to look next. *Finish:* manageable and
   connected to earlier discoveries, not a long unrelated grind.

When a draft has several solutions, compare the alternatives privately, identify the
unresolved relationship and choose one change from the admissible repairs: move a
square, reverse a short thermometer, join a pair with a dot, shorten a line, adjust
a cage. Try one change at a time and record its reason. **Do not sprinkle every true
relation from a solution onto the grid.** Seeded randomness may choose among
equivalent candidates; it must not decide which kinds of clue are allowed.

A rescue clue can make a puzzle unique while bypassing its central insight. That can
justify an easier edition, but make it an intentional decision.

## Three diagnostics for three different questions

| Diagnostic | Question answered | Good use |
| --- | --- | --- |
| Exact solution test | Zero, one or at least two completions? | Reject contradictions; identify unique candidates. |
| Remove one clue | Is this clue needed for uniqueness in this exact draft? | Spot redundant clues, protect necessary ones. |
| Blind solve | What can a solver notice, explain and continue from? | Find unclear openings, good handoffs and tedious stretches. |

A redundant clue may still make the route clearer or the picture more coherent. A
necessary clue may still be visually poor. An unresolved search is not a bad puzzle,
and a unique completion is not an engaging solve.

## Vary the work

Give each new puzzle a one-sentence reason to exist beside its neighbours. Changing
the title or the palette of the same geometry is a presentation variation, not a new
puzzle; check rotations and reflections as well as literal equality.

| Axis | Deliberately vary |
| --- | --- |
| Composition | Recognizable object, landscape, textile, geometric emblem, sparse constellation |
| Shape | One central silhouette, paired forms, diagonal movement, repeated tiles, a border around empty space |
| Featured relation | High/low, odd/even, equality, consecutive sets, ratios, sum decomposition |
| Opening | A bound, a shared set, parity orientation, a repeated digit transfer, a small equation |
| Middle | Travel along one object, jump between matching features, exchange between two families, revisit the opening |

Some deductions are available everywhere and wear out fast. A five-cell Nabner line
must hold 1, 3, 5, 7, 9; a nine-cell thermometer is 1 to 9 in order. Each can carry
an opening once. Repeating it across a set of puzzles is not varied construction.

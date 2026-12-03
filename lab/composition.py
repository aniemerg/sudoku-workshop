"""Reproducible composition checks; neither a beauty nor difficulty rating."""
from collections import Counter
from itertools import combinations

PATHS = {'thermo', 'arrow', 'whisper', 'renban', 'palindrome', 'between',
         'entropic', 'region-sum', 'diagonal', 'nabner', 'modular', 'zipper'}
DEFAULTS = {'longStrokes': 4, 'pathStrokes': 6, 'thermometers': 2, 'renbans': 3,
            'conceptualFamilies': 3, 'junctionCells': 2, 'tripleJunctionCells': 0, 'properCrossings': 0,
            'overlappingSegments': 0, 'smallMarks': 12, 'cageLabels': 6,
            'givenDigits': 0, 'minimumEmptyCells': 24}


def assess_cages(puzzle, requirements=None):
    """Check clue geometry and fills against the declared composition contract.

    ``design.compositionContract.cages`` may require sums and/or rectangles.
    These are editorial requirements, not new Sudoku semantics: intentional
    unsummed cages remain valid when the contract does not require sums.
    Partial coloring requires rework. Equal fills across a shared edge normally
    require rework, but named pairs may intentionally form a continuous motif.
    ``exceptions.sameColorAdjacency`` lists objects with ``cageIds`` (two known
    cage IDs) and a specific structural ``reason``; no blanket waiver exists. The
    preference to fill every cage may be waived only by a nonempty structural
    reason in ``exceptions.allCagesColored``. Fills outside cages likewise need
    a structural reason in ``exceptions.offCageFills``. Neither exception can
    waive required sums/rectangles, partial fills or unrelated adjacent fills.
    Free-text visual approval cannot override these live checks.
    """
    model = puzzle.get('preview', puzzle)
    if requirements is None:
        design = model.get('design', puzzle.get('design', {}))
        contract = design.get('compositionContract', {})
        if not isinstance(contract, dict):
            raise ValueError('The composition contract must be an object')
        requirements = contract.get('cages', {})
    if not isinstance(requirements, dict) or set(requirements) - {'requireSums', 'requireRectangles', 'exceptions'}:
        raise ValueError('Cage requirements accept requireSums, requireRectangles and exceptions only')
    for key in ('requireSums', 'requireRectangles'):
        if key in requirements and type(requirements[key]) is not bool:
            raise ValueError('Cage requirements must be booleans')
    exceptions = requirements.get('exceptions', {})
    if not isinstance(exceptions, dict) or set(exceptions) - {'allCagesColored', 'offCageFills', 'sameColorAdjacency'}:
        raise ValueError('Unknown cage-design exception')
    for key in ('allCagesColored', 'offCageFills'):
        if key in exceptions and (not isinstance(exceptions[key], str) or not exceptions[key].strip()):
            raise ValueError(f'{key} needs a specific structural reason')
    cages = [c for c in model['constraints'] if c['type'] in ('killer', 'nonrepeat')]
    cage_ids = {c.get('id') for c in cages}
    adjacency_exceptions = exceptions.get('sameColorAdjacency', [])
    if not isinstance(adjacency_exceptions, list):
        raise ValueError('sameColorAdjacency must name individual cage pairs and their structural reasons')
    pair_reasons = {}
    for entry in adjacency_exceptions:
        if not isinstance(entry, dict) or set(entry) != {'cageIds', 'reason'}:
            raise ValueError('Each same-color exception needs cageIds and reason')
        pair = entry['cageIds']
        if (not isinstance(pair, list) or len(pair) != 2
                or any(not isinstance(cid, str) or cid not in cage_ids for cid in pair)
                or pair[0] == pair[1]
                or not isinstance(entry['reason'], str) or not entry['reason'].strip()):
            raise ValueError('A same-color exception needs two distinct existing cage IDs and a structural reason')
        key = tuple(sorted(pair))
        if key in pair_reasons:
            raise ValueError('Duplicate same-color cage pair')
        pair_reasons[key] = entry['reason']
    colors = {cell: color.lower() for cell, color in model.get('appearance', {}).get('cellColors', {}).items()}
    rows, cage_cells = [], set()
    for index, cage in enumerate(cages, 1):
        cells = set(cage['cells'])
        cage_cells.update(cells)
        points = {(int(cell[1]), int(cell[3])) for cell in cells}
        rectangle = bool(points) and points == {(r, c)
            for r in range(min(r for r, _ in points), max(r for r, _ in points) + 1)
            for c in range(min(c for _, c in points), max(c for _, c in points) + 1)}
        fills = {colors[cell] for cell in cells if cell in colors}
        count = sum(cell in colors for cell in cells)
        rows.append({'id': cage.get('id', f'cage-{index}'), 'cells': cells, 'points': points,
                     'summed': cage['type'] == 'killer' and type(cage.get('sum')) is int and cage['sum'] > 0,
                     'rectangle': rectangle, 'filled': count, 'fills': fills,
                     'uniform': count == len(cells) and len(fills) == 1})
    problems = {
        'missingSums': [c['id'] for c in rows if not c['summed']],
        'nonrectangularCages': [c['id'] for c in rows if not c['rectangle']],
        'partlyColoredCages': [c['id'] for c in rows if 0 < c['filled'] < len(c['cells'])],
        'multicolorCages': [c['id'] for c in rows if len(c['fills']) > 1],
        'uncoloredCages': [c['id'] for c in rows if not c['filled']],
        'adjacentSameColorCages': [],
        'offCageColoredCells': sorted(set(colors) - cage_cells) if cages else [],
    }
    for first, second in combinations(rows, 2):
        adjacent = any((r + dr, c + dc) in second['points']
                       for r, c in first['points'] for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)))
        if adjacent and first['uniform'] and second['uniform'] and first['fills'] == second['fills']:
            problems['adjacentSameColorCages'].append([first['id'], second['id']])
    errors, flags, waived = [], [], []
    def issue(target, code, values, message):
        if values:
            target.append({'code': code, 'items': values, 'message': message})
    if requirements.get('requireSums'):
        issue(errors, 'missing-sums', problems['missingSums'], 'The cage contract requires a printed sum on every cage.')
    if requirements.get('requireRectangles'):
        issue(errors, 'nonrectangular-cages', problems['nonrectangularCages'], 'The cage contract requires every cage to be a complete rectangle.')
    issue(flags, 'partial-cage-fills', problems['partlyColoredCages'], 'Color must fill complete cages, without leaving cells in the same cage unfilled.')
    issue(flags, 'multicolor-cage-fills', problems['multicolorCages'], 'Use one uniform fill within each colored cage.')
    if any(c['filled'] for c in rows) and problems['uncoloredCages']:
        issue(waived if 'allCagesColored' in exceptions else flags,
              'uncolored-cages', problems['uncoloredCages'], 'When cage fills are used, color every cage or record a specific structural reason for exceptions.')
        if 'allCagesColored' in exceptions:
            waived[-1]['reason'] = exceptions['allCagesColored']
    unwaived_pairs = []
    for pair in problems['adjacentSameColorCages']:
        reason = pair_reasons.get(tuple(sorted(pair)))
        if reason:
            issue(waived, 'same-color-adjacency', [pair], 'These touching cages intentionally share a fill to form a continuous motif.')
            waived[-1]['reason'] = reason
        else:
            unwaived_pairs.append(pair)
    issue(flags, 'same-color-adjacency', unwaived_pairs, 'Use different fills for touching cages unless a named pair intentionally forms one visual motif.')
    if problems['offCageColoredCells']:
        issue(waived if 'offCageFills' in exceptions else flags,
              'off-cage-fills', problems['offCageColoredCells'], 'These background fills do not follow a cage.')
        if 'offCageFills' in exceptions:
            waived[-1]['reason'] = exceptions['offCageFills']
    return {'requirements': requirements, 'cageCount': len(cages), 'problems': problems,
            'errors': errors, 'reviewFlags': flags, 'waivedFlags': waived,
            'passesChecks': not errors and not flags,
            'interpretation': 'Checks of the declared cage design and fills; not Sudoku validity or visual approval.'}


def metrics(puzzle):
    model = puzzle.get('preview', puzzle)
    clues = model['constraints']
    paths = [([c['bulb']] if c['type'] == 'arrow' else []) + c['cells']
             for c in clues if c['type'] in PATHS]
    segments = []
    for i, path in enumerate(paths):
        points = [(int(c[1]), int(c[3])) for c in path]
        segments.extend((i, a, b) for a, b in zip(points, points[1:]))
    def orient(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    crosses = sum(orient(a,b,c)*orient(a,b,d) < 0 and orient(c,d,a)*orient(c,d,b) < 0
                  for (_,a,b), (_,c,d) in combinations(segments, 2))
    edge_counts = Counter(tuple(sorted((a,b))) for _,a,b in segments)
    touched = Counter(cell for path in paths for cell in set(path))
    # Edge/intersection marks don't fill the surrounding cells with ink.
    colored = model.get('appearance', {}).get('cellColors', {})
    ink = set(touched) | set(colored)
    ink.update(f'r{r+1}c{c+1}' for r,row in enumerate(model['grid']) for c,d in enumerate(row) if d in '123456789')
    for clue in clues:
        if clue['type'] in ('odd', 'even', 'killer', 'nonrepeat'):
            ink.update(clue['cells'])
    families = {'parity' if c['type'] in ('odd','even') else
                'Kropki' if c['type'].startswith('kropki-') else
                'cages' if c['type'] in ('killer','nonrepeat') else c['type'] for c in clues}
    small = sum(len(c['cells']) if c['type'] in ('odd', 'even') else 1
                for c in clues if c['type'] in ('odd','even','xv','quadruple','kropki-black','kropki-white'))
    return {'longStrokes': sum(len(p) >= 4 for p in paths), 'pathStrokes': len(paths),
            'thermometers': sum(c['type'] == 'thermo' for c in clues),
            'renbans': sum(c['type'] == 'renban' for c in clues),
            'conceptualFamilies': len(families),
            'junctionCells': sum(n > 1 for n in touched.values()),
            'tripleJunctionCells': sum(n > 2 for n in touched.values()),
            'properCrossings': crosses,
            'overlappingSegments': sum(n-1 for n in edge_counts.values()),
            'smallMarks': small, 'cageLabels': sum(c['type'] == 'killer' for c in clues),
            'quadrupleDigits': sum(len(c['digits']) for c in clues if c['type'] == 'quadruple'),
            'givenDigits': sum(d in '123456789' for row in model['grid'] for d in row),
            'coloredCells': len(colored), 'fillPaletteSize': len({c.lower() for c in colored.values()}),
            'emptyCells': 81-len(ink)}


def assess(puzzle, exceptions=None):
    """Exceptions document a contract, never assert that its picture passed review.

    Overrides require both a numeric limit and a reason. This routine doesn't
    mutate a frozen design or replace a person's inspection of the actual board.
    """
    values = metrics(puzzle)
    limits = dict(DEFAULTS)
    exceptions = exceptions or {}
    for key, entry in exceptions.items():
        if key not in limits or not isinstance(entry, dict) or set(entry) != {'limit','reason'} or not isinstance(entry.get('reason'), str) or not entry['reason'].strip():
            raise ValueError('Each known budget exception needs a reason')
        value = entry.get('limit')
        if type(value) is not int or value < 0:
            raise ValueError('Budget limits must be nonnegative integers')
        limits[key] = value
    flags = []
    for key, limit in limits.items():
        if key == 'minimumEmptyCells':
            if values['emptyCells'] < limit:
                flags.append(f"Only {values['emptyCells']} ink-free cells; contract reserves {limit}.")
        elif values[key] > limit:
            flags.append(f'{key}: {values[key]} exceeds {limit}.')
    cages = assess_cages(puzzle)
    flags.extend('Cage design: ' + item['message'] for item in cages['errors'] + cages['reviewFlags'])
    return {'metrics': values, 'limits': limits, 'exceptions': exceptions, 'cageDesign': cages,
            'withinBudget': not flags, 'flags': flags,
            'interpretation': 'An ink budget and cage-design checks, not a visual approval or a difficulty estimate.'}

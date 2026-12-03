"""Deterministic construction preflight: geometry, budget and exact status.

No model calls. One call answers the questions that otherwise cost a build run
and several debugging turns: is the typed model valid, is the picture inside the
declared composition budget, can the clue geometry ever be satisfied, and does
the exact solver find zero, one or many completions.

Structural checks are conservative. They flag only configurations that are
provably impossible under the typed rules (for example a palindrome whose
mirrored pair shares a house), not merely unusual ones.
"""
from itertools import combinations

from . import _vendor_verifier as V
from . import engine
from .composition import assess as assess_composition
from .construction_policy import assess_standard

STATUS_MEANING = {
    'unique': 'exactly one completion, search exhausted',
    'multiple': 'at least two completions',
    'unsatisfiable': 'no completion exists',
    'budget-exhausted': 'unknown: the search budget ran out',
    'satisfiable-limit-reached': 'at least one completion; uniqueness unknown',
}


CONTRACT_KEYS = ('budgetExceptions', 'cages', 'identity', 'clueRoles', 'emptySpace', 'admissibleRepairs')


def _house(cell):
    row, column = int(cell[1]), int(cell[3])
    return row, column, (row - 1) // 3 * 3 + (column - 1) // 3


def same_house(first, second):
    """True when two distinct cells share a row, column or box."""
    a, b = _house(first), _house(second)
    return a[0] == b[0] or a[1] == b[1] or a[2] == b[2]


def _error(code, clue, cells, message):
    return {'code': code, 'clue': clue, 'cells': list(cells), 'message': message}


def structural_issues(puzzle):
    """Provably impossible or redundant geometry, without solving.

    Validation owns malformed fields. Inspect only well-formed cell paths here
    so useful diagnostics (such as overlong lines) survive an invalid model.
    """
    errors, warnings = [], []
    if not isinstance(puzzle, dict) or not isinstance(puzzle.get('constraints'), list):
        return errors, warnings
    for clue in puzzle['constraints']:
        if not isinstance(clue, dict):
            continue
        kind, identifier = clue.get('type'), clue.get('id')
        cells = clue.get('cells')
        if (not isinstance(cells, list) or not cells
                or any(not isinstance(cell, str) or not engine.CELL.fullmatch(cell) for cell in cells)):
            continue
        if kind == 'palindrome':
            for index in range(len(cells) // 2):
                first, second = cells[index], cells[-1 - index]
                if same_house(first, second):
                    errors.append(_error(
                        'palindrome-house-conflict', identifier, [first, second],
                        f'{first} and {second} are mirrored on the palindrome but share a house, '
                        'so they must be equal and different at once.'))
        elif kind == 'region-sum':
            segments = engine.box_segments([V.cell(cell) for cell in cells])
            singles = [V.ref(segment[0]) for segment in segments if len(segment) == 1]
            for first, second in combinations(singles, 2):
                if same_house(first, second):
                    errors.append(_error(
                        'region-sum-single-conflict', identifier, [first, second],
                        f'Single-cell box segments {first} and {second} must carry the same sum '
                        'but share a house, so they must be different digits.'))
        elif kind == 'renban':
            if len(cells) > 9:
                errors.append(_error('renban-too-long', identifier, cells,
                                     'A renban of more than nine cells cannot hold distinct consecutive digits.'))
            elif len(cells) == 9 and all(_house(c)[0] == _house(cells[0])[0] for c in cells):
                warnings.append(_error('renban-fully-determines-house', identifier, cells,
                                       'A nine-cell renban in one row or column is the ordinary house rule; it adds no information.'))
        elif kind == 'thermo':
            if len(cells) > 9:
                errors.append(_error('thermo-too-long', identifier, cells,
                                     'A thermometer of more than nine cells cannot strictly increase through 1-9.'))
            elif len(cells) == 9:
                warnings.append(_error('thermo-fully-determines-line', identifier, cells,
                                       'A nine-cell thermometer is fixed to 1-9 in order; confirm that this is the intended teaching clue.'))
        elif kind == 'nonrepeat' and len(cells) > 9:
            errors.append(_error('cage-too-long', identifier, cells,
                                 'A non-repeating cage cannot hold more than nine cells.'))
    return errors, warnings


def assess(puzzle, *, seconds=5, solve=True):
    """Return a preflight report. ``ok`` is false only for definite problems."""
    validation = engine.validate(puzzle)
    errors, warnings = [], []
    if not validation['ok']:
        errors.extend(_error('invalid-model', None, [], message) for message in validation['errors'])
    geometry_errors, geometry_warnings = structural_issues(puzzle)
    errors.extend(geometry_errors)
    warnings.extend(geometry_warnings)

    if not validation['ok']:
        # Composition, construction policy and exact search assume a valid typed
        # model. Report the validation failure instead of aborting a multi-file
        # preflight with a parser or InvalidPuzzle exception.
        grid = puzzle.get('grid') if isinstance(puzzle, dict) else None
        givens = (sum(character in '123456789' for row in grid for character in row)
                  if isinstance(grid, list) and all(isinstance(row, str) for row in grid) else None)
        return {
            'id': puzzle.get('id') if isinstance(puzzle, dict) else None,
            'ok': False,
            'errors': errors,
            'warnings': warnings,
            'givenDigits': givens,
            'validation': validation,
            'composition': None,
            'constructionPolicy': None,
            'solving': None,
            'scope': 'Deterministic construction preflight. Not a visual, editorial or difficulty judgement.',
        }

    design = puzzle.get('design') if isinstance(puzzle.get('design'), dict) else {}
    exceptions = (design.get('compositionContract') or {}).get('budgetExceptions', {})
    for key in CONTRACT_KEYS:
        if key in design:
            warnings.append(_error('misplaced-contract-key', None, [],
                                   f'design.{key} is ignored here; it belongs in design.compositionContract.{key}.'))
    composition = None
    try:
        composition = assess_composition(puzzle, exceptions)
    except (TypeError, ValueError, KeyError) as exc:
        errors.append(_error('composition-contract', None, [], f'Composition contract could not be assessed: {exc}'))
    if composition is not None:
        for item in composition['cageDesign']['errors']:
            errors.append(_error('cage-design', None, [], item['message']))
        for item in composition['flags']:
            warnings.append(_error('composition-flag', None, [], item))
        for item in composition['cageDesign']['reviewFlags']:
            warnings.append(_error('cage-review-flag', None, [], item['message']))

    policy = None
    givens = sum(character in '123456789' for row in puzzle.get('grid', []) for character in row)
    if 'constructionPolicy' in design:
        policy = assess_standard(puzzle)
        if not policy['passes']:
            errors.extend(_error('construction-policy', None, [], message) for message in policy['errors'])

    solving = None
    if solve:
        report = engine.analyze(puzzle, seconds=seconds)
        solving = {'status': report['status'], 'uniquenessProved': report.get('uniquenessProved', False),
                   'searchExhausted': report.get('searchExhausted', False),
                   'elapsedSeconds': report.get('elapsedSeconds'),
                   'rootSolvedCells': (report.get('rootPropagation') or {}).get('solvedCells'),
                   'nodes': (report.get('statistics') or {}).get('nodes'),
                   'meaning': STATUS_MEANING.get(report['status'], report['status'])}
        if report['status'] == 'unsatisfiable':
            errors.append(_error('unsatisfiable', None, [], 'The exact solver proved that no completion exists.'))
        elif report['status'] == 'budget-exhausted':
            warnings.append(_error('solve-budget', None, [],
                                   'The exact search ran out of budget; uniqueness remains unknown.'))
        elif report['status'] == 'multiple':
            warnings.append(_error('multiple-solutions', None, [],
                                   'At least two completions exist; this is a sketch or needs a revision.'))
        elif report['status'] == 'satisfiable-limit-reached':
            warnings.append(_error('unique-not-proved', None, [],
                                   'A completion exists but the search did not exhaust alternatives.'))

    return {
        'id': puzzle.get('id'),
        'ok': not errors,
        'errors': errors,
        'warnings': warnings,
        'givenDigits': givens,
        'validation': validation,
        'composition': None if composition is None else {
            'metrics': composition['metrics'], 'limits': composition['limits'],
            'withinBudget': composition['withinBudget'], 'flags': composition['flags'],
            'cageDesignPasses': composition['cageDesign']['passesChecks']},
        'constructionPolicy': policy,
        'solving': solving,
        'scope': 'Deterministic construction preflight. Not a visual, editorial or difficulty judgement.',
    }

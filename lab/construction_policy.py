"""The zero-given construction standard, separate from play readiness.

Old puzzles remain valid and playable. New standard constructions cannot use a
given-digit exception to pass this gate. Numerical variant labels are counted
separately; this policy does not certify uniqueness, appearance or a solve route.
docs/process.md permits justified givens in later rescue editions. Those are
distinct from standard construction; do not weaken this initial-construction
gate to approve them.
"""
from copy import deepcopy

POLICY = {'id': 'zero-givens-v1', 'maximumGivens': 0}


def declare_standard(puzzle):
    """Return a copy with the current construction requirement, without erasing clues."""
    result = deepcopy(puzzle)
    design = result.setdefault('design', {})
    design['constructionPolicy'] = dict(POLICY)
    design.pop('givenException', None)
    contract = design.get('compositionContract', {})
    contract.get('budgetExceptions', {}).pop('givenDigits', None)
    if contract:
        contract.pop('signpostMenu', None)
        contract['admissibleRepairs'] = ('Use separately authored symbolic or geometric revisions within the motif budget. '
                                         'Given-digit additions are prohibited; retain unresolved drafts for another iteration.')
    return result


def assess_standard(puzzle):
    grid = puzzle.get('grid')
    if (not isinstance(grid, list) or len(grid) != 9
            or any(not isinstance(row, str) or len(row) != 9
                   or any(c not in '.0123456789' for c in row) for row in grid)):
        raise ValueError('Construction policy requires a valid nine-by-nine grid.')
    givens = sum(c in '123456789' for row in grid for c in row)
    clues = puzzle.get('constraints', [])
    policy = puzzle.get('design', {}).get('constructionPolicy')
    errors = []
    if givens:
        errors.append(f'Remove all {givens} given digits before accepting a standard construction.')
    if ('constructionPolicy' in puzzle.get('design', {})
            and (policy != POLICY or type(policy.get('maximumGivens')) is not int)):
        errors.append('The declared construction policy must require exactly zero givens.')
    singleton_cages = [c['id'] for c in clues if c['type'] == 'killer' and len(c['cells']) == 1]
    if singleton_cages:
        errors.append('A numbered one-cell cage is a printed given in another notation: '
                      + ', '.join(singleton_cages) + '.')
    return {'policy': dict(POLICY), 'passes': not errors, 'errors': errors,
            'givenDigits': givens,
            'cageTotals': sum(c['type'] == 'killer' for c in clues),
            'quadrupleDigits': sum(len(c['digits']) for c in clues if c['type'] == 'quadruple'),
            'singletonCages': singleton_cages,
            'fullyDeterminedThermometers': [c['id'] for c in clues
                                           if c['type'] == 'thermo' and len(c['cells']) == 9],
            'scope': 'Zero givens and separate label counts; uniqueness, motif and human-route review remain separate.'}


def require_standard(puzzle):
    report = assess_standard(puzzle)
    if not report['passes']:
        raise ValueError(' '.join(report['errors']))
    return report

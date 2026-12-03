"""Optional independent construction/checking backend for all canonical types.

Z3 is imported only when this module's construction API is invoked. The
standard-library engine and the solve tool do not depend on it. Every digit is an unsigned
four-bit value; sums and ratio arithmetic are explicitly widened before use.
"""
from collections import Counter
import math
import time

import hashlib
import json

from .engine import InvalidPuzzle, validate

VERSION = 'workshop-z3-1'


def input_hash(puzzle):
    return hashlib.sha256(json.dumps(puzzle, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _z3():
    import z3
    return z3


def _budget(seconds):
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds < 0:
        raise ValueError('seconds must be a finite nonnegative number')
    return float(seconds)


def _validate(puzzle):
    result = validate(puzzle)
    if not result['ok']:
        raise InvalidPuzzle('; '.join(result['errors']))


def cell_index(cell):
    return 9*(int(cell[1])-1) + int(cell[3])-1


def digit_sum(values):
    """Sum at most 81 unsigned four-bit digits in twelve bits (max 729)."""
    z3 = _z3(); values = list(values)
    if len(values) > 81 or any(not z3.is_bv(v) or v.size() != 4 for v in values):
        raise ValueError('digit_sum accepts at most 81 four-bit digit expressions')
    return sum((z3.ZeroExt(8, v) for v in values), z3.BitVecVal(0, 12))


def _box(cell):
    return (cell//27)*3 + (cell%9)//3


def _segments(cells):
    groups = []
    for cell in cells:
        if not groups or _box(cell) != _box(groups[-1][-1]):
            groups.append([])
        groups[-1].append(cell)
    return groups


def build_solver(puzzle, *, seed=0, seconds=10):
    """Return (Z3 solver, 81 unsigned 4-bit digits), in row-major order.

    This constructor requires a positive per-check timeout. For a total-budget
    solve and blocked-grid proof use verify(); its zero budget never calls Z3.
    Custom construction constraints added by a caller are not canonical evidence;
    re-run verify() on the final answer-free puzzle before publishing it.
    """
    _validate(puzzle); seconds = _budget(seconds)
    if seconds == 0:
        raise ValueError('build_solver requires a positive timeout; zero would disable Z3 limits')
    if type(seed) is not int:
        raise ValueError('seed must be an integer')
    z3 = _z3(); xs = [z3.BitVec('digit_' + str(i), 4) for i in range(81)]
    solver = z3.SolverFor('QF_BV')
    solver.set(timeout=max(1, math.ceil(seconds*1000)), random_seed=seed % 2147483647)
    solver.add(*[z3.And(z3.UGE(v, 1), z3.ULE(v, 9)) for v in xs])
    houses = [[r*9+c for c in range(9)] for r in range(9)]
    houses += [[r*9+c for r in range(9)] for c in range(9)]
    houses += [[(br+r)*9+bc+c for r in range(3) for c in range(3)] for br in (0, 3, 6) for bc in (0, 3, 6)]
    solver.add(*[z3.Distinct(*[xs[i] for i in house]) for house in houses])
    for i, character in enumerate(''.join(puzzle['grid'])):
        if character not in '.0':
            solver.add(xs[i] == int(character))
    category = lambda v: z3.If(z3.ULE(v, 3), z3.BitVecVal(0, 2), z3.If(z3.ULE(v, 6), z3.BitVecVal(1, 2), z3.BitVecVal(2, 2)))
    gap = lambda a, b, minimum: z3.Or(z3.And(z3.UGE(a, b), z3.UGE(a-b, minimum)),
                                    z3.And(z3.UGE(b, a), z3.UGE(b-a, minimum)))
    for clue in puzzle['constraints']:
        kind = clue['type']; cells = [cell_index(c) for c in clue['cells']]; vs = [xs[i] for i in cells]
        if kind in ('killer', 'nonrepeat', 'diagonal', 'renban', 'nabner'):
            solver.add(z3.Distinct(*vs))
        if kind == 'killer':
            solver.add(digit_sum(vs) == clue['sum'])
        elif kind == 'thermo':
            solver.add(*[z3.ULT(a, b) for a, b in zip(vs, vs[1:])])
        elif kind in ('odd', 'even'):
            solver.add(*[z3.URem(v, 2) == (1 if kind == 'odd' else 0) for v in vs])
        elif kind == 'renban':
            solver.add(*[z3.Or(z3.And(z3.UGE(a, b), z3.ULT(a-b, len(vs))),
                                  z3.And(z3.UGE(b, a), z3.ULT(b-a, len(vs))))
                         for i, a in enumerate(vs) for b in vs[i+1:]])
        elif kind == 'nabner':
            solver.add(*[gap(a, b, 2) for i, a in enumerate(vs) for b in vs[i+1:]])
        elif kind == 'whisper':
            solver.add(*[gap(a, b, clue.get('difference', 5)) for a, b in zip(vs, vs[1:])])
        elif kind == 'arrow':
            solver.add(digit_sum(vs) == digit_sum([xs[cell_index(clue['bulb'])]]))
        elif kind == 'xv':
            solver.add(digit_sum(vs) == clue['sum'])
        elif kind in ('kropki-white', 'kropki-black'):
            a, b = [z3.ZeroExt(4, v) for v in vs]
            solver.add(z3.Or(a == b+1, b == a+1) if kind == 'kropki-white' else z3.Or(a == 2*b, b == 2*a))
        elif kind == 'palindrome':
            solver.add(*[a == b for a, b in zip(vs[:len(vs)//2], reversed(vs))])
        elif kind == 'between':
            solver.add(z3.Or(z3.And(*[z3.And(z3.ULT(vs[0], v), z3.ULT(v, vs[-1])) for v in vs[1:-1]]),
                             z3.And(*[z3.And(z3.ULT(vs[-1], v), z3.ULT(v, vs[0])) for v in vs[1:-1]])))
        elif kind in ('entropic', 'modular'):
            groups = [category(v) if kind == 'entropic' else z3.URem(v, 3) for v in vs]
            solver.add(*[z3.Distinct(*groups[i:i+3]) for i in range(len(vs)-2)])
        elif kind == 'region-sum':
            totals = [digit_sum(xs[i] for i in group) for group in _segments(cells)]
            solver.add(*[total == totals[0] for total in totals[1:]])
        elif kind == 'zipper':
            middle = len(vs)//2
            solver.add(*[digit_sum([a, b]) == digit_sum([vs[middle]])
                         for a, b in zip(vs[:middle], reversed(vs))])
        elif kind == 'quadruple':
            for digit, count in Counter(clue['digits']).items():
                solver.add(z3.PbGe([(v == digit, 1) for v in vs], count))
        elif kind not in ('nonrepeat', 'diagonal'):
            raise InvalidPuzzle('Independent backend has no encoding for ' + kind)
    return solver, xs


def model_digits(solver, variables):
    """Private construction witness; caller must have established sat."""
    model = solver.model()
    return [model.eval(v, model_completion=True).as_long() for v in variables]


def solution_rows(values):
    return [''.join(map(str, values[i:i+9])) for i in range(0, 81, 9)]


def _check(solver, deadline):
    remaining = deadline-time.monotonic()
    if remaining <= 0:
        return None
    solver.set(timeout=max(1, math.ceil(remaining*1000)))
    return solver.check()


def _base_report(puzzle, seconds):
    return {'schemaVersion': 1, 'inputHash': input_hash(puzzle), 'engineVersion': VERSION,
            'solver': 'Z3 ' + _z3().get_version_string(), 'budgetSeconds': seconds,
            'scope': 'Independent canonical encoding and whole-grid blocking; no human difficulty or prose verification.'}


def _finish(report, start, first, second, witnesses, include_solutions, *, invalid_witness=False):
    z3 = _z3()
    status = ('invalid-witness' if invalid_witness else 'unique' if second == z3.unsat else
              'multiple' if second == z3.sat else 'unsatisfiable' if first == z3.unsat else 'budget-exhausted')
    report.update(status=status, uniquenessProved=status == 'unique', firstCheck=str(first) if first is not None else 'not-run',
                  blockedGridCheck=str(second) if second is not None else None,
                  solutionCountFound=len(witnesses), elapsedSeconds=time.monotonic()-start)
    if include_solutions:
        report['solutions'] = [solution_rows(w) for w in witnesses]
    return report


def verify(puzzle, *, seconds=10, seed=0, include_solutions=False):
    """Solve and exclude that entire grid within one total time budget.

    Returns unique/multiple/unsatisfiable/budget-exhausted. A witness found before
    an unfinished blocking check does not establish uniqueness. No answer grids
    are returned unless include_solutions=True is explicitly requested.
    """
    _validate(puzzle); seconds = _budget(seconds); start = time.monotonic()
    report = _base_report(puzzle, seconds); witnesses = []; first = second = None
    if seconds:
        solver, xs = build_solver(puzzle, seed=seed, seconds=seconds)
        first = _check(solver, start+seconds)
        if first == _z3().sat:
            witnesses.append(model_digits(solver, xs))
            solver.add(_z3().Or(*[x != value for x, value in zip(xs, witnesses[0])]))
            second = _check(solver, start+seconds)
            if second == _z3().sat:
                witnesses.append(model_digits(solver, xs))
        if first == _z3().unknown or second == _z3().unknown:
            report['reasonUnknown'] = solver.reason_unknown()
    return _finish(report, start, first, second, witnesses, include_solutions)


def blocked_solution_check(puzzle, solution, *, seconds=10, seed=0, include_solutions=False):
    """Validate an explicit private witness, then block all 81 of its digits.

    An invalid witness cannot prove uniqueness of an impossible puzzle. The
    supplied-witness check and alternative check share one total budget.
    """
    _validate(puzzle); seconds = _budget(seconds); start = time.monotonic()
    if isinstance(solution, list) and len(solution) == 9 and all(isinstance(s, str) and len(s) == 9 and all(c in '123456789' for c in s) for s in solution):
        solution = [int(c) for c in ''.join(solution)]
    if not isinstance(solution, list) or len(solution) != 81 or any(type(v) is not int or not 1 <= v <= 9 for v in solution):
        raise ValueError('Witness must contain 81 digits 1–9 or nine complete row strings')
    report = _base_report(puzzle, seconds); witnesses = []; first = second = None
    if seconds:
        solver, xs = build_solver(puzzle, seed=seed, seconds=seconds)
        solver.push(); solver.add(*[x == v for x, v in zip(xs, solution)])
        first = _check(solver, start+seconds); solver.pop()
        if first == _z3().unsat:
            return _finish(report, start, first, None, [], include_solutions, invalid_witness=True)
        if first == _z3().sat:
            witnesses.append(list(solution)); solver.add(_z3().Or(*[x != v for x, v in zip(xs, solution)]))
            second = _check(solver, start+seconds)
            if second == _z3().sat:
                witnesses.append(model_digits(solver, xs))
        if first == _z3().unknown or second == _z3().unknown:
            report['reasonUnknown'] = solver.reason_unknown()
    report['witnessValidated'] = first == _z3().sat
    return _finish(report, start, first, second, witnesses, include_solutions)

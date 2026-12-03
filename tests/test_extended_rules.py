"""Independent arithmetic/support oracles for the extended clue types."""
import collections
import copy
import itertools
import random
import unittest
from unittest.mock import patch

from lab import _vendor_verifier as V
from lab.agent_board import _rule_violations, new_session, progress
from lab.engine import InvalidPuzzle, Model, SUPPORTED, VERSION, analyze, validate


SOLUTION = [''.join(str((r*3+r//3+c)%9+1) for c in range(9)) for r in range(9)]
DIAGONAL_SOLUTION = ['123546978', '456879312', '789213645', '234657189',
                     '567981423', '891324756', '345768291', '678192534', '912435867']
MAIN = [f'r{i}c{i}' for i in range(1, 10)]
ANTI = [f'r{i}c{10-i}' for i in range(1, 10)]
REENTRY = ['r3c2', 'r3c3', 'r4c3', 'r4c2', 'r3c1']
QUAD = ['r3c3', 'r3c4', 'r4c3', 'r4c4']


def puzzle(clue, grid=None):
    return {'schemaVersion': 1, 'id': 'extended-test', 'title': 'Extended rules test',
            'author': 'Test suite', 'kind': 'exercise', 'rules': ['Normal sudoku plus typed rules.'],
            'grid': grid if grid is not None else ['.........']*9, 'constraints': [clue]}


def clue(kind, cells, **extra):
    return {'id': 'feature', 'type': kind, 'cells': cells, **extra}


def independent_predicate(feature, digits):
    """Use only the published definition, not production helpers or predicates."""
    kind = feature['type']
    if kind == 'xv':
        return sum(digits) == feature['sum']
    if kind == 'quadruple':
        actual, required = collections.Counter(digits), collections.Counter(feature['digits'])
        return all(actual[d] >= count for d, count in required.items())
    if kind in ('diagonal', 'nonrepeat'):
        return len(digits) == len(set(digits))
    if kind == 'between':
        return all(min(digits[0], digits[-1]) < d < max(digits[0], digits[-1]) for d in digits[1:-1])
    if kind == 'entropic':
        return all({(d-1)//3 for d in digits[i:i+3]} == {0, 1, 2} for i in range(len(digits)-2))
    if kind == 'region-sum':
        totals, previous = [], None
        for cell, value in zip(feature['cells'], digits):
            box = ((int(cell[1])-1)//3, (int(cell[3])-1)//3)
            if box != previous:
                totals.append(0)
            totals[-1] += value
            previous = box
        return len(set(totals)) == 1
    raise AssertionError(kind)


def oracle_supports(feature, domains):
    supported = [set() for _ in domains]
    for values in itertools.product(*domains):
        if independent_predicate(feature, values):
            for found, value in zip(supported, values):
                found.add(value)
    return tuple(sum(1 << value for value in found) for found in supported)


class ExtendedRuleTests(unittest.TestCase):
    def compiled(self, feature):
        source = puzzle(feature)
        self.assertTrue(validate(source)['ok'], validate(source)['errors'])
        rules = Model(source).constraints[27:]
        self.assertEqual(len(rules), 1)
        return rules[0]

    def supports(self, feature, options):
        rule = self.compiled(feature)
        domains = [V.ALL]*81
        for cell, values in zip(feature['cells'], options):
            domains[V.cell(cell)] = sum(1 << d for d in values)
        return tuple(rule.supports(domains))

    def direct_bad(self, feature, values):
        return any(item['id'] == feature['id'] for item in _rule_violations(puzzle(feature), values))

    def test_version_and_all_twenty_canonical_families(self):
        self.assertEqual(VERSION, 'workshop-csp-4')
        self.assertEqual(len(SUPPORTED), 20)
        for kind in ('xv', 'quadruple', 'diagonal', 'between', 'entropic', 'region-sum', 'nonrepeat'):
            self.assertIn(kind, SUPPORTED)

    def test_exact_supports_against_exhaustive_small_domain_oracles(self):
        rng = random.Random(170616)
        features = [
            clue('xv', ['r1c1', 'r1c2'], sum=5),
            clue('xv', ['r1c1', 'r2c1'], sum=10),
            clue('quadruple', QUAD, digits=[2, 2, 7]),
            clue('quadruple', QUAD, digits=[1, 4, 6, 9]),
            clue('between', ['r1c1', 'r2c2', 'r3c3', 'r4c4', 'r5c5']),
            clue('entropic', ['r1c1', 'r2c2', 'r3c3', 'r4c4', 'r5c5', 'r6c6']),
            clue('region-sum', ['r2c2', 'r3c3', 'r4c4', 'r5c5']),
            clue('region-sum', REENTRY),
        ]
        for feature in features:
            for trial in range(100):
                options = [rng.sample(range(1, 10), rng.randint(1, 3)) for _ in feature['cells']]
                if trial == 0:
                    options[0] = []  # A zero domain must annihilate every support.
                with self.subTest(kind=feature['type'], trial=trial, cells=feature['cells']):
                    self.assertEqual(self.supports(feature, options), oracle_supports(feature, options))

    def test_between_endpoints_are_unordered_and_every_interior_is_strict(self):
        feature = clue('between', ['r1c1', 'r2c2', 'r3c3', 'r4c4'])
        for digits, valid in [([1, 3, 3, 7], True), ([7, 3, 3, 1], True),
                              ([2, 2, 5, 8], False), ([2, 4, 9, 8], False), ([5, 3, 3, 5], False)]:
            values = [0]*81
            for cell, d in zip(feature['cells'], digits):
                values[V.cell(cell)] = d
            self.assertEqual(self.compiled(feature).valid(values), valid)
        self.assertEqual(self.supports(feature, [[1, 7], [2, 4, 9], [3, 5], [2, 6]]),
                         oracle_supports(feature, [[1, 7], [2, 4, 9], [3, 5], [2, 6]]))

    def test_entropic_categories_repeat_but_digits_need_not_be_distinct(self):
        feature = clue('entropic', ['r1c1', 'r2c2', 'r3c3', 'r4c4'])
        self.assertEqual(self.supports(feature, [[1], [4], [7], [1, 2, 4]]),
                         (1 << 1, 1 << 4, 1 << 7, (1 << 1) | (1 << 2)))
        self.assertEqual(self.supports(feature, [[1], [2], [7], [1]]), (0, 0, 0, 0))
        self.assertEqual(self.supports(feature, [[1], list(range(1, 10)), list(range(1, 10)), [4]]), (0, 0, 0, 0))

    def test_region_reentry_is_a_new_segment_not_an_aggregate_by_box(self):
        feature = clue('region-sum', REENTRY)
        # Segment totals are 4,4,4; the repeated box would aggregate to 8.
        self.assertEqual(self.supports(feature, [[1], [3], [1], [3], [4]]),
                         tuple(1 << d for d in [1, 3, 1, 3, 4]))
        # Box aggregates both equal 7, but the actual segment totals are 3,7,4.
        self.assertEqual(self.supports(feature, [[1], [2], [3], [4], [4]]), (0,)*5)
        self.assertFalse(self.direct_bad(feature, dict(zip(REENTRY, [1, 3, 1, 3, 4]))))
        self.assertTrue(self.direct_bad(feature, dict(zip(REENTRY, [1, 2, 3, 4, 4]))))

    def test_quadruple_multiplicity_and_no_extra_distinctness(self):
        feature = clue('quadruple', QUAD, digits=[1, 1, 3])
        self.assertEqual(self.supports(feature, [[1], [2], [3], [1]]), tuple(1 << d for d in [1, 2, 3, 1]))
        self.assertEqual(self.supports(feature, [[1], [2], [3], [4]]), (0,)*4)
        self.assertFalse(self.direct_bad(feature, {QUAD[0]: 1, QUAD[1]: 2}))
        self.assertTrue(self.direct_bad(feature, {QUAD[0]: 1, QUAD[1]: 2, QUAD[2]: 4}))
        # This 2x2 crosses both box borders, so opposite corners can repeat.
        self.assertEqual(_rule_violations(puzzle(feature), dict(zip(QUAD, [1, 2, 3, 1]))), [])

    def test_absent_xv_markers_add_no_negative_rule(self):
        feature = clue('xv', ['r1c2', 'r1c3'], sum=5)
        report = analyze(puzzle(feature, SOLUTION))
        self.assertEqual(report['status'], 'unique')
        self.assertEqual(report['solution'], SOLUTION)
        # This unmarked orthogonal edge also sums to five and remains legal.
        self.assertEqual(int(SOLUTION[0][0])+int(SOLUTION[1][0]), 5)
        self.assertEqual(_rule_violations(puzzle(feature), {
            f'r{r+1}c{c+1}': int(SOLUTION[r][c]) for r in range(9) for c in range(9)}), [])

    def test_diagonal_adds_real_peers_and_completes_a_grid(self):
        feature = clue('diagonal', MAIN)
        for ordered in (MAIN, MAIN[::-1], ANTI, ANTI[::-1]):
            self.assertTrue(validate(puzzle(clue('diagonal', ordered)))['ok'])
        grid = DIAGONAL_SOLUTION.copy()
        grid[0] = '.'+grid[0][1:]
        report = analyze(puzzle(feature, grid))
        self.assertEqual(report['status'], 'unique')
        self.assertEqual(report['solution'], DIAGONAL_SOLUTION)
        self.assertEqual(analyze(puzzle(feature, SOLUTION))['status'], 'unsatisfiable')
        self.assertIn(V.cell('r5c5'), Model(puzzle(feature)).peers[V.cell('r1c1')])
        with patch('lab.engine.analyze', side_effect=AssertionError('Board must not consult solver')):
            self.assertTrue(progress(new_session(puzzle(feature, DIAGONAL_SOLUTION), 'diagonal'))['validComplete'])
            self.assertFalse(progress(new_session(puzzle(feature, SOLUTION), 'bad-diagonal'))['validComplete'])

    def test_nonrepeat_is_unsummed_distinctness_and_keeps_killer_contract(self):
        feature = clue('nonrepeat', ['r1c1', 'r4c4', 'r7c7'])
        self.assertTrue(validate(puzzle(feature))['ok'])
        self.assertIn(V.cell('r4c4'), Model(puzzle(feature)).peers[V.cell('r1c1')])
        self.assertFalse(self.direct_bad(feature, {'r1c1': 2, 'r4c4': 4}))
        self.assertTrue(self.direct_bad(feature, {'r1c1': 2, 'r4c4': 2}))
        self.assertFalse(validate(puzzle({**feature, 'sum': 12}))['ok'])
        self.assertFalse(validate(puzzle({**feature, 'type': 'killer'}))['ok'])
        self.assertEqual(analyze(puzzle(feature, SOLUTION))['status'], 'unique')

    def test_partial_impossibilities_are_proved_without_full_search(self):
        cases = [
            (clue('xv', ['r1c1', 'r1c2'], sum=5), {'r1c1': 8}),
            (clue('quadruple', QUAD, digits=[1, 1]), dict(zip(QUAD[:3], [2, 3, 4]))),
            (clue('diagonal', MAIN), {'r1c1': 6, 'r5c5': 6}),
            (clue('nonrepeat', ['r1c1', 'r4c4']), {'r1c1': 6, 'r4c4': 6}),
            (clue('between', ['r1c1', 'r2c2', 'r3c3']), {'r2c2': 1}),
            (clue('entropic', ['r1c1', 'r2c2', 'r3c3']), {'r1c1': 1, 'r2c2': 3}),
            (clue('region-sum', ['r2c2', 'r3c3', 'r4c4']), {'r2c2': 8, 'r3c3': 9}),
        ]
        for feature, values in cases:
            with self.subTest(kind=feature['type']):
                grid = [['.']*9 for _ in range(9)]
                for cell, digit in values.items():
                    grid[int(cell[1])-1][int(cell[3])-1] = str(digit)
                self.assertTrue(self.direct_bad(feature, values))
                report = analyze(puzzle(feature, [''.join(row) for row in grid]))
                self.assertEqual(report['status'], 'unsatisfiable')
                self.assertEqual(report['statistics']['branches'], 0)

    def test_every_new_family_integrates_with_solver_and_complete_board(self):
        features = [
            clue('xv', ['r1c2', 'r1c3'], sum=5),
            clue('quadruple', QUAD, digits=[9, 1, 4, 5]),
            clue('diagonal', MAIN),
            clue('nonrepeat', ['r1c1', 'r4c4', 'r7c7']),
            clue('between', ['r1c1', 'r1c2', 'r1c3']),
            clue('entropic', ['r1c1', 'r2c2', 'r3c3']),
            clue('region-sum', ['r3c1', 'r4c2', 'r4c3']),
        ]
        for feature in features:
            with self.subTest(kind=feature['type']):
                solution = DIAGONAL_SOLUTION if feature['type'] == 'diagonal' else SOLUTION
                grid = solution.copy()
                grid[0] = '.'+grid[0][1:]
                report = analyze(puzzle(feature, grid))
                self.assertEqual(report['status'], 'unique')
                self.assertEqual(report['solution'], solution)
                with patch('lab.engine.analyze', side_effect=AssertionError('No search from board')):
                    session = new_session(puzzle(feature, solution), 'complete-'+feature['type'])
                    self.assertTrue(progress(session)['validComplete'])

    def test_direct_checks_match_independent_complete_rules_and_accept_valid_prefixes(self):
        rng = random.Random(173)
        cases = [
            (clue('xv', ['r1c1', 'r1c2'], sum=10), [3, 7]),
            (clue('quadruple', QUAD, digits=[1, 1, 3]), [1, 2, 3, 1]),
            (clue('diagonal', MAIN), list(range(1, 10))),
            (clue('nonrepeat', ['r1c1', 'r4c4', 'r7c7']), [3, 5, 8]),
            (clue('between', ['r1c1', 'r2c2', 'r3c3', 'r4c4']), [8, 6, 4, 2]),
            (clue('entropic', ['r1c1', 'r2c2', 'r3c3', 'r4c4']), [2, 9, 6, 1]),
            (clue('region-sum', REENTRY), [1, 3, 1, 3, 4]),
        ]
        for feature, good in cases:
            for subset in range(1 << len(good)):
                partial = {c: d for i, (c, d) in enumerate(zip(feature['cells'], good)) if subset & (1 << i)}
                self.assertFalse(self.direct_bad(feature, partial), (feature, partial))
            for _ in range(80):
                digits = [rng.randint(1, 9) for _ in feature['cells']]
                values = dict(zip(feature['cells'], digits))
                self.assertEqual(self.direct_bad(feature, values), not independent_predicate(feature, digits))

    def test_long_lines_remain_bounded_without_enumerating_digit_tuples(self):
        snake = [f'r{r}c{c}' for r in range(1, 10) for c in (range(1, 10) if r % 2 else range(9, 0, -1))]
        for kind in ('between', 'entropic', 'region-sum'):
            feature = clue(kind, snake)
            supported = self.supports(feature, [list(range(1, 10))]*81)
            self.assertEqual(len(supported), 81)
            self.assertTrue(all(supported))
        for kind in ('diagonal', 'nonrepeat'):
            feature = clue(kind, MAIN)
            options = [[1, 2], [1, 2]] + [list(range(3, 10))]*7
            actual = self.supports(feature, options)
            self.assertTrue(all(actual))
            self.assertEqual(actual[:2], ((1 << 1) | (1 << 2),)*2)

    def test_invalid_extended_rules_fail_closed(self):
        features = [
            clue('xv', ['r1c1', 'r1c2']), clue('xv', ['r1c1', 'r1c2'], sum=True),
            clue('xv', ['r1c1', 'r1c2'], sum=7), clue('xv', ['r1c1', 'r2c2'], sum=5),
            clue('xv', ['r1c1', 'r1c2'], sum=5, negative=True),
            clue('quadruple', QUAD), clue('quadruple', QUAD, digits=[]),
            clue('quadruple', QUAD, digits=[1, 2, 3, 4, 5]), clue('quadruple', QUAD, digits=[True]),
            clue('quadruple', QUAD, digits=[0]), clue('quadruple', QUAD, digits=[10]),
            clue('quadruple', QUAD, digits='1234'), clue('quadruple', QUAD[:3], digits=[1]),
            clue('quadruple', ['r1c1', 'r1c3', 'r3c1', 'r3c3'], digits=[1]),
            clue('diagonal', MAIN[:-1]), clue('diagonal', MAIN[:2]+MAIN[3:4]+MAIN[2:3]+MAIN[4:]),
            clue('between', ['r1c1', 'r1c2']), clue('between', ['r1c1', 'r1c3', 'r2c3']),
            clue('entropic', ['r1c1', 'r1c2']), clue('entropic', ['r1c1', 'r2c2', 'r1c1']),
            clue('region-sum', ['r1c1', 'r1c2', 'r2c2']),
            clue('region-sum', ['r1c1', 'r4c4']), clue('region-sum', REENTRY, sum=8),
            clue('nonrepeat', []), clue('nonrepeat', MAIN+['r1c2']), clue('nonrepeat', MAIN, sum=45),
        ]
        for feature in features:
            with self.subTest(feature=feature):
                self.assertFalse(validate(puzzle(feature))['ok'])
                with self.assertRaises(InvalidPuzzle):
                    analyze(puzzle(feature))
        valid = [clue('xv', ['r1c1', 'r1c2'], sum=5), clue('quadruple', QUAD, digits=[1, 1]),
                 clue('diagonal', MAIN), clue('between', MAIN), clue('entropic', MAIN),
                 clue('region-sum', MAIN), clue('nonrepeat', ['r1c1'])]
        for feature in valid:
            self.assertTrue(validate(puzzle(feature))['ok'])
            bad = copy.deepcopy(feature)
            bad['colourMeansEven'] = True
            self.assertFalse(validate(puzzle(bad))['ok'])


if __name__ == '__main__':
    unittest.main()

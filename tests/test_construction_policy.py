"""A unique grid or an old exception cannot waive the current zero-given standard."""
from copy import deepcopy
import unittest

from lab.construction_policy import POLICY, assess_standard, declare_standard, require_standard


class ConstructionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.puzzle = {'id': 'policy-test', 'grid': ['.........'] * 9,
                       'constraints': [], 'design': {}}

    def test_given_exception_never_waives_standard(self):
        self.puzzle['grid'][0] = '1........'
        self.puzzle['design'] = {'givenException': {'reason': 'Looks cleaner'},
                                'compositionContract': {'budgetExceptions': {'givenDigits': {'limit': 2}}}}
        with self.assertRaisesRegex(ValueError, 'all 1 given'):
            require_standard(self.puzzle)
        old = deepcopy(self.puzzle)
        declared = declare_standard(self.puzzle)
        self.assertEqual(self.puzzle, old)
        self.assertEqual(declared['grid'], old['grid'])
        self.assertNotIn('givenException', declared['design'])
        with self.assertRaises(ValueError):
            require_standard(declared)

    def test_actual_empty_grid_passes_without_forbidding_variant_numbers(self):
        self.puzzle['grid'][0] = '000000000'
        self.puzzle['constraints'] = [
            {'id': 'cage', 'type': 'killer', 'cells': ['r1c1', 'r1c2'], 'sum': 10},
            {'id': 'button', 'type': 'quadruple', 'cells': ['r2c2', 'r2c3', 'r3c2', 'r3c3'], 'digits': [2, 5]}]
        result = require_standard(self.puzzle)
        self.assertEqual((result['givenDigits'], result['cageTotals'], result['quadrupleDigits']), (0, 1, 2))

    def test_direct_numeric_substitute_does_not_evade_gate(self):
        self.puzzle['constraints'] = [{'id': 'hidden-given', 'type': 'killer', 'cells': ['r1c1'], 'sum': 6}]
        with self.assertRaisesRegex(ValueError, 'printed given'):
            require_standard(self.puzzle)

    def test_unknown_or_weakened_policy_fails_closed(self):
        for policy in [{'id': 'zero-givens-v1', 'maximumGivens': 2}, {'id': 'new-version'},
                       {'id': 'zero-givens-v1', 'maximumGivens': False}, None]:
            self.puzzle['design']['constructionPolicy'] = policy
            self.assertFalse(assess_standard(self.puzzle)['passes'])

    def test_malformed_grid_cannot_appear_digit_free(self):
        for grid in [None, [], ['.........'] * 8, ['xxxxxxxxx'] * 9]:
            self.puzzle['grid'] = grid
            with self.assertRaises(ValueError):
                assess_standard(self.puzzle)

if __name__ == '__main__':
    unittest.main()

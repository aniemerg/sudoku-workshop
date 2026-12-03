"""Construction preflight: structural traps, budget and CLI contract."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from lab import preflight
from tests.test_agent_board import SOLUTION

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'preflight.py'


def puzzle(grid=None, constraints=(), design=None):
    value = {'schemaVersion': 1, 'id': 'preflight-test', 'title': 'Preflight test', 'author': 'test',
             'kind': 'exercise', 'rules': ['Normal Sudoku rules apply.'],
             'grid': grid or ['.........'] * 9, 'constraints': list(constraints)}
    if design:
        value['design'] = design
    return value


def near_complete():
    grid = list(SOLUTION)
    grid[0] = '.' + grid[0][1:]
    return grid


class PreflightTests(unittest.TestCase):
    def test_closed_palindrome_ring_is_flagged_without_solving(self):
        ring = {'id': 'ring', 'type': 'palindrome',
                'cells': ['r2c2', 'r2c3', 'r2c4', 'r3c4', 'r4c4', 'r4c3', 'r4c2', 'r3c2']}
        report = preflight.assess(puzzle(constraints=[ring]), solve=False)
        self.assertFalse(report['ok'])
        self.assertIn('palindrome-house-conflict', {item['code'] for item in report['errors']})

    def test_region_sum_single_cells_in_one_house_are_flagged(self):
        # One cell on each side of a box seam: both segments are single cells in
        # the same row, so the equal-segment rule forces two different digits equal.
        ring = {'id': 'hoop', 'type': 'region-sum', 'cells': ['r1c3', 'r1c4']}
        report = preflight.assess(puzzle(constraints=[ring]), solve=False)
        self.assertFalse(report['ok'])
        self.assertIn('region-sum-single-conflict', {item['code'] for item in report['errors']})

    def test_overlong_renban_and_thermo_are_errors(self):
        line = [f'r1c{column}' for column in range(1, 10)] + ['r2c9']
        for kind in ('renban', 'thermo'):
            for solve in (False, True):
                with self.subTest(kind=kind, solve=solve), patch.object(preflight.engine, 'analyze') as analyze:
                    report = preflight.assess(puzzle(constraints=[{'id': 'r', 'type': kind, 'cells': line}]),
                                              solve=solve)
                    self.assertFalse(report['ok'])
                    self.assertIn(kind + '-too-long', {item['code'] for item in report['errors']})
                    self.assertIsNone(report['solving'])
                    analyze.assert_not_called()

    def test_malformed_models_return_validation_errors_without_unsafe_analysis(self):
        malformed_cell = puzzle(constraints=[{'id': 'p', 'type': 'palindrome', 'cells': ['r1c1', 'bogus']}])
        malformed_constraint = puzzle(constraints=[None])
        malformed_grid = puzzle()
        malformed_grid['grid'] = None
        for value in (None, [], malformed_cell, malformed_constraint, malformed_grid):
            for solve in (False, True):
                with self.subTest(value=value, solve=solve), \
                        patch.object(preflight.engine, 'analyze') as analyze, \
                        patch.object(preflight, 'assess_composition') as composition, \
                        patch.object(preflight, 'assess_standard') as policy:
                    report = preflight.assess(value, solve=solve)
                    self.assertFalse(report['ok'])
                    self.assertFalse(report['validation']['ok'])
                    self.assertIn('invalid-model', {item['code'] for item in report['errors']})
                    self.assertIsNone(report['solving'])
                    analyze.assert_not_called()
                    composition.assert_not_called()
                    policy.assert_not_called()

    def test_missing_sum_under_cage_contract_is_an_error(self):
        contract = {'cages': {'requireSums': True}}
        value = puzzle(constraints=[{'id': 'c', 'type': 'nonrepeat', 'cells': ['r1c1', 'r1c2']}],
                       design={'compositionContract': contract})
        report = preflight.assess(value, solve=False)
        self.assertIn('cage-design', {item['code'] for item in report['errors']})

    def test_contract_keys_outside_the_contract_are_warned_about(self):
        exception = {'cageLabels': {'limit': 9, 'reason': 'Nine parcels are the whole picture.'}}
        misplaced = preflight.assess(puzzle(design={'budgetExceptions': exception}), solve=False)
        codes = [item['code'] for item in misplaced['warnings']]
        self.assertIn('misplaced-contract-key', codes)
        self.assertIn('design.compositionContract.budgetExceptions',
                      next(item['message'] for item in misplaced['warnings'] if item['code'] == 'misplaced-contract-key'))
        placed = preflight.assess(puzzle(design={'compositionContract': {'budgetExceptions': exception}}), solve=False)
        self.assertNotIn('misplaced-contract-key', [item['code'] for item in placed['warnings']])
        self.assertEqual(placed['composition']['limits']['cageLabels'], 9)

    def test_complete_unique_model_passes_and_reports_status(self):
        report = preflight.assess(puzzle(grid=near_complete()), seconds=10)
        self.assertTrue(report['ok'], report)
        self.assertEqual(report['solving']['status'], 'unique')
        self.assertTrue(report['solving']['uniquenessProved'])

    def test_cli_json_and_exit_code(self):
        with tempfile.TemporaryDirectory() as directory:
            good = Path(directory) / 'good.json'
            bad = Path(directory) / 'bad.json'
            good.write_text(json.dumps(puzzle(grid=near_complete())))
            bad.write_text(json.dumps(puzzle(constraints=[{
                'id': 'ring', 'type': 'palindrome',
                'cells': ['r2c2', 'r2c3', 'r2c4', 'r3c4', 'r4c4', 'r4c3', 'r4c2', 'r3c2']}])))
            result = subprocess.run([sys.executable, str(SCRIPT), str(good), str(bad),
                                     '--no-solve', '--json'], text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            document = json.loads(result.stdout)
            self.assertFalse(document['ok'])
            statuses = {Path(item['file']).name: item['ok'] for item in document['results']}
            self.assertEqual(statuses, {'good.json': True, 'bad.json': False})

    def test_cli_continues_after_invalid_models_with_and_without_solving(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            invalid = [
                puzzle(constraints=[{'id': 'long', 'type': 'renban',
                                     'cells': [f'r1c{c}' for c in range(1, 10)] + ['r2c9']}]),
                puzzle(constraints=[{'id': 'bad-cell', 'type': 'palindrome', 'cells': ['r1c1', 'bogus']}]),
                [],
            ]
            paths = []
            for index, value in enumerate(invalid + [puzzle(grid=near_complete())]):
                path = directory / f'{index}.json'
                path.write_text(json.dumps(value))
                paths.append(str(path))
            for flags in ([], ['--no-solve']):
                with self.subTest(flags=flags):
                    result = subprocess.run([sys.executable, str(SCRIPT), *paths, *flags, '--json'],
                                            text=True, capture_output=True)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stderr, '')
                    document = json.loads(result.stdout)
                    self.assertFalse(document['ok'])
                    self.assertEqual([r['ok'] for r in document['results']], [False, False, False, True])
                    self.assertTrue(all(r['solving'] is None for r in document['results'][:3]))
                    if not flags:
                        self.assertEqual(document['results'][-1]['solving']['status'], 'unique')


if __name__ == '__main__':
    unittest.main()

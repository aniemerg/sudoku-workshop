"""Cached uniqueness can initialize a fresh blind run without another search."""
import hashlib
import importlib.util
import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_agent_board import SOLUTION

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('play_steps_reuse_test', ROOT / 'playtest/play_steps.py')
play_steps = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(play_steps)


class PlayStepsReuseProofTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.design = self.root / 'puzzle.json'
        self.cache = self.root / 'tracker/proofs.json'
        self.cache.parent.mkdir()
        self.source = self.root / 'old-run'
        self.source.mkdir()
        self.source_state = self.source / 'state.json'
        grid = list(SOLUTION)
        grid[0] = '.' + grid[0][1:]
        self.puzzle = {'schemaVersion': 1, 'id': 'current-edition', 'title': 'Reuse test',
                       'author': 'Tests', 'kind': 'exercise', 'rules': ['Normal Sudoku. r1c1 is odd.'],
                       'grid': grid, 'constraints': [{'id': 'odd-start', 'type': 'odd', 'cells': ['r1c1']}]}
        self.solution = {f'r{r+1}c{c+1}': int(digit) for r, row in enumerate(SOLUTION)
                         for c, digit in enumerate(row)}
        # Deliberately incompatible origin metadata: only its witness is reusable.
        self.source_record = {'puzzleId': 'unrelated-old-edition', 'full': {'constraints': 'irrelevant'},
                              'solution': self.solution, 'board': self.solution,
                              'public': {'spoiler': 'OLD SPOILER HISTORY'},
                              'tester': 'old tester', 'steps': [{'reason': 'OLD SPOILER HISTORY'}],
                              'log': [{'kind': 'reveal', 'reason': 'OLD SPOILER HISTORY'}],
                              'marks': {'centre': {'r1c1': [1]}}, 'fills': 8, 'wrong': 3, 'reveals': 4,
                              'final': {'difficulty': 9}, 'review': {'final': {'readiness': 'ready'}}}
        self.write_puzzle()
        self.write_source()
        self.write_proof()
        root_patch = patch.object(play_steps, 'ROOT', self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)

    def write_puzzle(self):
        self.design.write_text(json.dumps(self.puzzle))

    def write_source(self):
        self.source_state.write_text(json.dumps(self.source_record))

    def write_proof(self, **changes):
        self.proof = {'sha': hashlib.sha256(self.design.read_bytes()).hexdigest(),
                      'status': 'unique', 'exhausted': True, 'seconds': 100, **changes}
        self.cache.write_text(json.dumps({self.puzzle['id']: self.proof}))

    def initialize(self, *options, run_name='run'):
        run = self.root / run_name
        with patch.object(play_steps.base, 'solve', side_effect=AssertionError('Must reuse, not solve')) as solve, \
                redirect_stdout(StringIO()):
            play_steps.main(['init', str(run), str(self.design), '--reuse-solution-run', str(self.source), *options])
        solve.assert_not_called()
        return json.loads((run / 'state.json').read_text())

    def test_cached_proof_reuses_only_witness_and_records_provenance(self):
        original_source = self.source_state.read_bytes()
        state = self.initialize('fresh tester')
        self.assertEqual(state['solution'], self.solution)
        self.assertEqual(state['tester'], 'fresh tester')
        self.assertEqual(state['puzzleId'], self.puzzle['id'])
        self.assertEqual(state['full'], self.puzzle)
        self.assertEqual(state['public'], {key: self.puzzle[key] for key in play_steps.base.PUBLIC})
        self.assertEqual(state['board'], play_steps.base.board_of(self.puzzle))
        self.assertEqual(state['givens'], 80)
        self.assertEqual(state['steps'], [])
        self.assertEqual(state['marks'], play_steps.blank_marks())
        self.assertEqual((state['fills'], state['wrong'], state['reveals'], state['idleTurns']), (0, 0, 0, 0))
        self.assertEqual([item['kind'] for item in state['log']], ['init'])
        self.assertNotIn('review', state)
        self.assertNotIn('final', state)
        self.assertNotIn('OLD SPOILER HISTORY', json.dumps(state))
        provenance = state['solutionProvenance']
        self.assertEqual(provenance['proof'], self.proof)
        self.assertEqual(provenance['proofCache'], str(self.cache.resolve()))
        self.assertEqual(provenance['sourceState'], str(self.source_state.resolve()))
        self.assertEqual(provenance['sourceStateSha256'], hashlib.sha256(original_source).hexdigest())
        self.assertEqual(self.source_state.read_bytes(), original_source)

    def test_initial_tester_input_is_identical_to_default_init(self):
        reused = self.initialize()
        default_run = self.root / 'default-run'
        with patch.object(play_steps.base, 'solve', return_value=self.solution) as solve, redirect_stdout(StringIO()):
            play_steps.main(['init', str(default_run), str(self.design)])
        solve.assert_called_once_with(self.puzzle)
        default = json.loads((default_run / 'state.json').read_text())
        self.assertNotIn('solutionProvenance', default)
        self.assertIsNone(reused['tester'])
        outputs = []
        for state in (reused, default):
            output = StringIO()
            with redirect_stdout(output):
                play_steps.show(state)
            outputs.append(output.getvalue())
        self.assertEqual(outputs[0], outputs[1])
        self.assertNotIn('old-run', outputs[0])

    def test_value_flags_do_not_become_tester_and_preserve_options(self):
        state = self.initialize('--idle-limit', '4', '--no-marks', 'fresh tester')
        self.assertEqual(state['tester'], 'fresh tester')
        self.assertEqual(state['idleLimit'], 4)
        self.assertEqual(state['hintMode'], 'route')
        self.assertEqual(state['harness'], 'play_steps-1')
        self.assertNotIn('marks', state)
        flags, tester, idle, source = play_steps.init_options(['--idle-limit', '3', '--reuse-solution-run', 'source'])
        self.assertEqual((flags, tester, idle, source), ([], None, 3, 'source'))
        for args in (['--reuse-solution-run'], ['--reuse-solution-run', '--no-marks']):
            with self.subTest(args=args), self.assertRaisesRegex(SystemExit, '--reuse-solution-run needs a value'):
                play_steps.init_options(args)

    def test_given_coordinates_use_initial_public_grid_not_progress_or_solution(self):
        state = self.initialize()
        state['public']['grid'] = ['.........', '.......1.', '.........', '.........',
                                   '........6', '.........', '.........', '.........', '.........']
        state['board'] = {'r2c8': 1, 'r5c9': 6, 'r1c1': 5}
        output = StringIO()
        with redirect_stdout(output):
            play_steps.show(state)
        givens = output.getvalue().split('PRINTED GIVENS', 1)[1].split('\nBOARD', 1)[0]
        self.assertIn('r2c8=1', givens)
        self.assertIn('r5c9=6', givens)
        self.assertNotIn('r1c1=', givens)
        state['public']['grid'] = ['.........'] * 9
        output = StringIO()
        with redirect_stdout(output):
            play_steps.show(state)
        givens = output.getvalue().split('PRINTED GIVENS', 1)[1].split('\nBOARD', 1)[0]
        self.assertIn('(none)', givens)
        self.assertNotIn('r2c8=', givens)

    def test_missing_or_malformed_proof_cache_refuses(self):
        for contents in (None, '{}', '[]', '{bad json'):
            with self.subTest(contents=contents):
                if contents is None:
                    self.cache.unlink()
                else:
                    self.cache.write_text(contents)
                with self.assertRaisesRegex(SystemExit, 'Cannot reuse solution'):
                    self.initialize()
                self.assertFalse((self.root / 'run').exists())

    def test_stale_proof_refuses_even_after_only_file_formatting_changes(self):
        self.design.write_text(self.design.read_text() + '\n')
        with self.assertRaisesRegex(SystemExit, 'exact current puzzle file SHA256'):
            self.initialize()

    def test_nonunique_unfinished_or_nonboolean_proofs_refuse(self):
        for changes in ({'status': 'multiple'}, {'status': 'budget-exhausted'}, {'status': 'unknown'},
                        {'status': 'unsatisfiable'}, {'status': None}, {'exhausted': False},
                        {'exhausted': None}, {'exhausted': 1}):
            with self.subTest(changes=changes):
                self.write_proof(**changes)
                with self.assertRaisesRegex(SystemExit, 'unique, exhausted=true proof'):
                    self.initialize()
        self.proof.pop('exhausted')
        self.cache.write_text(json.dumps({self.puzzle['id']: self.proof}))
        with self.assertRaisesRegex(SystemExit, 'unique, exhausted=true proof'):
            self.initialize()

    def test_incomplete_extra_misnamed_or_noninteger_witness_refuses(self):
        bad = [None, list(self.solution.values()), {key: value for key, value in self.solution.items() if key != 'r1c1'},
               {**self.solution, 'r0c1': 1}, {('r0c1' if key == 'r1c1' else key): value for key, value in self.solution.items()}]
        bad.extend({**self.solution, 'r1c1': value} for value in (True, 1.0, '1', 0, 10))
        for witness in bad:
            with self.subTest(witness_type=type(witness).__name__, digit=witness.get('r1c1') if isinstance(witness, dict) else None):
                self.source_record['solution'] = witness
                self.write_source()
                with self.assertRaisesRegex(SystemExit, 'exactly 81 cells with integer digits'):
                    self.initialize()

    def test_witness_checks_sudoku_givens_and_current_typed_constraints(self):
        cases = [('sudoku', {**self.solution, 'r1c1': 3}, 'Row 1'),
                 ('given', {cell: {2: 3, 3: 2}.get(digit, digit) for cell, digit in self.solution.items()}, 'Given changed'),
                 ('typed constraint', self.solution, 'marked cell is even')]
        for case, witness, message in cases:
            with self.subTest(case=case):
                if case == 'typed constraint':
                    self.puzzle['constraints'][0]['type'] = 'even'
                    self.write_puzzle()
                    self.write_proof()
                self.source_record['solution'] = witness
                self.write_source()
                with self.assertRaisesRegex(SystemExit, message):
                    self.initialize()

    def test_current_puzzle_validation_still_rejects_unsupported_semantics(self):
        self.puzzle['constraints'][0]['type'] = 'not-a-supported-rule'
        self.write_puzzle()
        self.write_proof()
        with self.assertRaisesRegex(SystemExit, 'invalid current puzzle'):
            self.initialize()


if __name__ == '__main__':
    unittest.main()

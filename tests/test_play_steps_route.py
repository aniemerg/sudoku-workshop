"""Route-mode harness contract, exercised through the real CLI."""
import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.test_agent_board import SOLUTION

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'playtest' / 'play_steps.py'


class PlayStepsRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name) / 'run'
        self.design = Path(self.temp.name) / 'puzzle.json'
        grid = list(SOLUTION)
        grid[0] = '.' + grid[0][1:]
        self.design.write_text(json.dumps({
            'schemaVersion': 1, 'id': 'route-test', 'title': 'Route harness test', 'author': 'test',
            'kind': 'exercise', 'rules': ['Normal Sudoku rules apply: each row, column and 3×3 box contains 1–9 once each.'],
            'grid': grid, 'constraints': []}))

    def cli(self, *args, stdin=None, check=True):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.run), *args],
                              input=json.dumps(stdin) if stdin is not None else None,
                              text=True, capture_output=True, check=check)

    def init(self, *flags):
        return subprocess.run([sys.executable, str(SCRIPT), 'init', str(self.run), str(self.design), 'tester', *flags],
                              text=True, capture_output=True, check=True)

    def state(self):
        return json.loads((self.run / 'state.json').read_text())

    def digit(self, cell):
        return int(SOLUTION[int(cell[1]) - 1][int(cell[3]) - 1])

    def final_review(self, **overrides):
        return {'difficulty': 4, 'difficultyReasons': 'Controlled fixture for editorial workflow checks.',
                'techniques': 'ordinary singles', 'readiness': 'ready',
                'readinessReasons': 'All necessary reasoning has been checked in this fixture.', **overrides}

    def place_last(self, reason='The r1c1 placement is forced by the only missing digit in its row.'):
        self.cli('step', stdin={'cells': {'r1c1': self.digit('r1c1')}, 'reason': reason})

    def test_route_mode_is_default_and_needs_one_reason(self):
        self.init()
        state = self.state()
        self.assertEqual(state['hintMode'], 'route')
        self.assertEqual(state['idleLimit'], 2)
        guide = self.cli('guide').stdout
        self.assertIn('SOLVER GUIDE', guide)
        self.assertIn('EDITOR GUIDE', self.cli('editor-guide').stdout)
        cell, digit = 'r1c1', self.digit('r1c1')
        result = self.cli('step', stdin={'cells': {cell: digit},
                                         'reason': f'{cell}={digit} is forced by the ordinary row, column and box constraints.'})
        self.assertIn(f'{cell}={digit}', result.stdout)
        record = self.state()['steps'][0]
        self.assertEqual(record['reason'].startswith(cell), True)
        self.assertNotIn('where', record)

    def test_idle_stop_blocks_a_third_marks_only_turn(self):
        self.init()
        mark = {'centre': {'r1c1': [1, 2]}, 'reason': 'A pencil mark recorded only to exercise the idle counter.'}
        self.cli('step', stdin=mark)
        self.cli('step', stdin=mark)
        blocked = self.cli('step', stdin=mark, check=False)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn('without a new digit', blocked.stderr + blocked.stdout)
        allowed = self.cli('step', stdin={**mark, 'hypothesis': 'Checking the r2c2 pair against the modular line.'})
        self.assertIn('accepted', allowed.stdout)

    def test_finish_and_review_do_not_require_hint_rungs(self):
        self.init()
        cell, digit = 'r1c1', self.digit('r1c1')
        self.cli('step', stdin={'cells': {cell: digit},
                                'reason': f'{cell}={digit} is forced by the ordinary row, column and box constraints.'})
        self.cli('finish', stdin={'difficulty': 5, 'difficultyReasons': 'Harness contract test, not a real assessment.',
                                  'tedium': 2, 'enjoyment': 3,
                                  'hardestPoint': 'No real hardest point; this is a harness test.',
                                  'unusedOrConfusing': ''})
        self.cli('review-step', stdin={'n': 1, 'verdict': 'sound'})
        self.cli('review-finish', stdin={'difficulty': 5, 'difficultyReasons': 'Harness test only, not a real review.',
                                         'techniques': 'ordinary placement', 'readiness': 'needs-work',
                                         'readinessReasons': 'Harness test only; the route is not a real attempt.'})
        self.assertTrue((self.run / 'route.md').exists())
        self.assertTrue((self.run / 'final-route.md').exists())

    def test_final_route_uses_correction_without_rewriting_original(self):
        self.init()
        original = 'Original mistaken argument for r1c1, retained only as the solver history.'
        corrected = 'Corrected argument: r1c1 is the only missing digit in row 1, so its value is forced.'
        self.place_last(original)
        before = self.state()
        self.cli('review-step', stdin={'n': 1, 'verdict': 'wrong',
                                      'issue': 'The original argument did not supply a deduction.', 'reason': corrected})
        self.cli('review-finish', stdin=self.final_review())
        final = (self.run / 'final-route.md').read_text()
        self.assertIn(corrected, final)
        self.assertNotIn(original, final)
        self.assertEqual(self.state()['steps'], before['steps'])
        self.assertEqual(self.state()['log'], before['log'])

    def test_variant_propagation_does_not_exempt_unreviewed_step(self):
        puzzle = json.loads(self.design.read_text())
        puzzle['grid'] = [''.join('.' if d in '12' else d for d in row) for row in SOLUTION]
        puzzle['constraints'] = [{'id': 'even-twos', 'type': 'even', 'cells': [f'r{r+1}c{c+1}' for r, row in enumerate(SOLUTION)
                                                            for c, d in enumerate(row) if d == '2']}]
        self.design.write_text(json.dumps(puzzle))
        self.init()
        cells = [(f'r{r+1}c{c+1}', int(d)) for r, row in enumerate(SOLUTION) for c, d in enumerate(row) if d in '12']
        for offset in range(0, len(cells), 4):
            placements = dict(cells[offset:offset+4])
            self.cli('step', stdin={'cells': placements, 'reason': 'The even constraints distinguish the missing ones and twos in '
                                   + ', '.join(placements) + ' for this controlled test.'})
        state = self.state()
        self.assertEqual(len(state['board']), 81)
        self.assertTrue(all(state['steps'][0]['propagationForced'].values()))
        for step in state['steps'][1:]:
            self.cli('review-step', stdin={'n': step['n'], 'verdict': 'sound'})
        blocked = self.cli('review-finish', stdin=self.final_review(), check=False)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn('Necessary steps not yet reviewed: [1]', blocked.stderr)
        self.assertNotIn('final', self.state()['review'])
        self.cli('review-step', stdin={'n': 1, 'verdict': 'sound'})
        self.cli('review-finish', stdin=self.final_review())

    def test_classic_single_cleanup_is_verified_and_named(self):
        self.init()
        original = 'Unreviewed placeholder explanation for r1c1, not a checked proof.'
        self.place_last(original)
        self.cli('review-finish', stdin=self.final_review())
        state = self.state()
        self.assertEqual(state['review']['final']['mechanicalSteps'], [1])
        self.assertEqual(state['review']['steps'], {})
        final = (self.run / 'final-route.md').read_text()
        self.assertIn('independently checked by the harness', final)
        self.assertIn('row, column and box constraints', final)
        self.assertNotIn(original, final)

    def test_marks_only_steps_still_require_review(self):
        self.init()
        self.cli('step', stdin={'centre': {'r1c1': [self.digit('r1c1')]},
                                'reason': 'The only absent digit in row 1 is pencilled into r1c1.'})
        self.cli('fill', f'r1c1={self.digit("r1c1")}')
        blocked = self.cli('review-finish', stdin=self.final_review(), check=False)
        self.assertIn('Necessary steps not yet reviewed: [1]', blocked.stderr)

    def test_gap_and_wrong_need_correction_even_for_cleanup(self):
        self.init()
        self.place_last()
        for verdict in ('gap', 'wrong'):
            with self.subTest(verdict=verdict):
                self.cli('review-step', stdin={'n': 1, 'verdict': verdict,
                                               'issue': 'This controlled review has no accepted replacement argument yet.'})
                self.cli('review-finish', stdin=self.final_review(readiness='needs-work'))
                blocked = self.cli('review-finish', stdin=self.final_review(), check=False)
                self.assertNotEqual(blocked.returncode, 0)
                self.assertIn('lack corrected arguments: [1]', blocked.stderr)
                self.assertEqual(self.state()['review']['final']['readiness'], 'needs-work')
        self.cli('review-step', stdin={'n': 1, 'verdict': 'gap', 'issue': 'The earlier explanation omitted the row argument.',
                                      'reason': 'The row 1 digits leave only one possibility for r1c1, which establishes its value.'})
        self.cli('review-finish', stdin=self.final_review())

    def test_documented_reveal_reason_works_and_unproved_blocks_ready(self):
        self.init()
        self.cli('reveal', stdin={'stuck': 'Controlled fixture for the reveal-review protocol.',
                                 'tried': 'This fixture deliberately requests assistance to test the public interface.'})
        reason = 'No complete proof for r1c1 has been supplied in this controlled intermediate review.'
        self.cli('review-reveal', stdin={'cell': 'r1c1', 'verdict': 'unproved', 'reason': reason})
        self.cli('review-finish', stdin=self.final_review(readiness='needs-work'))
        self.assertIn(reason, (self.run / 'final-route.md').read_text())
        blocked = self.cli('review-finish', stdin=self.final_review(), check=False)
        self.assertIn('revealed digits are unproved', blocked.stderr)
        proof = 'The only digit absent from row 1 must occupy r1c1, proving the revealed placement.'
        self.cli('review-reveal', stdin={'cell': 'r1c1', 'verdict': 'proved', 'reason': proof})
        self.cli('review-finish', stdin=self.final_review())
        self.assertIn(proof, (self.run / 'final-route.md').read_text())
        self.assertEqual(self.state()['reveals'], 1)

    def test_replacement_reason_must_explain_placed_cells(self):
        self.init()
        self.place_last()
        bad = self.cli('review-step', stdin={'n': 1, 'verdict': 'wrong',
                                            'issue': 'The original explanation lacked a needed justification.',
                                            'reason': 'This long sentence still never names the actual cell being placed.'}, check=False)
        self.assertIn('missing r1c1', bad.stderr)
        self.assertNotIn('review', self.state())

    def test_hint_packet_uses_corrected_and_legacy_arguments_and_reveal_reason(self):
        from scripts import hints as book_hints
        self.init()
        self.place_last()
        state = self.state()
        corrected = 'Corrected packet argument explicitly establishes r1c1 from its row constraints.'
        legacy = {'n': 2, 'cells': {'r2c2': 1}, 'where': 'A legacy place to look with enough explanatory detail.',
                  'idea': 'A legacy idea retained from the checked solver record.',
                  'deduction': 'The original legacy argument explicitly establishes r2c2 from its constraints.'}
        reveal_proof = 'A route-mode reveal proof that establishes r3c3 using the earlier facts.'
        state['review'] = {'steps': {'1': {'verdict': 'gap', 'reason': corrected}, '2': {'verdict': 'sound'}},
                           'reveals': {'r3c3': {'verdict': 'proved', 'reason': reveal_proof}}}
        events = [('step', state['steps'][0], {}), ('step', legacy, {}),
                  ('reveal', {'cell': 'r3c3', 'digit': 2}, {})]
        output = StringIO()
        with patch.object(book_hints, 'load', return_value=({}, state)), \
                patch.object(book_hints.ps, 'replay', return_value=iter(events)), \
                patch.object(book_hints, 'OUT', Path(self.temp.name)), redirect_stdout(output):
            book_hints.packet('route-test')
        self.assertIn(corrected, output.getvalue())
        self.assertIn(legacy['deduction'], output.getvalue())
        self.assertIn(reveal_proof, output.getvalue())

if __name__ == '__main__':
    unittest.main()

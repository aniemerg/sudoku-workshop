"""Check explicit placement coverage at the hint writer's entry point."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import hints as book_hints


class HintPlacementTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / 'designs').mkdir()
        (root / 'designs/fixture.json').write_text('{}')
        out = root / 'hints'
        self.hints_file = out / 'fixture.json'
        self.claims = [{'cell': cell, 'value': value}
                       for cell, value in {'r1c4': 2, 'r1c5': 5, 'r1c6': 8}.items()]
        state = {'full': {'title': 'Fixture'},
                 'solution': {'r1c3': 7, 'r1c4': 2, 'r1c5': 5, 'r1c6': 8, 'r8c3': 3}}
        for name, value in (('ROOT', root), ('OUT', out), ('load', lambda _: ({'reviewedRun': 'test'}, state))):
            patcher = patch.object(book_hints, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_hints(self, first_line, claims=None):
        filler = ('Use the known digits in the row and check which cells are still open before applying ordinary Sudoku.')
        payload = {'items': [first_line + ' ' + filler,
                             'The explicit placements are r1c4=2, r1c5=5 and r1c6=8. ' + filler,
                             filler, filler, filler], 'claims': self.claims if claims is None else claims}
        with patch('sys.stdin', StringIO(json.dumps(payload))), redirect_stdout(StringIO()):
            book_hints.write('fixture')

    def test_compound_equations_do_not_require_a_value_claim(self):
        for equation in ('r8c1+r8c2+r8c3=9', 'r8c1 +\t r8c2 + r8c3 = 9',
                         '12-r8c3=9', '12 - r8c3 = 9', 'r8c3 = 9 - r8c2'):
            with self.subTest(equation=equation):
                self.write_hints(f'Consider the equation {equation}.')
                saved = json.loads(self.hints_file.read_text())
                self.assertEqual(saved['placedDigits'], 3)
                self.assertEqual(saved['claims'], self.claims)

    def test_compound_equation_does_not_hide_a_standalone_placement(self):
        for placement in ('r1c3=7', 'r1c3 = 7'):
            with self.subTest(placement=placement):
                with self.assertRaisesRegex(SystemExit, r'hints place r1c3 but'):
                    self.write_hints(f'Compare r8c1+r8c2+r8c3=9. Then place {placement}.')
                self.assertFalse(self.hints_file.exists())

    def test_a_false_declared_value_still_fails(self):
        claims = self.claims + [{'cell': 'r1c3', 'value': 6}]
        with self.assertRaisesRegex(SystemExit, r'FALSE CLAIMS at r1c3'):
            self.write_hints('Place r1c3=6.', claims)
        self.assertFalse(self.hints_file.exists())

    def test_whitespace_only_or_padded_short_review_cannot_approve_hints(self):
        self.write_hints('Start by inspecting the missing digits in the first row.')
        before = self.hints_file.read_bytes()
        for note in (' ' * 10, '\n\t' * 10, '   short   '):
            with self.subTest(note=repr(note)):
                notes = ['Checked the listed deductions against the initial board.'] * 5
                notes[2] = note
                payload = {'verdict': 'sound', 'hintNotes': notes}
                with patch('sys.stdin', StringIO(json.dumps(payload))), \
                     self.assertRaisesRegex(SystemExit, 'five strings'):
                    book_hints.review('fixture')
                self.assertEqual(self.hints_file.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()

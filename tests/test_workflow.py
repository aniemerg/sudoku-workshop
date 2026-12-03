"""The whole pipeline, driven through the command-line tools in a scratch copy.

No model is involved: the recorded Sundial solve is replayed step by step as if a
solver were entering it, then reviewed, counted, hinted and hint-reviewed. This
checks that every tool hands its evidence to the next and that the tracker reads
it. It says nothing about whether a model can solve the puzzle.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'atelier-easy-sundial'


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        ignore = shutil.ignore_patterns('__pycache__')
        for name in ('lab', 'scripts', 'designs', 'hints', 'playtest'):
            shutil.copytree(ROOT / name, cls.root / name, ignore=ignore)
        (cls.root / 'tracker').mkdir()
        for name in ('render-checks.json', 'set-aside.json'):
            shutil.copy(ROOT / 'tracker' / name, cls.root / 'tracker' / name)

    def cli(self, *args, stdin=None, check=True):
        result = subprocess.run([sys.executable, *map(str, args)], cwd=self.root, text=True, capture_output=True,
                                input=None if stdin is None else json.dumps(stdin))
        if check and result.returncode:
            self.fail(f"{' '.join(map(str, args))}\n{result.stdout}\n{result.stderr}")
        return result

    def tracker(self):
        return {row['id']: row for row in json.loads((self.root / 'tracker/play-ready.json').read_text())['puzzles']}

    def test_1_example_evidence_is_complete_and_current(self):
        self.cli('scripts/play_ready.py', '--verify', '10', '--seconds', '30')
        rows = self.tracker()
        self.assertEqual(sorted(pid for pid, row in rows.items() if row['playReady']),
                         ['atelier-compass-rose', 'atelier-easy-copper-vine-upper-bud', 'atelier-easy-sundial',
                          'path-garden-amber-snail', 'path-garden-pebble-brook'])
        self.assertEqual(rows['atelier-easy-copper-vine']['status'], 'superseded')
        self.assertEqual(rows['atelier-easy-copper-vine']['lifecycle']['nextActions'], [])
        for pid, row in rows.items():
            if row['playReady']:
                self.assertLessEqual(row['longestSupposition'], 5, pid)
                self.assertEqual(row['givens'], 0, pid)
        self.assertIn('| [Sundial]', (self.root / 'tracker/play-ready.md').read_text())

    def test_2_a_new_puzzle_goes_from_design_file_to_play_ready(self):
        pid, run = 'workflow-fixture', 'playtest/runs/workflow-fixture-solve'
        design = json.loads((self.root / 'designs' / f'{SOURCE}.json').read_text())
        design.update(id=pid, title='Workflow fixture')
        (self.root / 'designs' / f'{pid}.json').write_text(json.dumps(design, indent=2) + '\n')
        recorded = json.loads((ROOT / 'playtest/runs' / f'{SOURCE}-solve' / 'state.json').read_text())
        play = 'playtest/play_steps.py'

        def stage():
            self.cli('scripts/play_ready.py')
            row = self.tracker()[pid]
            return row, [item['action'] for item in row['lifecycle']['nextActions']]

        self.assertEqual(stage()[1], ['verify-uniqueness'])
        self.cli('scripts/preflight.py', f'designs/{pid}.json', '--seconds', '20')
        self.cli('scripts/play_ready.py', '--verify', '1', '--seconds', '30')
        self.assertEqual(stage()[1], ['record-solve'])

        # Blind solve: the operator starts the run, the solver enters steps and plain fills.
        self.cli(play, 'init', run, f'designs/{pid}.json', 'replayed-fixture')
        self.assertIn('SOLVER GUIDE', self.cli(play, run, 'guide').stdout)
        shown = self.cli(play, run, 'show').stdout
        self.assertIn('RULES', shown)
        self.assertNotIn('solution', shown.lower())
        wrong = self.cli(play, run, 'step', stdin={'cells': {'r5c5': 9}, 'reason': 'A deliberately wrong claim that r5c5 is 9 to exercise rejection.'}, check=False)
        self.assertIn('REJECTED', wrong.stdout + wrong.stderr)
        steps = {step['n']: step for step in recorded['steps']}
        for event in recorded['log']:
            if event['kind'] == 'step':
                step = steps[event['n']]
                self.cli(play, run, 'step', stdin={'cells': step['cells'], 'reason': step['reason']})
            elif event['kind'] == 'fill':
                self.cli(play, run, 'fill', *[f'{cell}={digit}' for cell, digit in event['cells'].items()])
        self.cli(play, run, 'finish', stdin={key: recorded['assessment'][key] for key in
                                             ('difficulty', 'difficultyReasons', 'tedium', 'enjoyment', 'hardestPoint', 'unusedOrConfusing')})
        row, next_actions = stage()
        self.assertEqual((row['req']['solve'], next_actions), ('yes', ['review-route']))
        self.assertEqual(json.loads((self.root / run / 'state.json').read_text())['wrong'], 1)

        # Edit: a verdict per step, the closing assessment, then the supposition count.
        self.assertIn('EDITOR GUIDE', self.cli(play, run, 'editor-guide').stdout)
        listing = self.cli(play, run, 'route', '--compact').stdout
        self.assertIn('STEP 1', listing)
        for n in sorted(steps):
            self.cli(play, run, 'review-step', stdin={'n': n, 'verdict': 'sound'})
        final = recorded['review']['final']
        finished = self.cli(play, run, 'review-finish', stdin={**{key: final[key] for key in
                                                                  ('difficulty', 'difficultyReasons', 'techniques', 'readiness', 'readinessReasons')},
                                                               'reviewer': 'replayed-fixture'}).stdout
        self.assertIn('reviewer: replayed-fixture', finished)
        self.assertIn('steps accepted as plain singles without a verdict', finished)
        self.assertTrue((self.root / run / 'final-route.md').exists())
        row, next_actions = stage()
        self.assertEqual((row['req']['clean'], next_actions), ('todo', ['review-route']))   # no count recorded yet
        counted = self.cli('scripts/chain_count.py', 'record', run, json.dumps({'by': 'replayed-fixture', 'steps': []})).stdout
        self.assertIn('no suppositions', counted)
        self.assertIn('PASSES', counted)
        row, next_actions = stage()
        self.assertEqual((row['req']['clean'], row['difficulty'], next_actions), ('yes', final['difficulty'], ['write-hints']))

        # Hints: the author's packet, a rejected false claim, the checked write, then the review.
        hints = json.loads((ROOT / 'hints' / f'{SOURCE}.json').read_text())
        self.assertIn('OPENING OF THE RECORDED SOLVE', self.cli('scripts/hints.py', 'packet', pid).stdout)
        false = [{**claim, 'value': claim['value'] % 9 + 1} if n == 0 else claim for n, claim in enumerate(hints['claims'])]
        rejected = self.cli('scripts/hints.py', 'write', pid, stdin={'items': hints['items'], 'claims': false}, check=False)
        self.assertIn('FALSE CLAIMS', rejected.stderr)
        self.assertFalse((self.root / 'hints' / f'{pid}.json').exists())
        self.cli('scripts/hints.py', 'write', pid, stdin={'items': hints['items'], 'claims': hints['claims'], 'author': 'replayed-fixture'})
        row, next_actions = stage()
        self.assertEqual((row['req']['hints'], next_actions), ('draft', ['review-or-repair-hints']))
        packet = self.cli('scripts/hints.py', 'review-packet', pid).stdout
        self.assertIn('THE FIVE OPENING HINTS TO CHECK', packet)
        self.assertNotIn('OPENING OF THE RECORDED SOLVE', packet)   # the reviewer never sees the route
        reviewed = self.cli('scripts/hints.py', 'review', pid, stdin={'verdict': 'sound', 'hintNotes': hints['review']['hintNotes'], 'reviewer': 'replayed-fixture'}).stdout
        self.assertIn('sound, by replayed-fixture, with 5 notes', reviewed)
        self.cli('scripts/chain_count.py', 'record-hints', pid, json.dumps({'by': 'replayed-fixture', 'steps': []}))
        row, next_actions = stage()
        self.assertTrue(row['playReady'], row)
        self.assertEqual((row['status'], next_actions), ('play ready', []))

        # Editing the design afterwards makes its proof and hints stale; nothing stays ticked by accident.
        design['title'] = 'Workflow fixture, retitled'
        (self.root / 'designs' / f'{pid}.json').write_text(json.dumps(design, indent=2) + '\n')
        row, _ = stage()
        self.assertEqual((row['playReady'], row['req']['unique'], row['req']['hints'], row['req']['solve']), (False, 'todo', 'draft', 'yes'))

        # Setting aside holds work and reopening restores it.
        self.cli('scripts/play_ready.py', '--set-aside', pid, '--outcome', 'parked', '--reason', 'Fixture parked to test the record.')
        self.assertEqual(self.tracker()[pid]['status'], 'parked')
        self.cli('scripts/play_ready.py', '--reopen', pid)
        self.assertNotEqual(self.tracker()[pid]['status'], 'parked')


if __name__ == '__main__':
    unittest.main()

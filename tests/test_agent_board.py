"""The agent gets board affordances and replay, never an answer oracle."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lab.agent_board import apply_action, freeze, inspect, new_session, snapshot

SOLUTION = [''.join(str((r*3+r//3+c)%9+1) for c in range(9)) for r in range(9)]


def puzzle():
    return {'schemaVersion': 1, 'id': 'board-test', 'title': 'Board test', 'author': 'Tests',
            'kind': 'exercise', 'rules': ['Normal sudoku rules apply.'],
            'grid': ['1........'] + ['.........']*8, 'constraints': [],
            'design': {'intendedOpening': 'Setter information must not reach a blind solver.'},
            'provenance': {'privateConstructionNote': 'Also withheld.'}}


def step(actions):
    return {'type': 'step', 'title': 'Inspect a relationship',
            'observation': 'These are the visible cells I used.', 'rule': 'Normal sudoku.',
            'reasoning': 'This is recorded reasoning, not a certified proof.',
            'conclusion': 'Record the proposed marks.', 'focusCells': ['r1c2', 'r1c3'], 'actions': actions}


class AgentBoardTests(unittest.TestCase):
    def test_public_snapshot_withholds_setter_metadata_and_never_searches(self):
        with patch('lab.engine.analyze', side_effect=AssertionError('No solver access')):
            session = new_session(puzzle(), 'blind-test', {'name': 'Tester', 'kind': 'agent', 'answerAccess': 'withheld'})
            visible = snapshot(session)
            self.assertNotIn('design', visible['puzzle'])
            self.assertNotIn('provenance', visible['puzzle'])
            self.assertNotIn('solution', json.dumps(visible['puzzle']).lower())
            result = inspect(session, {'cell': 'r1c2'})
            self.assertEqual(result['cells'][0]['centerNotes'], [])
            self.assertNotIn('candidates', result['cells'][0])

    def test_givens_are_immutable_and_step_is_atomic(self):
        session = new_session(puzzle(), 'atomic-test')
        original = copy.deepcopy(session)
        with self.assertRaisesRegex(ValueError, 'Given'):
            apply_action(session, step([{'type': 'place', 'cell': 'r1c2', 'digit': 2},
                                       {'type': 'place', 'cell': 'r1c1', 'digit': 1}]))
        self.assertEqual(session, original)
        for action in ({'type':'clear','cells':['r1c1']}, {'type':'notes','cells':['r1c1'],'mode':'center','digits':[2]}):
            with self.assertRaisesRegex(ValueError, 'Given'):
                apply_action(session, action)

    def test_note_color_selection_and_explanation_replay(self):
        session = new_session(puzzle(), 'replay-test')
        action = step([{'type':'notes','cells':['r1c2','r1c3'],'mode':'center','digits':[3,2]},
                       {'type':'color','cells':['r1c2'],'color':'#abcd12'}])
        changed = apply_action(session, action)
        self.assertEqual(changed['state']['centerNotes']['r1c2'], [2,3])
        self.assertEqual(changed['state']['selection'], ['r1c2','r1c3'])
        self.assertEqual(changed['state']['colors']['r1c2'], '#abcd12')
        frozen = freeze(changed)
        self.assertEqual(frozen['steps'][0]['before'], session['state'])
        self.assertEqual(frozen['steps'][0]['after'], changed['state'])
        self.assertEqual(frozen['steps'][0]['reasoning'], action['reasoning'])
        self.assertTrue(frozen['steps'][0]['explanationRecorded'])
        undone = apply_action(changed, {'type':'undo'})
        self.assertEqual(undone['state'], session['state'])
        self.assertEqual(len(undone['events']),2)
        self.assertEqual(freeze(undone)['steps'][-1]['after'], session['state'])

    def test_stale_math_revision_rejected_but_color_and_title_allowed(self):
        p = puzzle(); session = new_session(p, 'revision-test')
        changed = copy.deepcopy(p); changed['grid'][1] = '2........'
        with self.assertRaisesRegex(ValueError,'revision changed'):
            apply_action(session, {'type':'select','cells':['r1c2']}, changed)
        with self.assertRaisesRegex(ValueError,'revision changed'):
            freeze(session, changed)
        changed = copy.deepcopy(p); changed['title'] = 'New caption'
        apply_action(session, {'type':'select','cells':['r1c2']}, changed)

    def test_wrong_moves_are_recorded_as_attempts_not_rejected_by_an_oracle(self):
        session = new_session(puzzle(), 'attempt-test')
        session = apply_action(session, {'type':'place','cell':'r1c2','digit':1})
        shown = snapshot(session)
        self.assertEqual(shown['state']['digits']['r1c2'], 1)
        self.assertTrue(shown['progress']['visibleConflicts'])
        self.assertFalse(shown['progress']['validComplete'])
        finished = apply_action(session, {'type':'finish','summary':'I stopped after noticing a duplicate.'})
        self.assertEqual(finished['status'],'stopped')
        self.assertFalse(freeze(finished)['steps'][0]['explanationRecorded'])

    def test_complete_requires_explicit_entries_and_direct_rules(self):
        p = puzzle()
        p['grid'] = ['.' + SOLUTION[0][1:]] + SOLUTION[1:]
        p['constraints'] = [
            {'id':'odd-test','type':'odd','cells':['r1c1']},
            {'id':'run','type':'renban','cells':['r1c1','r1c2','r1c3']},
            {'id':'cage','type':'killer','sum':6,'cells':['r1c1','r1c2','r1c3']},
            {'id':'heat','type':'thermo','cells':['r1c1','r1c2','r1c3']},
            {'id':'dot','type':'kropki-black','cells':['r1c1','r1c2']},
        ]
        session = new_session(p,'completion-test')
        session = apply_action(session, {'type':'place','cell':'r1c1','digit':1})
        session = apply_action(session, {'type':'finish','summary':'All cells entered and directly checked.'})
        self.assertEqual(session['status'],'complete')
        self.assertTrue(snapshot(session)['progress']['validComplete'])
        with self.assertRaisesRegex(ValueError,'ended'):
            apply_action(session, {'type':'undo'})

    def test_malformed_actions_and_answer_fields_fail_closed(self):
        session = new_session(puzzle(),'reject-test')
        for action in ({'type':'solve'}, {'type':'place','cell':'r0c2','digit':2},
                       {'type':'place','cell':'r1c2','digit':True},
                       {'type':'place','cell':'r1c2','digit':2,'solution':[]},
                       {'type':'color','cells':['r1c2'],'color':'url(secret)'},
                       {'type':'notes','cells':['r1c2'],'mode':'all','digits':[1]},
                       {'type':'select','cells':['r1c2','r1c2']}):
            with self.subTest(action=action), self.assertRaises(ValueError):
                apply_action(session,action)
        p=puzzle(); p['solution']=SOLUTION
        with self.assertRaisesRegex(ValueError,'answer-bearing'):
            new_session(p,'bad-puzzle')
        with self.assertRaises(ValueError):
            new_session(puzzle(),'../../escape')

    def test_inspection_only_shows_requested_house_and_related_clues(self):
        p=puzzle();p['constraints']=[{'id':'odd-a','type':'odd','cells':['r1c2']}]
        session=new_session(p,'inspect-test')
        cells=inspect(session,{'house':'box-1'})['cells']
        self.assertEqual(len(cells),9)
        self.assertEqual(cells[0]['given'],1)
        self.assertEqual(inspect(session,{'clue':'odd-a'})['clue']['type'],'odd')
        with self.assertRaises(ValueError):inspect(session,{'house':'row-10'})


if __name__ == '__main__':
    unittest.main()

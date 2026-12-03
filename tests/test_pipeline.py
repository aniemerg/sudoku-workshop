"""Stage and next-action derivation from the eight requirement states."""
import unittest

from lab.pipeline import REQUIREMENTS, lifecycle, stage_counts


def row(**states):
    req = dict.fromkeys(REQUIREMENTS, 'yes')
    req.update(states)
    return {'id': 'fixture', 'req': req}


def actions(result):
    return [item['action'] for item in result['nextActions']]


class LifecycleTests(unittest.TestCase):
    def test_all_met_is_play_ready_with_nothing_to_do(self):
        result = lifecycle(row())
        self.assertEqual((result['stage'], result['nextActions']), ('play-ready', []))

    def test_each_gap_names_one_action_and_its_skill(self):
        cases = [
            (dict(puzzle='no'), 'construct', ['complete-definition']),
            (dict(unique='todo', solve='todo', clean='todo', difficulty='todo', hints='todo'), 'verify', ['verify-uniqueness']),
            (dict(unique='no', solve='todo', clean='todo', difficulty='todo', hints='todo'), 'refine', ['repair-mathematics']),
            (dict(solve='todo', clean='todo', difficulty='todo', hints='todo'), 'blind-solve', ['record-solve']),
            (dict(clean='todo', difficulty='todo', hints='todo'), 'edit', ['review-route']),
            (dict(clean='no', hints='todo'), 'refine', ['refine-route']),
            (dict(hints='todo'), 'hints', ['write-hints']),
            (dict(hints='draft'), 'hints', ['review-or-repair-hints']),
        ]
        for states, stage, expected in cases:
            with self.subTest(states=states):
                result = lifecycle(row(**states))
                self.assertEqual(result['stage'], stage)
                self.assertEqual(actions(result), expected)
                self.assertTrue(all(item['skill'].startswith('skills/') for item in result['nextActions']))

    def test_later_work_waits_for_its_prerequisites(self):
        # No hint work is requested before there is a reviewed solve to write from.
        result = lifecycle(row(solve='todo', clean='todo', difficulty='todo', hints='todo'))
        self.assertNotIn('write-hints', actions(result))

    def test_renderer_check_can_run_beside_other_work(self):
        result = lifecycle(row(renders='check', solve='todo', clean='todo', difficulty='todo', hints='todo'))
        self.assertEqual(actions(result), ['record-solve', 'check-renderer'])

    def test_set_aside_holds_all_work(self):
        held = row(hints='todo')
        held['setAside'] = {'outcome': 'parked', 'reason': 'Waiting for a better opening.'}
        self.assertEqual(lifecycle(held), {'stage': 'set-aside', 'nextActions': []})

    def test_unknown_requirement_state_is_an_error_not_a_pass(self):
        with self.assertRaises(ValueError):
            lifecycle(row(unique='probably'))
        with self.assertRaises(ValueError):
            lifecycle({'id': 'fixture', 'req': {'puzzle': 'yes'}})

    def test_stage_counts_cover_every_row(self):
        counts = stage_counts([row(), row(hints='todo'), row(puzzle='no')])
        self.assertEqual(sum(counts.values()), 3)
        self.assertEqual((counts['play-ready'], counts['hints'], counts['construct']), (1, 1, 1))


if __name__ == '__main__':
    unittest.main()

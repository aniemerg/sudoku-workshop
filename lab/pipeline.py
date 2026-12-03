"""Derive each puzzle's stage and next actions from its play-ready requirements.

This is a read-only projection, not another approval system. The tracker
(scripts/play_ready.py) checks the evidence; this module only says what work the
evidence still calls for and which skill covers it. Independent actions can
coexist: a renderer check does not wait for a solve. Later work is not requested
before its prerequisites exist.
"""
REQUIREMENTS = ('puzzle', 'unique', 'solution', 'renders', 'solve', 'clean', 'difficulty', 'hints')
REQUIREMENT_STATES = frozenset(('yes', 'no', 'todo', 'check', 'draft'))
STAGES = ('construct', 'verify', 'blind-solve', 'edit', 'refine', 'hints', 'play-ready', 'set-aside')
OUTCOMES = frozenset(('parked', 'dropped', 'superseded'))
SKILLS = {
    'complete-definition': 'skills/1-construct',
    'verify-uniqueness': 'skills/2-verify',
    'repair-mathematics': 'skills/5-refine',
    'record-solve': 'skills/3-blind-solve',
    'review-route': 'skills/4-edit',
    'refine-route': 'skills/5-refine',
    'assess-difficulty': 'skills/4-edit',
    'write-hints': 'skills/6-hints',
    'review-or-repair-hints': 'skills/7-hint-review',
    'check-renderer': 'skills/2-verify',
}


def lifecycle(row):
    """Return {'stage', 'nextActions'} for one tracker row."""
    actions = []

    def action(name, requirement, reason):
        actions.append({'action': name, 'requirement': requirement, 'reason': reason,
                        'skill': SKILLS.get(name)})

    def result(stage):
        return {'stage': stage, 'nextActions': actions}

    if row.get('setAside'):
        return result('set-aside')
    req = row.get('req')
    unknown = [key for key in REQUIREMENTS
               if not isinstance(req, dict) or req.get(key) not in REQUIREMENT_STATES]
    if unknown:
        raise ValueError(f"{row.get('id')}: missing or unknown requirement state for {', '.join(unknown)}")
    if all(req[key] == 'yes' for key in REQUIREMENTS):
        return result('play-ready')
    if req['puzzle'] != 'yes':
        action('complete-definition', 'puzzle', 'Complete the title, plain-sentence rules and typed clues.')
        return result('construct')

    stage = None
    if req['unique'] != 'yes':
        if req['unique'] == 'no':
            action('repair-mathematics', 'unique',
                   'The puzzle has no solution or more than one. Fix the clues before another solve.')
            stage = 'refine'
        else:
            action('verify-uniqueness', 'unique',
                   'Run or finish the uniqueness proof. An unfinished search proves nothing either way.')
            stage = 'verify'
    elif req['solve'] != 'yes':
        action('record-solve', 'solve', 'Record a complete blind solve of this exact edition.')
        stage = 'blind-solve'
    elif req['clean'] != 'yes':
        if req['clean'] == 'no':
            action('refine-route', 'clean',
                   'The reviewed route fails. Find a sound short argument, add a targeted clue, or set the puzzle aside.')
            stage = 'refine'
        else:
            action('review-route', 'clean',
                   'A second agent reviews the recorded solve and counts every supposition.')
            stage = 'edit'
    else:
        if req['difficulty'] != 'yes':
            action('assess-difficulty', 'difficulty', 'Record the editor\'s 1-10 estimate from the reviewed route.')
            stage = 'edit'
        if req['hints'] != 'yes':
            if req['hints'] in ('draft', 'no'):
                action('review-or-repair-hints', 'hints',
                       'Hints exist but are unreviewed, stale or were found unsound.')
            else:
                action('write-hints', 'hints',
                       'Write the five opening hints from the reviewed route, then have them reviewed.')
            stage = stage or 'hints'
    if req['renders'] != 'yes':
        action('check-renderer', 'renders',
               'A rule type in this puzzle has not been looked at in the renderer yet.')
        stage = stage or 'verify'
    return result(stage or 'verify')


def stage_counts(rows):
    counts = dict.fromkeys(STAGES, 0)
    for row in rows:
        counts[lifecycle(row)['stage']] += 1
    return counts

"""Served mock-stack proof of the new effort scale, ratio order and kept board (S620; TECHNICAL 2, 4)."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm, ok  # noqa: E402

SPACE = 's620-effort'
LENS = {'population': 'people-first'}


def retry(preview, name, args):
    for _ in range(10):
        value = call(preview, 'triage', name, args)
        if 'ok' in value:
            return value['ok']
        assert value.get('err') == 'not_granted', (name, value)
        approve(preview, SPACE)
    raise AssertionError((name, value))


def read(preview, board):
    return retry(preview, 'api.get', {'board': board, 'lens': LENS})


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s620-', dir=ROOT.parent) as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = retry(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': '- Low effort\n- High effort\n', 'rater-profile': 'careful',
                'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            for _ in range(10):
                if retry(preview, 'api.continue-import', {'board': board}):
                    break
            view = read(preview, board)
            dims = {row['name']: row['id'] for row in view['dimensions']}
            assert {'importance', 'urgency', 'effort'} <= dims.keys(), dims  # F-RAT-1
            frame = ok(preview, 'rating', 'api.get', {'scale': view['scale']})
            effort = next(row for row in frame['dimensions'] if row['name'] == 'effort')
            assert (effort['direction'], effort['weight']) == ('cost', 1000), effort  # F-RAT-1
            roles = {role['name']: role for role in frame['roles']}
            assert roles['rater-effort']['judge'] is True, roles  # F-RAT-1
            assert roles['rater-importance']['judge'] is False, roles
            assert roles['rater-urgency']['judge'] is False, roles
            low, high = [row['subject'] for row in view['items']]
            # Value with no cost keeps a quadrant, and reports the missing side.
            for name in ['importance', 'urgency']:
                retry(preview, 'api.rate', {'board': board, 'subject': low, 'dimension': dims[name], 'milli': 6000})
            confirm(preview, SPACE)
            pending = next(row for row in read(preview, board)['ratings'] if row['subject'] == low)
            assert pending['quadrant'] == 'do' and pending['score'] is None, pending  # F-RAT-2
            assert 'cost' in pending['missing'], pending  # F-RAT-2
            for subject, cost in [(low, 2000), (high, 8000)]:
                for name, milli in [('importance', 6000), ('urgency', 6000), ('effort', cost)]:
                    retry(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name], 'milli': milli})
            confirm(preview, SPACE)
            scored = read(preview, board)
            by_subject = {row['subject']: row for row in scored['ratings']}
            assert by_subject[low]['score'] == 3.0 and by_subject[low]['cost'] == 2.0, by_subject  # F-RAT-2
            assert by_subject[high]['score'] == .75 and by_subject[high]['cost'] == 8.0, by_subject
            assert all(row['quadrant'] == 'do' for row in by_subject.values()), by_subject
            retry(preview, 'api.bridge', {'board': board, 'lens': LENS})
            confirm(preview, SPACE)
            ordered = read(preview, board)['order']
            assert [row['subject'] for row in ordered[:2]] == [low, high], ordered  # F-RNK-1
            # A person's new effort cell under people-first changes both score and prior order.
            retry(preview, 'api.rate', {'board': board, 'subject': low, 'dimension': dims['effort'], 'milli': 9000})
            confirm(preview, SPACE)
            changed = read(preview, board)
            assert next(row for row in changed['ratings'] if row['subject'] == low)['score'] == 6 / 9, changed  # C-pf-rate
            retry(preview, 'api.bridge', {'board': board, 'lens': LENS})
            confirm(preview, SPACE)
            assert [row['subject'] for row in read(preview, board)['order'][:2]] == [high, low]  # F-RNK-1
            print('regress_S620_effort: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

"""S640: when an item's parts change but its prior rounds to the same number, Ranking keeps the old parts (F-RNK-4, F-OUT-2)."""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(os.environ.get('TRIAGE_DIR', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve, call  # noqa: E402
from regress_S613_judge import approve  # noqa: E402

SPACE = 's640-same-prior'
LENS = {'population': 'people-first'}


def ok(preview, name, args, package='triage'):
    for _ in range(20):
        result = call(preview, package, name, args)
        if 'ok' in result:
            return result['ok']
        if result.get('err') == 'not_granted':
            approve(preview, SPACE)
        elif result.get('err') != 'conflict':
            raise AssertionError((name, result))
        time.sleep(.05)
    raise AssertionError((name, result))


def held(preview, ranking, subject):
    row = next(row for row in ok(preview, 'api.standings', {'ranking': ranking,
        'lens': {'voices': [], 'basis': 'both', 'weights': []}, 'k': 0}, 'ranking') if row['subject'] == subject)
    return row['prior-milli'], re.search(r'own (\d+) \+ unlocks (\d+)', row['prior-source'] or '')


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s640-same-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': '## Repair bridge\n\n## Restore lights\n\n## Clear drains\n', 'rater-profile': None,
                'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            while not ok(preview, 'api.continue-import', {'board': board}):
                pass
            view = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            a, b, c = [row['subject'] for row in view['items']]
            dims = {row['name']: row['id'] for row in view['dimensions']}
            for subject in (a, b, c):
                for name, milli in [('importance', 9000), ('urgency', 9000), ('effort', 1000)]:
                    ok(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name], 'milli': milli})
            ok(preview, 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': b, 'present': True})
            ok(preview, 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': c, 'present': True})
            time.sleep(3)
            before = held(preview, view['ranking'], a)  # value 9 + unlocks 18 over effort 1: 27, prior 964
            ok(preview, 'api.rate', {'board': board, 'subject': b, 'dimension': dims['urgency'], 'milli': 8000})
            time.sleep(3)
            after = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            part = next(row for row in after['ratings'] if row['subject'] == a)
            expected = round(sum(row['own-value'] for row in after['ratings'] if row['subject'] in (b, c)) * 1000)
            milli, parts = held(preview, after['ranking'], a)
            print('before:', before[0], before[1] and before[1].group(0), 'after:', milli, parts and parts.group(0),
                  'overview:', part['own-value'], '+', part['unlocked-value'], 'expected unlocks', expected)
                        assert round(part['unlocked-value'] * 1000) == expected, part  # F-OUT-2: the overview explains them
            print('regress_S640_same_prior_stale_parts: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

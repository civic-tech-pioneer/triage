"""S640: a relation whose restatement Ranking refuses leaves the order stale and nobody is told (TECHNICAL 2, 9)."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve, call  # noqa: E402
from regress_S613_judge import approve  # noqa: E402

SPACE = 's640-refused'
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
        time.sleep(.02)
    raise AssertionError((name, result))


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s640-refused-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': '## Repair bridge\n\n## Restore lights\n', 'rater-profile': None,
                'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            while not ok(preview, 'api.continue-import', {'board': board}):
                pass
            view = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            a, b = [row['subject'] for row in view['items']]
            dims = {row['name']: row['id'] for row in view['dimensions']}
            for subject, value in [(a, 3000), (b, 9000)]:
                for name, milli in [('importance', value), ('urgency', value), ('effort', 3000)]:
                    ok(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name], 'milli': milli})
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            ranking = next(row for row in ok(preview, 'owner.access', {'space': SPACE}, 'attitudes') if row['identity'] == 'local/ranking')
            ok(preview, 'owner.approve', {'space': SPACE, 'identity': 'local/ranking', 'reads': ranking['declared-reads'],
                'writes': [kind for kind in ranking['declared-writes'] if not kind.endswith(('.prior', '.prefer'))]}, 'attitudes')
            refused = call(preview, 'triage', 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': b, 'present': True})
            time.sleep(2)
            after = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            part = next(row for row in after['ratings'] if row['subject'] == a)
            assert part['unlocked-value'] == 9, part  # the overview explains a rise ...
            moved = after['order'][0]['subject'] == a
            print('set-blocker:', refused, 'order:', [row['title'] for row in after['order']], 'test-issue:', after['test-issue'], 'legacy-issue:', after['legacy-issue'])
            told = 'err' in refused or any('Ranking' in (after.get(key) or '') for key in ('test-issue', 'legacy-issue'))
            assert moved or told, (refused, after['order'], after['test-issue'], after['legacy-issue'])  # ... so it happened, or the person is told why not
            print('regress_S640_refused_ranking_unseen: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

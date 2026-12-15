"""S538 outcome 4: two page reads of a freshly imported board both succeed (TECHNICAL 5).

After an import the page refreshes the board and, on the `changed` event, refreshes it again, so
two `get` calls overlap. On main (host 0.1.0) both answer; on 0.2.0 one fails with the host's
`conflict` on ranking's `ranking-index` state.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S345_triage_item_read import call, check_pins, serve

SPACE = 'overlap'
PLAN = ''.join(f'- Item {n}\n' for n in range(25))


def ok(preview, package, name, args):
    result = call(preview, package, name, args)
    assert 'ok' in result, (package, name, result)
    return result['ok']


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s538-get-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': PLAN, 'rater-profile': None,
                    'comparer-profile': None, 'deliberation-roles': []}
            opened = {}
            for _ in range(6):
                opened = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                for row in ok(preview, 'attitudes', 'owner.access', {'space': SPACE}):
                    ok(preview, 'attitudes', 'owner.approve', {'space': SPACE, 'identity': row['identity'],
                       'reads': row['declared-reads'], 'writes': row['declared-writes']})
            assert 'ok' in opened, opened
            board = opened['ok']
            while not ok(preview, 'triage', 'api.continue-import', {'board': board}):
                pass
            get = {'board': board, 'lens': {'population': 'both'}}
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: call(preview, 'triage', 'api.get', get), range(2)))
            assert all('ok' in result for result in results), [r for r in results if 'ok' not in r]
            print('regress_S538_concurrent_get: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

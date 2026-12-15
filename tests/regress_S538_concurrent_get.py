"""S538 provider probe: concurrent direct gets can expose ranking's index conflict (#131).

The page serializes its board reads (regress_S538_refresh_queue.test.tsx). Direct callers can
still overlap until ranking makes its reads state-free; this probe rejects any other failure.
"""
import json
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
            failures = [result for result in results if 'ok' not in result]
            for result in failures:
                error = json.loads(result['err'])['error']
                assert error['code'] == 'conflict' and 'ranking-index' in error['message'], result
            print(f'regress_S538_concurrent_get: ok ({len(failures)} known ranking-index conflicts)')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

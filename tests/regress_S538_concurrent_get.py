"""S552 F-ITM-2: concurrent board reads hold with ranking S544 pinned (TECHNICAL 7).

The page serializes its own reads, but separate pages can still overlap. The pinned
ranking must not return its former ranking-index conflict to either caller.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S345_triage_item_read import call, check_pins, serve
from provider_pins import pins

SPACE = 'overlap'
PLAN = ''.join(f'- Item {n}\n' for n in range(25))


def ok(preview, package, name, args):
    result = call(preview, package, name, args)
    assert 'ok' in result, (package, name, result)
    return result['ok']


def main():
    check_pins()
    assert pins()['ranking'] == '2bada6a0f8038f5007d6230ddd356f19ce56a32e', 'F-ITM-2: ranking S559 pin'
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
            get = {'board': board, 'lens': {'population': 'both'}}
            def continue_import():
                for _ in range(100):
                    result = call(preview, 'triage', 'api.continue-import', {'board': board})
                    if result.get('ok') is True:
                        return
                    if 'err' in result:
                        assert result['err'] == 'conflict', result
                raise AssertionError('concurrent import did not finish')

            def read_during_import():
                for _ in range(30):
                    result = call(preview, 'triage', 'api.get', get)
                    assert 'ok' in result, ('F-ITM-2: read during import', result)

            with ThreadPoolExecutor(max_workers=3) as pool:
                imports = [pool.submit(continue_import) for _ in range(2)]
                read = pool.submit(read_during_import)
                for future in [*imports, read]:
                    future.result()
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: call(preview, 'triage', 'api.get', get), range(2)))
            assert all('ok' in result for result in results), ('F-ITM-2: concurrent board reads', results)
            for _ in range(2):
                result = call(preview, 'triage', 'api.get', get)
                assert 'ok' in result, ('F-ITM-2: later page read needs no reload', result)
                assert len(result['ok']['items']) == 25, ('F-ITM-2: both pages see all items', result)
            print('regress_S538_concurrent_get: ok (two import continuations and concurrent board reads)')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

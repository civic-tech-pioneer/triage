"""S552 F-ITM-2: concurrent board reads hold with CI's ranking main pin (TECHNICAL 7).

The page serializes its own reads, but separate pages can still overlap. The pinned
ranking must not return its former ranking-index conflict to either caller.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S345_triage_item_read import call, check_pins, page_url, serve
from provider_pins import pins

SPACE = 'overlap'
PLAN = ''.join(f'- Item {n}\n' for n in range(25))

TWO_TABS = r"""
const { chromium } = require('playwright');
const url = process.argv[1];
(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_EXECUTABLE || undefined, args: ['--no-sandbox']});
  try {
    const context = await browser.newContext();
    const tabs = await Promise.all([context.newPage(), context.newPage()]);
    await Promise.all(tabs.map(tab => tab.goto(url)));
    await Promise.all(tabs.map(tab => tab.locator('.items article').nth(39).waitFor({timeout: 120000})));
    for (const tab of tabs) {
      await tab.getByRole('alert').filter({hasText: 'busy'}).waitFor({state: 'hidden', timeout: 120000});
      const body = await tab.locator('body').innerText();
      if (body.includes('state key "ranking-index" changed')) throw new Error('persistent ranking-index conflict');
      if (await tab.locator('.items article').count() !== 40) throw new Error('incomplete board in a tab');
    }
    console.log(JSON.stringify({ok: true, tabs: tabs.length}));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


def ok(preview, package, name, args):
    result = call(preview, package, name, args)
    assert 'ok' in result, (package, name, result)
    return result['ok']


def main():
    check_pins()
    assert pins()['ranking'] == '0c5b227e246cb95daeb2b59ffe38519bf7b31299', 'F-ITM-2: ranking scoped-write and direct-state pin'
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
            reloaded = call(preview, 'triage', 'api.reload', {
                'board': board, 'markdown': ''.join(f'- Item {n}\n' for n in range(40))})
            assert 'ok' in reloaded, ('F-ITM-2: start a second import for two tabs', reloaded)
            browser = subprocess.run(['node', '-e', TWO_TABS, page_url(preview, 'triage')],
                                     env=env, text=True, capture_output=True, timeout=180)
            assert browser.returncode == 0, ('F-ITM-2: two tab import', browser.stdout, browser.stderr)
            assert json.loads(browser.stdout.strip().splitlines()[-1]) == {'ok': True, 'tabs': 2}
            print('regress_S538_concurrent_get: ok (concurrent calls, later reads, and two browser tabs)')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

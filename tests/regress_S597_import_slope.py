"""S597: a 30-item page import stays within the stack ceiling after 16 spaces (TECHNICAL 6).

Slow: real provider builds, stored spaces and Chromium's page import are needed to
exercise the changed-event and read costs that a contract fake cannot show.
The watane release is pinned in each workflow install step (factory-ci.yml,
provider-wit.yml, s355-proof.yml); provider commits are pinned in provider-wit.yml,
which scripts/provider_pins.py reads.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S345_triage_item_read import call, check_pins, page_url, serve


PAGE_IMPORT = r"""
const { chromium } = require('playwright');
const fs = require('fs');
const [url, space, source] = JSON.parse(process.argv[1]);
(async () => {
  const installed = chromium.executablePath();
  const executablePath = process.env.CHROMIUM_EXECUTABLE ||
    (fs.existsSync(installed) ? installed : '/usr/bin/chromium');
  const browser = await chromium.launch({executablePath, args: ['--no-sandbox']});
  const page = await browser.newPage();
  try {
    await page.goto(url);
    await page.getByText('Board from').waitFor({timeout: 120000});
    await page.getByLabel('Space').fill(space);
    await page.getByLabel('Source label').fill(source);
    for (const label of ['Proposer explores', 'Judge (Jev) weighs']) {
      await page.getByLabel(label).uncheck();
    }
    const markdown = Array.from({length: 30}, (_, n) => `- Backlog ${n + 1}`).join('\n') + '\n';
    await page.locator('input[type="file"]').setInputFiles({
      name: source, mimeType: 'text/markdown', buffer: Buffer.from(markdown)
    });
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Network.enable');
    const pending = new Map(), calls = [];
    cdp.on('Network.webSocketFrameSent', frame => {
      try {
        const data = JSON.parse(frame.response.payloadData);
        if (data.fn) pending.set(`${frame.requestId}:${data.id}`, {name: data.fn, time: frame.timestamp});
      } catch (_) { /* events need no timing */ }
    });
    cdp.on('Network.webSocketFrameReceived', frame => {
      try {
        const data = JSON.parse(frame.response.payloadData);
        const key = `${frame.requestId}:${data.id}`;
        const started = pending.get(key);
        if (started) {
          calls.push({name: started.name, seconds: frame.timestamp - started.time});
          pending.delete(key);
        }
      } catch (_) { /* events need no timing */ }
    });
    const started = performance.now();
    await page.getByRole('button', {name: 'Open or reload file'}).click();
    await page.waitForFunction(expected => {
      const board = document.querySelector('p strong');
      const items = [...document.querySelectorAll('.items article')];
      return board?.textContent === expected && items.length === 30 &&
        items.some(item => item.textContent?.includes('Backlog 30'));
    }, source, {timeout: 240000});
    console.log(JSON.stringify({ok: true, seconds: (performance.now() - started) / 1000, calls}));
  } catch (error) {
    console.log(JSON.stringify({ok: false, error: String(error), body: await page.locator('body').innerText().catch(() => '')}));
    process.exitCode = 1;
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


def ok(preview, package, name, args):
    result = call(preview, package, name, args)
    assert 'ok' in result, (package, name, args, result)
    return result['ok']


def approve(preview, space):
    for row in ok(preview, 'attitudes', 'owner.access', {'space': space}):
        ok(preview, 'attitudes', 'owner.approve', {'space': space, 'identity': row['identity'],
           'reads': row['declared-reads'], 'writes': row['declared-writes']})


def board(preview, space, source, count):
    markdown = ''.join(f'- Existing {source}/{n}\n' for n in range(count))
    args = {'space': space, 'source': source, 'markdown': markdown,
            'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
    opened = {}
    for _ in range(6):
        opened = call(preview, 'triage', 'api.open-board', args)
        if 'ok' in opened:
            break
        assert 'not_granted' in str(opened), ('F-ITM-1: open board', opened)
        approve(preview, space)
    assert 'ok' in opened, ('F-ITM-1: open board after approvals', opened)
    identity = opened['ok']
    for _ in range(count + 10):
        reply = call(preview, 'triage', 'api.continue-import', {'board': identity})
        if reply.get('ok') is True:
            break
        if 'err' in reply:
            assert 'not_granted' in str(reply), ('F-ITM-1: continue import', reply)
            approve(preview, space)
    else:
        raise AssertionError(('F-ITM-1: import did not finish', space, source, reply))
    view = ok(preview, 'triage', 'api.get', {'board': identity, 'lens': {'population': 'both'}})
    assert len([item for item in view['items'] if not item['gone']]) == count, (
        'F-ITM-1: populated board', space, source, len(view['items']))
    return identity


def page_import(preview, env, space):
    source = f'{space}-backlog.md'
    result = subprocess.run(['node', '-e', PAGE_IMPORT, json.dumps([page_url(preview, 'triage'), space, source])],
                            env=env, text=True, capture_output=True, timeout=300)
    assert result.returncode == 0, ('F-ITM-1: page import', result.stdout, result.stderr)
    measured = json.loads(result.stdout.strip().splitlines()[-1])
    assert measured['ok'], ('F-ITM-1: page import', measured)
    grouped = {}
    for row in measured['calls']:
        times = grouped.setdefault(row['name'], [])
        times.append(row['seconds'])
    print('S597 page calls:', ' '.join(f'{name}={len(times)}x/{sum(times):.2f}s/max{max(times):.2f}s'
          for name, times in grouped.items()), flush=True)
    open_board = grouped.get('api.open-board')
    assert open_board and len(open_board) == 1, ('ST14: missing open-board timing', grouped)
    boards = ok(preview, 'triage', 'api.list-boards', {})
    identity = next(row['id'] for row in boards if row['source'] == source and row['space'] == space)
    view = ok(preview, 'triage', 'api.get', {'board': identity, 'lens': {'population': 'both'}})
    assert len([item for item in view['items'] if not item['gone']]) == 30, (
        'F-ITM-1: page import registered all items', space)
    return measured['seconds'], open_board[0]


def main():
    check_pins()
    spaces = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    assert 0 <= spaces <= 16, 'usage: regress_S597_import_slope.py [spaces: 0..16]'
    with tempfile.TemporaryDirectory(prefix='triage-s597-slope-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board(preview, 's597-fresh', 's597-fresh-seed.md', 1)
            fresh, fresh_open_board = page_import(preview, env, 's597-fresh')
            print(f'S625 F-ITM-1: fresh 30-item page import {fresh:.2f}s; '
                  f'open-board {fresh_open_board:.2f}s', flush=True)
            for n in range(1, spaces + 1):
                space = f's597-other-{n}'
                board(preview, space, f'{space}-thirty.md', 30)
                board(preview, space, f'{space}-ten.md', 10)
                print(f'S597: populated {n}/{spaces} other spaces', flush=True)
            board(preview, 's597-built', 's597-built-seed.md', 1)
            built, built_open_board = page_import(preview, env, 's597-built')
            ceiling = 4.7  # S625: twice the slowest of three CI built-up imports (2.35 s).
            print(f'S625 ST14: fresh {fresh:.2f}s (open-board {fresh_open_board:.2f}s); '
                  f'after {spaces} spaces {built:.2f}s (open-board {built_open_board:.2f}s); '
                  f'ratio {built / fresh:.2f}x; ceiling {ceiling:.1f}s', flush=True)
            assert built <= ceiling, (
                f'ST14 stack import {built:.2f}s exceeded {ceiling:.1f}s ceiling '
                f'after {spaces} spaces')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

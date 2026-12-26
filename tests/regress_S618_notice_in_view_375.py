"""S629: at 375 px the action notice is in view where the person acts (TECHNICAL 6)."""
import json, os, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(os.environ.get('TRIAGE_ROOT', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, command, page_url, serve  # noqa: E402
from regress_S613_judge import approve, call  # noqa: E402

SPACE = 's618-notice-375'
BROWSER = r"""
const { chromium } = require('playwright');
const [url] = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_EXECUTABLE || undefined, args: ['--no-sandbox']});
  const page = await browser.newPage({ viewport: { width: 375, height: 740 }, hasTouch: true });
  await page.goto(url);
  const out = {};
  for (const [name, act, panel] of [
    ['move', async () => { const b = page.getByLabel('Move Delta up', { exact: true }); await b.scrollIntoViewIfNeeded(); await b.tap(); }, 'Order'],
    ['pin', async () => { const b = page.getByLabel('Pin Delta', { exact: true }); await b.scrollIntoViewIfNeeded(); await b.tap(); }, 'Order'],
    ['score', async () => { const s = page.getByLabel('Delta: urgency', { exact: true }); await s.scrollIntoViewIfNeeded(); await s.selectOption({ label: '5' }); }, 'Rating'],
  ]) {
    await page.getByLabel('Move Delta up', { exact: true }).waitFor({ timeout: 60000 });
    await page.waitForFunction(() => {
      const move = document.querySelector('[aria-label="Move Delta up"]');
      return move && !move.disabled;
    });
    await act();
    try {
      await page.waitForFunction(({panel}) => {
        const heading = [...document.querySelectorAll('h2')].find(h => h.textContent === panel);
        const notice = heading?.closest('.panel')?.querySelector('[role=status]');
        if (!notice || !/Counted\.|can't state as you yet/.test(notice.textContent || '')) return false;
        const box = notice.getBoundingClientRect();
        return box.top >= 0 && box.bottom <= innerHeight;
      }, {panel}, {timeout: 10000});
      out[name] = true;
    } catch (error) {
      out[name] = false;
      console.error(`notice not in view after ${name}: ${error}`);
    }
  }
  console.log(JSON.stringify(out));
  await browser.close();
})();
"""


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s618-notice-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': '- Alpha\n- Beta\n- Gamma\n- Delta\n',
                    'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            for _ in range(10):
                board = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in board:
                    break
                approve(preview, SPACE)
            for _ in range(10):
                approve(preview, SPACE)
                if call(preview, 'triage', 'api.continue-import', {'board': board['ok']}).get('ok'):
                    break
            shown = json.loads(command('node', '-e', BROWSER, json.dumps([page_url(preview, 'triage')]),
                                       timeout=300).splitlines()[-1])
            assert shown == {'move': True, 'pin': True, 'score': True}, shown  # S618 outcome 5
            print('regress_S618_notice_in_view_375: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

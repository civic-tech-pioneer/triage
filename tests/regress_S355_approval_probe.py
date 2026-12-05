"""S355-2 AC1 (F-ITM-1): Chromium keeps a pending Create board across reload and approvals.

Slow: real provider builds and browser approval are needed to prove the page and grants work together.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regress_S345_triage_item_read import page_url, serve  # noqa: E402

BROWSER = r"""
const { chromium } = require('playwright');
const [triage, attitudes] = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_EXECUTABLE || undefined, args: ['--no-sandbox']});
  let page; let stage = 'start';
  try {
    const context = await browser.newContext();
    stage = 'triage new page';
    page = await context.newPage();
    stage = 'triage navigation';
    await page.goto(triage);
    stage = 'triage space fill';
    await page.getByLabel('Space').fill('approval-probe');
    stage = 'triage file choice';
    await page.locator('input[type="file"]').setInputFiles({name:'plan.md', mimeType:'text/markdown', buffer:Buffer.from('- Alpha\n- Beta\n')});
    stage = 'triage Create board';
    await page.getByRole('button', {name:'Create board'}).click();
    const notice = page.getByRole('alert').filter({hasText:'The board is made when you come back to this page.'});
    stage = 'first notice'; await notice.waitFor({timeout:10000});
    stage = 'first triage reload';
    await page.reload();
    stage = 'reload notice'; await notice.waitFor({timeout:10000});
    for (let round=0; round<4; round++) {
      stage = `round ${round} attitudes new page`;
      const grant = await context.newPage();
      stage = `round ${round} attitudes navigation`;
      await grant.goto(attitudes);
      stage = `round ${round} attitudes space`;
      await grant.locator('#space').fill('approval-probe');
      stage = `round ${round} attitudes Load space`;
      await grant.getByRole('button', {name:'Load space'}).click();
      const section = grant.locator('section[aria-labelledby="access-title"]');
      stage = `round ${round} attitudes access`;
      await section.locator('article').first().waitFor({timeout:60000});
      stage = `round ${round} attitudes approvals`;
      for (const article of await section.locator('article').all()) {
        for (const label of await article.locator('label.choice').all()) {
          const box = label.locator('input[type="checkbox"]');
          for (let attempt=0; attempt<5 && !(await box.isChecked()); attempt++) {
            await box.click(); await grant.waitForTimeout(100);
          }
        }
        const approve = article.getByRole('button', {name:'Approve selected'});
        if (await approve.isEnabled()) { await approve.click(); await grant.waitForTimeout(500); }
      }
      await grant.close();
      stage = `round ${round} triage return`;
      await page.bringToFront();
      stage = `round ${round} triage reload`;
      await page.reload();
      stage = `round ${round} return`;
      await page.getByText('Board from').or(notice).first().waitFor({timeout:60000});
      if (await page.getByText('Board from').count()) break;
    }
    stage = 'approved board'; await page.getByText('Board from').waitFor({timeout:60000});
    await page.getByText('Alpha').first().waitFor();
    console.log(JSON.stringify({ok:true}));
  } catch (error) {
    const body = page ? await page.locator('body').innerText({timeout:2000}).catch(() => null) : null;
    console.log(JSON.stringify({stage,error:String(error),body}));
    process.exitCode=1;
  }
  finally { await browser.close(); }
})();
"""


def main():
    with tempfile.TemporaryDirectory(prefix='triage-s355-probe-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            result = subprocess.run(['node', '-e', BROWSER, json.dumps([page_url(preview, 'triage'), page_url(preview, 'attitudes')])], env=env, text=True, capture_output=True, timeout=600)
            assert result.returncode == 0, result.stdout + result.stderr
            assert json.loads(result.stdout.strip().splitlines()[-1]) == {'ok': True}, result.stdout
            print('regress_S355_approval_probe: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')], env=env, capture_output=True)


if __name__ == '__main__':
    main()

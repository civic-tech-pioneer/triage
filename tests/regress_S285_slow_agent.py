"""Regression from the S285 user-sim: the page meets agents that answer seconds after a run (TECHNICAL 5).

Runs the real programs: triage, attitudes, rating and ranking from the sibling checkouts, and the
agentic-harness mock patched so that a profile ending in `-slow` answers any subject (`"*"`), and only on a
read at least 3 s after the session started. It drives the built page in Chromium:
- F1: "Run up to 20 pairs" waits for each comparer's answer instead of failing on session_incomplete.
- F3: a rater run before a page reload can still be completed after it.

Needs AGENT_MOCK_DIR (the mock mod of agentic-harness), the siblings beside this checkout (or
ATTITUDES_MOD_DIR, RATING_MOD_DIR, RANKING_MOD_DIR, DELIBERATION_MOD_DIR, SYSTEM_ONE_MOD_DIR), watane-dev and Node's playwright.
"""
import json, os, shutil, subprocess, tempfile, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SPACE = 'slow'
PLAN = '- Alpha\n- Beta\n- Gamma\n'
SLOW_MS = 3000

def command(*args, cwd=None, env=None, stdin=None, timeout=None):
    p = subprocess.run(args, cwd=cwd, env=env, input=stdin, text=True, capture_output=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f'{args}:\n{p.stdout}\n{p.stderr}')
    return p.stdout

def copy_mod(source, dest):
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns('.git', 'target', 'node_modules', '.watane-dev.json', 'logic.wasm'))

def patch(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (path, old)
    path.write_text(text.replace(old, new))

def slow_mock(source, dest):
    """The mock with a wildcard subject `*` and a delayed answer for `-slow` profiles."""
    copy_mod(source, dest)
    lib = dest / 'logic/src/lib.rs'
    patch(lib, '.find(|s| s.profile == profile && s.subject == subject)',
          '.find(|s| s.profile == profile && (s.subject == subject || s.subject == "\\"*\\""))')
    patch(lib, '    if max == 0 {\n        return Err(refusal("max", "must be at least one"));\n    }\n',
          '    if max == 0 {\n        return Err(refusal("max", "must be at least one"));\n    }\n'
          '    let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_millis() as u64).unwrap_or(0);\n'
          f'    if s.profile.ends_with("-slow") && now < s.updated + {SLOW_MS} {{\n'
          '        return Ok(Page { entries: vec![], last: 0 });\n    }\n')
    return dest

def page(preview, package, name, args):
    port = preview['api'].split(':')[2].split('/')[0]
    url = next(p['url'] for p in preview['pages'] if urlparse(p['url']).hostname.split('.')[0] == package)
    request = urllib.request.Request('http://localhost:' + port + '/call', json.dumps({'fn': name, 'args': args}).encode(),
        headers={'Host': urlparse(url).netloc, 'Origin': url.rstrip('/'), 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(request))['value']
    except urllib.error.HTTPError as error:
        return {'err': error.read().decode()}

def approve_all(preview, space):
    for row in page(preview, 'attitudes', 'owner.access', {'space': space})['ok']:
        page(preview, 'attitudes', 'owner.approve', {'space': space, 'identity': row['identity'], 'reads': row['declared-reads'], 'writes': row['declared-writes']})

BROWSER = r"""
const { chromium } = require('playwright');
const [url, board] = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch();
  const failures = [];
  try {
    const page = await browser.newPage();
    await page.addInitScript(id => localStorage.setItem('triage-board', id), board);
    await page.goto(url);
    // The page's error alert; the "Top, tested" panel's own notice (S289) is the board's test-issue, not a failure here.
    const alert = async () => (await page.locator('main > [role="alert"]').count()) ? await page.locator('main > [role="alert"]').textContent() : null;
    const settled = async () => { await page.waitForFunction(() => Array.from(document.querySelectorAll('button')).filter(b => /^(Run up to 20 pairs|Run rater|Complete rater)/.test(b.textContent?.trim() ?? '')).every(b => !b.disabled), null, { timeout: 300000 }); };
    await page.getByRole('button', { name: 'Run up to 20 pairs' }).waitFor({ timeout: 120000 });
    await settled();
    // F1: the batch waits for each comparer's answer.
    const started = Date.now();
    await page.getByRole('button', { name: 'Run up to 20 pairs' }).click();
    await page.waitForTimeout(500);
    await settled();
    const comparisons = (await page.locator('.order small').allTextContents()).map(text => /^(\d+) comparisons$/.exec(text.trim())).filter(Boolean);
    const total = comparisons.reduce((sum, match) => sum + Number(match[1]), 0) / 2;
    const seconds = (Date.now() - started) / 1000;
    if (await alert()) failures.push(['regress_S285_batch_slow_comparer', await alert()]);
    if (total < 2) failures.push(['regress_S285_batch_slow_comparer', `${total} pairs compared in ${seconds}s`]);
    else console.log(`batch: ${total} pairs in ${seconds}s`);
    // F3: a rater run before a reload is completed after it.
    await page.getByRole('button', { name: 'Run rater', exact: true }).first().click();
    await page.getByRole('button', { name: 'Complete rater' }).waitFor({ timeout: 60000 });
    await settled();
    await page.reload();
    const complete = page.getByRole('button', { name: 'Complete rater' });
    try { await complete.waitFor({ timeout: 120000 }); } catch { failures.push(['regress_S285_rater_after_reload', 'no Complete rater button after the reload']); }
    if (!failures.some(([name]) => name === 'regress_S285_rater_after_reload')) {
      await settled();
      await complete.click();
      await page.waitForTimeout(500);
      await settled();
      if (await alert()) failures.push(['regress_S285_rater_after_reload', await alert()]);
      if (await complete.count()) failures.push(['regress_S285_rater_after_reload', 'the rater is still pending']);
    }
  } finally { await browser.close(); }
  console.log(JSON.stringify(failures));
})().catch(error => { console.log(JSON.stringify([['browser', String(error)]])); });
"""

def main():
    mock_source = Path(os.environ['AGENT_MOCK_DIR']).resolve()
    with tempfile.TemporaryDirectory(prefix='triage-s285-') as tmp:
        tmp = Path(tmp)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        mock = slow_mock(mock_source, tmp / 'mock')
        sources = {'triage': ROOT}
        for name in ['attitudes', 'rating', 'ranking']:
            sources[name] = Path(os.environ.get(f'{name.upper()}_MOD_DIR', ROOT.parent / name))
        for name, source in sources.items():
            copy_mod(source, tmp / name)
        (tmp / 'attitudes/.watane-dev.json').write_text(json.dumps({'local_providers': {'agent': str(mock)}}))
        for name in ['rating', 'ranking']:
            (tmp / name / '.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes')}}))
        # Triage imports deliberation since S289; deliberation imports system-one and the agent.
        for name in ['deliberation', 'system-one']:
            copy_mod(Path(os.environ.get(name.upper().replace('-', '_') + '_MOD_DIR', ROOT.parent / name)), tmp / name)
        (tmp / 'deliberation/.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes'), 'agent': str(mock), 'system-one': str(tmp / 'system-one')}}))
        (tmp / 'triage/.watane-dev.json').write_text(json.dumps({'local_providers': {name: str(tmp / name) for name in ['attitudes', 'rating', 'ranking', 'deliberation']}}))
        out = command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env)
        preview = json.loads(out.splitlines()[-1])['result']
        try:
            for profile, answer in [('compare-slow', '[97]'), ('rate-slow', '[55]')]:
                installed = page(preview, 'agent', 'script.install', {'profile': profile, 'subject': '"*"',
                    'answer': json.dumps([{'type': 'text', 'text': answer}]), 'failed': False})
                assert 'ok' in installed, installed
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': PLAN, 'rater-profile': 'rate-slow', 'comparer-profile': 'compare-slow', 'deliberation-roles': []}
            opened = {}
            for _ in range(6):
                opened = page(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                approve_all(preview, SPACE)
            assert 'ok' in opened, opened
            board = opened['ok']
            for _ in range(10):
                done = page(preview, 'triage', 'api.continue-import', {'board': board})
                assert 'ok' in done, done
                if done['ok']:
                    break
            for role in page(preview, 'attitudes', 'api.roles', {'space': SPACE})['ok']:
                enabled = page(preview, 'attitudes', 'owner.enable-role', {'space': SPACE, 'identity': role['identity'], 'name': role['name'], 'enabled': True})
                assert 'ok' in enabled, enabled
            url = next(p['url'] for p in preview['pages'] if urlparse(p['url']).hostname.split('.')[0] == 'triage')
            out = command('node', '-e', BROWSER, json.dumps([url, board]), timeout=900)
            print(out.strip())
            failures = json.loads(out.strip().splitlines()[-1])
            assert not failures, failures
            print('regress_S285_slow_agent: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')], env=env, capture_output=True)

if __name__ == '__main__':
    main()

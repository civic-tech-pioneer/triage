"""S345-4 (#60): ranking's read of triage items can be approved on the Attitudes page (TECHNICAL 7).

Runs the real programs from the sibling checkouts (triage, attitudes, rating, ranking, deliberation,
system-one, and the agentic-harness mock; override with ATTITUDES_MOD_DIR and the like, AGENT_MOCK_DIR)
on a fresh home. Each time Create board is refused, it opens the real Attitudes page in Chromium for the
space, records each identity's read kinds as the page shows them, ticks every kind and clicks "Approve
selected". It passes when the page showed `local/triage#triage.item` under ranking's identity and, after
those page approvals only, the board's items are registered with ranking.

Needs watane-dev, Node's playwright and the siblings beside this checkout. Slow: about two minutes to build.
"""
import json, os, shutil, subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.dont_write_bytecode = True  # importing the local pin helper must not dirty the checkout
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import provider_pins  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SPACE = 'reads'
PLAN = '- Alpha\n- Beta\n- Gamma\n'
ITEM_KIND = 'local/triage#triage.item'


def command(*args, env=None, timeout=None):
    p = subprocess.run(args, env=env, text=True, capture_output=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f'{args}:\n{p.stdout}\n{p.stderr}')
    return p.stdout


def copy_mod(source, dest):
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns('.git', 'target', 'node_modules', '.watane-dev.json', 'logic.wasm'))


def sibling(name, default):
    return Path(os.environ.get(name.upper().replace('-', '_') + '_MOD_DIR', default)).resolve()


def check_pins():
    """Fail before building if any local proof input differs from the CI provider set."""
    base = Path(os.environ.get('PROVIDERS_DIR', ROOT.parent)).resolve()
    folders = {name: sibling(name, base / name) for name in provider_pins.NAMES}
    folders['agentic-harness'] = Path(os.environ.get('AGENT_MOCK_DIR', folders['agentic-harness'] / 'mock')).resolve().parent
    try:
        provider_pins.checked_paths(folders)
    except ValueError as error:
        raise SystemExit(f'S345 proof: {error}') from None


def serve(tmp, env):
    """Copies the mods into tmp, wires their local providers and starts a preview."""
    base = Path(os.environ.get('PROVIDERS_DIR', ROOT.parent)).resolve()
    mock = tmp / 'mock'
    copy_mod(Path(os.environ.get('AGENT_MOCK_DIR', base / 'agentic-harness/mock')), mock)
    for name in ['attitudes', 'rating', 'ranking', 'deliberation', 'system-one', 'gateway', 'vault']:
        copy_mod(sibling(name, base / name), tmp / name)
    copy_mod(ROOT, tmp / 'triage')
    providers = {
        'attitudes': {'agent': mock},
        'rating': {'attitudes': tmp / 'attitudes'},
        'ranking': {'attitudes': tmp / 'attitudes'},
        'deliberation': {'attitudes': tmp / 'attitudes', 'agent': mock, 'system-one': tmp / 'system-one'},
        'system-one': {'gateway': tmp / 'gateway'},
        'gateway': {'vault': tmp / 'vault'},
        'triage': {**{name: tmp / name for name in ['attitudes', 'rating', 'ranking', 'deliberation']}, 'agent': mock},
    }
    for name, local in providers.items():
        (tmp / name / '.watane-dev.json').write_text(json.dumps({'local_providers': {k: str(v) for k, v in local.items()}}))
    out = command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env)
    return json.loads(out.splitlines()[-1])['result']


def page_url(preview, package):
    return next(p['url'] for p in preview['pages'] if urlparse(p['url']).hostname.split('.')[0] == package)


def call(preview, package, name, args):
    port = preview['api'].split(':')[2].split('/')[0]
    url = page_url(preview, package)
    request = urllib.request.Request('http://localhost:' + port + '/call', json.dumps({'fn': name, 'args': args}).encode(),
        headers={'Host': urlparse(url).netloc, 'Origin': url.rstrip('/'), 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(request))['value']
    except urllib.error.HTTPError as error:
        return {'err': error.read().decode()}


BROWSER = r"""
const { chromium } = require('playwright');
const [url, space] = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_EXECUTABLE || undefined, args: process.env.CHROMIUM_EXECUTABLE || process.getuid?.() === 0 ? ['--no-sandbox'] : []});
  try {
    const page = await browser.newPage();
    await page.goto(url);
    await page.locator('#space').fill(space);
    await page.getByRole('button', { name: 'Load space' }).click();
    const section = page.locator('section[aria-labelledby="access-title"]');
    await section.locator('article').first().waitFor({ timeout: 60000 });
    const shown = {};
    for (const article of await section.locator('article').all()) {
      const identity = (await article.locator('h3').textContent()).trim();
      const kinds = [];
      for (const label of await article.locator('label.choice').all()) {
        kinds.push((await label.textContent()).trim());
        const box = label.locator('input[type="checkbox"]');
        // The page re-renders its rows while it loads: a click that did not stick is clicked again.
        for (let attempt = 0; attempt < 5 && !(await box.isChecked()); attempt++) { await box.click(); await page.waitForTimeout(100); }
      }
      shown[identity] = kinds;
      const approve = article.getByRole('button', { name: 'Approve selected' });
      if (await approve.isEnabled()) { await approve.click(); await page.waitForTimeout(500); }
    }
    console.log(JSON.stringify({ shown }));
  } catch (error) { console.log(JSON.stringify({ error: String(error) })); }
  finally { await browser.close(); }
})();
"""


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s345-reads-') as tmp:
        tmp = Path(tmp)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': PLAN, 'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            seen = []
            opened = {}
            for _ in range(4):
                opened = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                out = command('node', '-e', BROWSER, json.dumps([page_url(preview, 'attitudes'), SPACE]), timeout=300)
                result = json.loads(out.strip().splitlines()[-1])
                assert 'shown' in result, result
                seen.append(result['shown'])
                print('round', len(seen), json.dumps(result['shown']))
            assert 'ok' in opened, (opened, seen)
            board = opened['ok']
            for _ in range(20):
                done = call(preview, 'triage', 'api.continue-import', {'board': board})
                assert 'ok' in done, done
                if done['ok']:
                    break
            ranking_rows = [kinds for shown in seen for identity, kinds in shown.items() if 'ranking' in identity]
            assert any(ITEM_KIND in kinds for kinds in ranking_rows), ('regress_S345_ranking_item_read_on_page', seen)
            ranking = call(preview, 'ranking', 'api.list', {'space': SPACE})['ok'][0]['id']
            entries = call(preview, 'ranking', 'api.entries', {'ranking': ranking})
            assert 'ok' in entries and len(entries['ok']) == 3, ('regress_S345_items_registered_with_ranking', entries)
            attitudes = subprocess.run(['git', '-C', str(sibling('attitudes', ROOT.parent / 'attitudes')), 'rev-parse', '--short', 'HEAD'], text=True, capture_output=True).stdout.strip()
            print(f'regress_S345_triage_item_read: ok (attitudes {attitudes}, {len(seen)} approval rounds)')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')], env=env, capture_output=True)


if __name__ == '__main__':
    sys.exit(main())

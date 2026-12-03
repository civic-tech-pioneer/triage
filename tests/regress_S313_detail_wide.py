"""S313 F1.1: opened rating fields fit the Order column at phone and desktop widths (TECHNICAL 5)."""
import json
import os
import shutil
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARD = {
    'id': 'board:1', 'source': 'plan.md', 'space': 's', 'scale': 'scale:1', 'ranking': 'rank:1',
    'items': [{'subject': 'item:1', 'title': 'Fix the login bug', 'body': '', 'link': 'plan.md#L1', 'gone': False}],
    'dimensions': [{'id': 'dim:1', 'name': 'importance'}],
    'ratings': [{'subject': 'item:1', 'score': 8.0, 'quadrant': 'do'}],
    'order': [{'subject': 'item:1', 'title': 'Fix the login bug', 'score-milli': 800, 'certainty': 'likely', 'comparisons': 1}],
    'work': [], 'rater-profile': None, 'comparer-profile': None, 'population': 'both',
    'import-pending': 0, 'tested': [], 'test-issue': None, 'deliberation-roles': [],
}
DETAIL = [{'subject': 'item:1', 'dimension': 'importance', 'author': 'An agent with a long author name',
           'voice': 'agent:triage/rating/rater/a-very-long-agent-identity/1', 'basis': 'assessment',
           'state': 'stated', 'value': 8000, 'source': 'triage page: rating scores from a long source label'},
          {'subject': 'item:1', 'dimension': 'importance', 'author': 'Bob', 'voice': 'self', 'basis': 'opinion',
           'state': 'stated', 'value': 7000, 'source': 'Bob on triage page'}]
STUB = 'window.watane = { on: () => {}, call: async name => ({ ok: name === "api.get" ? ' + json.dumps(BOARD) + ' : name === "api.inspect-ratings" ? ' + json.dumps(DETAIL) + ' : true }) };'

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'ui'), **kwargs)

    def do_GET(self):
        if self.path == '/watane.js':
            body = STUB.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/javascript')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()

    def log_message(self, *_):
        pass

BROWSER = r'''
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--no-sandbox'] });
  const failures = [];
  try {
    for (const width of [375, 1280, 1440, 1920]) for (const scheme of ['light', 'dark']) {
      const page = await browser.newPage({ viewport: { width, height: 900 }, colorScheme: scheme });
      await page.addInitScript(() => localStorage.setItem('triage-board', 'board:1'));
      await page.goto(process.argv[1]);
      await page.getByRole('button', { name: 'Ratings for Fix the login bug' }).click();
      await page.locator('.row-detail tbody tr').first().waitFor();
      if (await page.locator('.row-detail tbody tr').count() !== 2) failures.push([width, scheme, 'expected two records']);
      const hidden = await page.$$eval('.row-detail .kit-table-scroll', els => els.map(e => [e.scrollWidth, e.clientWidth]).filter(([s, c]) => s > c));
      if (hidden.length) failures.push([width, scheme, hidden]);
      const labels = await page.locator('.row-detail td').evaluateAll(els => els.map(e => e.dataset.label));
      if (labels.join('|') !== 'Value|Author and voice|Basis|State|Provenance|Value|Author and voice|Basis|State|Provenance') failures.push([width, scheme, labels]);
      const separator = await page.locator('.row-detail tbody tr').nth(1).evaluate(row => { const style = getComputedStyle(row); return { gap: parseFloat(style.marginTop), rule: parseFloat(style.borderTopWidth) }; });
      if (separator.gap < 8 || separator.rule < 2) failures.push([width, scheme, separator]);
      await page.close();
    }
  } finally { await browser.close(); }
  console.log(JSON.stringify(failures));
})().catch(error => { console.log(JSON.stringify([['browser', String(error)]])); process.exitCode = 1; });
'''

def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        env = dict(os.environ)
        if 'CHROMIUM_PATH' not in env and shutil.which('chromium'):
            env['CHROMIUM_PATH'] = shutil.which('chromium')
        result = subprocess.run(['node', '-e', BROWSER, f'http://127.0.0.1:{server.server_port}/'], cwd=ROOT, env=env, text=True, capture_output=True, timeout=120)
        assert result.returncode == 0, result.stderr + result.stdout
        failures = json.loads(result.stdout.strip().splitlines()[-1])
        assert not failures, failures
        print('regress_S313_detail_wide: ok')
    finally:
        server.shutdown()
        server.server_close()

if __name__ == '__main__':
    main()

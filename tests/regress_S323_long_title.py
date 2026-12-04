"""S323 #58: a 300-character title fits the board at phone and desktop widths (TECHNICAL 5)."""
import json
import os
import shutil
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
title = 'W' * 300
board = {
    'id': 'board:1', 'source': 'plan.md', 'space': 's', 'scale': 's', 'ranking': 'r',
    'items': [{'subject': 'i', 'title': title, 'body': '', 'link': 'plan.md#L1', 'gone': False}],
    'dimensions': [{'id': 'd', 'name': 'importance'}], 'ratings': [{'subject': 'i', 'score': 8, 'quadrant': 'do'}],
    'order': [{'subject': 'i', 'title': title, 'score-milli': 800, 'certainty': 'likely', 'comparisons': 1}],
    'work': [], 'rater-profile': None, 'comparer-profile': None, 'population': 'both',
    'import-pending': 0, 'tested': [], 'test-issue': None, 'deliberation-roles': [],
}
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'ui'), **kwargs)
    def do_GET(self):
        if self.path == '/watane.js':
            body = ('window.watane = { on: () => {}, call: async name => ({ ok: name === "api.get" ? '
                    + json.dumps(board) + ' : true }) };').encode()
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
    for (const width of [375, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      await page.addInitScript(() => localStorage.setItem('triage-board', 'board:1'));
      await page.goto(process.argv[1]);
      await page.locator('.items article').waitFor();
      const sizes = await page.evaluate(() => ({
        page: document.documentElement.scrollWidth,
        panels: [...document.querySelectorAll('.panel, .items article, .link-back')]
          .map(el => ({ selector: el.className || el.tagName, right: el.getBoundingClientRect().right,
                        width: el.scrollWidth, client: el.clientWidth }))
      }));
      if (sizes.page > width || sizes.panels.some(p => p.right > width + 1 || p.width > p.client + 1))
        failures.push([width, sizes]);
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
        assert not json.loads(result.stdout.strip().splitlines()[-1]), result.stdout
        print('regress_S323_long_title: ok')
    finally:
        server.shutdown()
        server.server_close()
if __name__ == '__main__':
    main()

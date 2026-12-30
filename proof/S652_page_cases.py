"""Capture the two S652 review page states at 375 and 1280 px on the built page."""
import http.server
import os
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'proof/S652'
MOCK = r'''
const oldRanking = new URLSearchParams(location.search).get('case') === 'old-ranking';
const board = {
  id:'b', source:'plan.md', space:'s', scale:'scale', ranking:'rank',
  items:[{subject:'a',title:'Alpha',body:'',link:'',gone:false},{subject:'b',title:'Beta',body:'',link:'',gone:false}],
  dimensions:[{id:'i',name:'importance'}], ratings:[],
  order:[{subject:'a',title:'Alpha','score-milli':0,certainty:'likely',comparisons:1},
         {subject:'b',title:'Beta','score-milli':0,certainty:'likely',comparisons:1}],
  work:[], 'rater-profile':null, 'comparer-profile':oldRanking?'careful':null,
  population:'people-first', 'import-pending':0, tested:[], 'test-issue':null,
  'deliberation-roles':[], 'triage-voice':'agent:local/triage', carried:[]
};
window.watane = {
  on: () => {},
  call: async name => {
    if (name === 'api.list-boards') return {ok:[{id:'b',space:'s',source:'plan.md'}]};
    if (name === 'api.continue-import') return {ok:true};
    if (name === 'api.get') return {ok:board};
    if (name === 'api.rate') return {err:'self_state_not_granted'};
    if (name === 'api.run-comparer') return {err:'ranking_role_voice_unavailable: no_function'};
    return {ok:null};
  }
};
'''


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'ui'), **kwargs)

    def do_GET(self):
        if self.path == '/watane.js':
            data = MOCK.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/javascript')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def log_message(self, *_):
        pass


def main():
    OUT.mkdir(exist_ok=True)
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_EXECUTABLE') or None,
                                                  args=['--no-sandbox'])
            try:
                for width in (375, 1280):
                    for case in ('refusal', 'old-ranking'):
                        context = browser.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=1)
                        context.add_init_script("localStorage.setItem('triage-board','b')")
                        page = context.new_page()
                        page.goto(f'http://127.0.0.1:{server.server_port}/?case={case}')
                        page.locator('.order li').first.wait_for()
                        if case == 'refusal':
                            page.get_by_label('Alpha: importance').select_option('7000')
                            page.locator('.items [role="status"]').filter(has_text="can't state as you yet").wait_for()
                            assert page.get_by_label('Alpha: importance').input_value() == ''
                            page.locator('.items article').first.screenshot(path=str(OUT / f'refused-score-{width}.png'))
                        else:
                            page.get_by_role('button', name='Run comparer').click()
                            alert = page.get_by_role('alert').filter(has_text='Ranking is too old')
                            alert.wait_for()
                            alert.scroll_into_view_if_needed()
                            page.screenshot(path=str(OUT / f'old-ranking-{width}.png'))
                        context.close()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()

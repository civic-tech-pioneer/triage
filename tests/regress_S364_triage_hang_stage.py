"""S382 AC1 (#88 P2.1, F-ITM-1): browser hangs retain the action's stage.

Four independent cases run concurrently against stub pages; the longest browser timeout is about 33 s.
"""
import importlib.util
import json
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
spec = importlib.util.spec_from_file_location('probe', TESTS / 'regress_S355_approval_probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

TRIAGE = b'''<label>Space<input aria-label="Space"></label><input type="file">
<button>Create board</button><div role="alert">The board is made when you come back to this page.</div>'''
ATTITUDES = b'''<input id="space"><button>Load space</button>
<section aria-labelledby="access-title"><article><button disabled>Approve selected</button></article></section>'''


def check(case, expected):
    visits = {'triage': 0, 'attitudes': 0}

    class Stub(BaseHTTPRequestHandler):
        def do_GET(self):
            side = self.path.strip('/')
            if side not in visits:
                self.send_error(404)
                return
            visits[side] += 1
            hang = (case == 'triage navigation' and side == 'triage'
                    or case == 'first triage reload' and side == 'triage' and visits[side] == 2
                    or case == 'round 0 attitudes navigation' and side == 'attitudes'
                    or case == 'round 0 triage reload' and side == 'triage' and visits[side] == 3)
            if hang:
                time.sleep(60)
                return
            body = TRIAGE if side == 'triage' else ATTITUDES
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Stub)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    root = f'http://127.0.0.1:{server.server_port}'
    try:
        result = subprocess.run(['node', '-e', probe.BROWSER,
                                 json.dumps([root + '/triage', root + '/attitudes'])],
                                text=True, capture_output=True, timeout=90)
        lines = result.stdout.strip().splitlines()
        assert lines, f'{case}: no failure JSON; {result.stderr[-600:]}'
        actual = json.loads(lines[-1]).get('stage')
        assert actual == expected, f'{case}: expected {expected}, got {actual}: {lines[-1]}'
    finally:
        server.shutdown()
        server.server_close()


def main():
    cases = ['triage navigation', 'first triage reload',
             'round 0 attitudes navigation', 'round 0 triage reload']
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda stage: check(stage, stage), cases))
    print('regress_S364_triage_hang_stage: ok')


if __name__ == '__main__':
    main()

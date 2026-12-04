"""S364 #1 (F-ITM-1): a hanging triage navigation is reported under its own stage.

Runs the approval probe's browser script against a stub triage page that never answers, and
expects the probe's failure JSON to name 'triage navigation'. Needs Node's playwright; about a minute.
"""
import importlib.util, json, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
spec = importlib.util.spec_from_file_location('probe', TESTS / 'regress_S355_approval_probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class Hang(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(600)

    def log_message(self, *args):
        pass


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Hang)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    result = subprocess.run(['node', '-e', probe.BROWSER, json.dumps([url, url])], text=True, capture_output=True, timeout=300)
    lines = result.stdout.strip().splitlines()
    assert lines, f'no failure JSON; the stage is lost:\n{result.stderr[-600:]}'
    assert json.loads(lines[-1]).get('stage') == 'triage navigation', lines[-1]
    print('regress_S364_triage_hang_stage: ok')


if __name__ == '__main__':
    main()

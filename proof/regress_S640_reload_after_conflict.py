"""S640: a source reload retried after a conflict leaves the board unusable (TECHNICAL 2, 6)."""
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve, call  # noqa: E402
sys.path.insert(0, str(ROOT / 'proof'))
from S632 import raw_tool  # noqa: E402
from regress_S613_judge import approve  # noqa: E402

SPACE = 's640-reload'
FULL = '## Repair bridge\nSafe\n## Restore lights\nLamps\n## Paint signs\nSigns\n'
WITHOUT = '## Restore lights\nLamps\n## Paint signs\nSigns\n'


def ok(preview, name, args):
    for _ in range(40):
        result = call(preview, 'triage', name, args)
        if 'ok' in result:
            return result['ok']
        if result.get('err') == 'not_granted':
            approve(preview, SPACE)
        elif result.get('err') != 'conflict':
            raise AssertionError((name, result))
        time.sleep(.02)
    raise AssertionError((name, result))


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s640-reload-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'source.md', 'markdown': FULL,
                'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            while not ok(preview, 'api.continue-import', {'board': board}):
                pass
            a, b, c = [row['subject'] for row in ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['items']]
            ok(preview, 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': b, 'present': True})
            ok(preview, 'api.set-blocker', {'board': board, 'blocker': b, 'blocked': c, 'present': True})
            stop = threading.Event()

            def agent():  # An allowed toolset agent keeps working on the same board.
                flip = False
                while not stop.is_set():
                    flip = not flip
                    raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-status', {'board': board, 'subject': c, 'status': 'done' if flip else 'none'})
                    raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-blocker', {'board': board, 'blocker': a, 'blocked': c, 'present': flip})
                    time.sleep(.25)  # Keep a concurrent writer without exhausting the host's inbound task allowance.
            worker = threading.Thread(target=agent, daemon=True)
            worker.start()
            try:
                for _ in range(12):
                    ok(preview, 'api.reload', {'board': board, 'markdown': WITHOUT})  # F-ITM-3: retried reload succeeds
                    ok(preview, 'api.reload', {'board': board, 'markdown': FULL})
            finally:
                stop.set()
                worker.join(timeout=5)
            ok(preview, 'api.rate', {'board': board, 'subject': a, 'dimension': ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['dimensions'][0]['id'], 'milli': 5000})
            print('regress_S640_reload_after_conflict: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

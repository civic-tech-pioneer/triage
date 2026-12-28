"""S640: an agent's relation and status writes leave the board's top test reporting "conflict", shown as "The board is busy" (F-TOP-1, TECHNICAL 9)."""
import os, random, subprocess, sys, tempfile, threading, time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(os.environ.get('TRIAGE_DIR', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'proof'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm, test_top  # noqa: E402
from S632 import raw_tool  # noqa: E402

SPACE = 's640-busy'
LENS = {'population': 'people-first'}
TITLES = ['Repair bridge', 'Restore lights', 'Clear drains', 'Patch roof', 'Fix pump', 'Paint fence']


def ok(preview, name, args):
    for _ in range(60):
        result = call(preview, 'triage', name, args)
        if 'ok' in result:
            return result['ok']
        if result.get('err') == 'not_granted':
            approve(preview, SPACE)
        elif result.get('err') != 'conflict':
            raise AssertionError((name, result))
        time.sleep(.03)
    raise AssertionError((name, result))


def main():
    check_pins()
    random.seed(21)
    with tempfile.TemporaryDirectory(prefix='triage-s640-busy-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': ''.join(f'## {t}\n\nAbout {t}.\n\n' for t in TITLES),
                'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': ['judge']})
            for _ in range(10):
                approve(preview, SPACE)
                if ok(preview, 'api.continue-import', {'board': board}):
                    break
            frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            ids = [item['subject'] for item in frame['items']]
            dims = {row['name']: row['id'] for row in frame['dimensions']}
            for subject in ids:
                for name, top in (('importance', 9), ('urgency', 9), ('effort', 4)):
                    ok(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name],
                        'milli': random.randint(1 if name == 'effort' else 3, top) * 1000})
            for _ in range(15):
                if not confirm(preview, SPACE):
                    break
            test_top(preview, board, SPACE)  # the person tested the top once
            time.sleep(3)
            assert ok(preview, 'api.get', {'board': board, 'lens': LENS})['test-issue'] is None
            issues, done, started = [], threading.Event(), time.monotonic()

            def watch():  # what the person's page reads while the agent works
                while not done.is_set():
                    issue = ok(preview, 'api.get', {'board': board, 'lens': LENS})['test-issue']
                    if issue:
                        issues.append((round(time.monotonic() - started, 1), issue))
                    time.sleep(.25)

            watcher = threading.Thread(target=watch)
            watcher.start()
            try:
                for step in range(40):  # an allowed toolset agent over MCP
                    x, y = random.sample(ids, 2)
                    if step % 3 == 2:
                        raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-status',
                                 {'board': board, 'subject': x, 'status': random.choice(['in-progress', 'none'])})
                    else:
                        raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-blocker',
                                 {'board': board, 'blocker': x, 'blocked': y, 'present': random.random() < .5})
                    time.sleep(.6)
                time.sleep(5)
            finally:
                done.set()
                watcher.join()
            assert not issues, issues  # the person tested nothing: no "The board is busy" alert
            print('regress_S640_agent_writes_busy_alert: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

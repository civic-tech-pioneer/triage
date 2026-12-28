"""S640: an agent writing relations about once a second on a board of 40 items and 100 relations starves the person's reads (F-RNK-4, TECHNICAL 9)."""
import os, random, subprocess, sys, tempfile, threading, time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(os.environ.get('TRIAGE_DIR', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'proof'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm  # noqa: E402
from S632 import raw_tool  # noqa: E402

SPACE = 's640-starve'
LENS = {'population': 'people-first'}


def ok(preview, name, args):
    for _ in range(60):
        result = call(preview, 'triage', name, args)
        if 'ok' in result:
            return result['ok']
        if result.get('err') == 'not_granted':
            approve(preview, SPACE)
        elif result.get('err') != 'conflict':
            raise AssertionError((name, result))
        time.sleep(.05)
    raise AssertionError((name, result))


def main():
    check_pins()
    rng = random.Random(640)
    with tempfile.TemporaryDirectory(prefix='triage-s640-starve-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': ''.join(f'## Item {n:02d}\n\nAbout item {n:02d}.\n\n' for n in range(40)),
                'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': ['judge']})
            for _ in range(20):
                approve(preview, SPACE)
                if ok(preview, 'api.continue-import', {'board': board}):
                    break
            frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            ids = [item['subject'] for item in frame['items']]
            dims = {row['name']: row['id'] for row in frame['dimensions']}
            edges = {(0, 1), (1, 2), (2, 3), (0, 4), (1, 4), (2, 4), (3, 4)} | {(4, c) for c in range(5, 10)} | {(5 + c % 5, c) for c in range(10, 35)}
            while len(edges) < 100:
                edges.add(tuple(sorted(rng.sample(range(5, 40), 2))))
            for a, b in sorted(edges):
                ok(preview, 'api.set-blocker', {'board': board, 'blocker': ids[a], 'blocked': ids[b], 'present': True})
            for subject in ids:
                for name in ('importance', 'urgency', 'effort'):
                    ok(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name],
                                             'milli': rng.randint(1 if name == 'effort' else 2, 9) * 1000})
            for _ in range(15):
                if not confirm(preview, SPACE):
                    break
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            ok(preview, 'api.test-top', {'board': board})
            time.sleep(5)
            reads, done = [], threading.Event()

            def person():  # the person's page re-reads the board
                while not done.is_set():
                    started = time.perf_counter()
                    ok(preview, 'api.get', {'board': board, 'lens': LENS})
                    reads.append(round(time.perf_counter() - started, 2))
                    time.sleep(1)

            reader = threading.Thread(target=person)
            reader.start()
            try:
                for _ in range(40):  # an allowed toolset agent over MCP, about once a second
                    if rng.random() < .35:
                        raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-status',
                                 {'board': board, 'subject': ids[rng.randrange(10, 40)],
                                  'status': rng.choice(['in-progress', 'none', 'none', 'done'])})
                    else:
                        a, b = sorted(rng.sample(range(8, 40), 2))
                        raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-blocker',
                                 {'board': board, 'blocker': ids[a], 'blocked': ids[b], 'present': rng.random() < .55})
                    time.sleep(1)
                time.sleep(10)
            finally:
                done.set()
                reader.join()
            # F-RNK-4: one change settles in about two seconds; the person's read must not wait behind the agent.
            print('reads', reads, flush=True)
            assert max(reads) < 5, reads
            print('regress_S640_agent_writes_starve_reads: ok', max(reads))
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

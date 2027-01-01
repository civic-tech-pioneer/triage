"""S660: an agent writing relations about once a second on a board of 40 items and 100 relations starves the person's reads (F-RNK-4, TECHNICAL 9)."""
import json, os, random, statistics, subprocess, sys, tempfile, threading, time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(os.environ.get('TRIAGE_DIR', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'proof'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm  # noqa: E402
from S632 import raw_tool  # noqa: E402

SPACE = 's660-starve'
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


def host_log(preview):
    port = preview['api'].split(':')[2].split('/')[0]
    previews = Path.home() / '.cache/watane-dev/previews'
    for ready in previews.glob('triage-*/ready.json'):
        if str(json.loads(ready.read_text()).get('port')) == port:
            log = ready.parent / 'watane.log'
            return log.read_text().splitlines()
    raise AssertionError('the served host log was not found')


def host_counts(preview):
    lines = host_log(preview)
    return (sum(line.startswith('s660 trace: delivery ') for line in lines),
            sum(any(marker in line for marker in ('Limit(Inbound)', 'Limit(Memory)',
                'event delivery limit reached')) for line in lines))


def main():
    check_pins()
    rng = random.Random(660)
    with tempfile.TemporaryDirectory(prefix='triage-s660-starve-', dir=ROOT.parent) as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': ''.join(f'## Item {n:02d}\n\nAbout item {n:02d}.\n\n' for n in range(40)),
                'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': ['judge']})
            after_open = host_counts(preview)
            print('opened board; host deliveries/limits', after_open, flush=True)
            for _ in range(20):
                approve(preview, SPACE)
                if ok(preview, 'api.continue-import', {'board': board}):
                    break
            frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            after_import = host_counts(preview)
            import_order = [row['subject'] for row in frame['order']]
            ok(preview, 'api.reload', {'board': board, 'markdown': ''.join(f'## Item {n:02d}\n\nAbout item {n:02d}.\n\n' for n in range(40))})
            reloaded = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            after_reload = host_counts(preview)
            assert [row['subject'] for row in reloaded['order']] == import_order  # F-ITM-2: 40-item import is stable after reload.
            print('imported board: order stable after reload', flush=True)
            ids = [item['subject'] for item in frame['items']]
            dims = {row['name']: row['id'] for row in frame['dimensions']}
            edges = {(0, 1), (1, 2), (2, 3), (0, 4), (1, 4), (2, 4), (3, 4)} | {(4, c) for c in range(5, 10)} | {(5 + c % 5, c) for c in range(10, 35)}
            while len(edges) < 100:
                edges.add(tuple(sorted(rng.sample(range(5, 40), 2))))
            for index, (a, b) in enumerate(sorted(edges)):
                ok(preview, 'api.set-blocker', {'board': board, 'blocker': ids[a], 'blocked': ids[b], 'present': True})
                if index % 10 == 9:
                    print('relations', index + 1, flush=True)
            after_relations = host_counts(preview)
            hot_milli = None
            for index, subject in enumerate(ids):
                for name in ('importance', 'urgency', 'effort'):
                    milli = rng.randint(1 if name == 'effort' else 2, 9) * 1000
                    if index == 4 and name == 'importance':
                        hot_milli = milli
                    ok(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name],
                                             'milli': milli})
                if index % 10 == 9:
                    print('rated', index + 1, flush=True)
            after_ratings = host_counts(preview)
            for _ in range(15):
                if not confirm(preview, SPACE):
                    break
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            ok(preview, 'api.test-top', {'board': board})
            time.sleep(5)
            before_burst = host_counts(preview)
            quiet_before = []
            for _ in range(3):
                started = time.perf_counter()
                ok(preview, 'api.get', {'board': board, 'lens': LENS})
                quiet_before.append(round(time.perf_counter() - started, 2))
            equal_before = host_counts(preview)
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            equal_after = host_counts(preview)
            if os.environ.get('S660_TRACE_DELIVERIES') == '1':
                assert equal_after == equal_before, (equal_before, equal_after)  # F-RNK-4: an equal set emits nothing.
            reads, done = [], threading.Event()
            rated, relation_seen = [], []

            def rate_hot():
                started = time.perf_counter()
                ok(preview, 'api.rate', {'board': board, 'subject': ids[4],
                    'dimension': dims['importance'], 'milli': 9000 if hot_milli != 9000 else 2000})
                rated.append(time.perf_counter() - started)

            def watch_relation(started):
                deadline = started + 10
                while time.perf_counter() < deadline:
                    rows = ok(preview, 'api.read-order', {'board': board})
                    if ids[0] in next(row for row in rows if row['subject'] == ids[7])['blocked-by']:
                        relation_seen.append(time.perf_counter() - started)
                        return
                    time.sleep(.1)

            def person():  # the person's page re-reads the board
                while not done.is_set():
                    started = time.perf_counter()
                    ok(preview, 'api.get', {'board': board, 'lens': LENS})
                    reads.append((started, round(time.perf_counter() - started, 2)))
                    time.sleep(1)

            reader = threading.Thread(target=person)
            reader.start()
            rate_thread = None
            relation_thread = None
            duration = int(os.environ.get('S660_AGENT_SECONDS', '0'))
            writing_deadline = time.perf_counter() + duration
            index = 0
            try:
                while (time.perf_counter() < writing_deadline if duration else index < 40):
                    # Forty authenticated toolset writes, close together while the page reads.
                    if index == 10:
                        rate_thread = threading.Thread(target=rate_hot, daemon=True)
                        rate_thread.start()
                    if index == 20:
                        started = time.perf_counter()
                        code, body = raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-blocker',
                            {'board': board, 'blocker': ids[0], 'blocked': ids[7], 'present': True})
                        assert code == 200 and body['result']['isError'] is False, (code, body)
                        relation_thread = threading.Thread(target=watch_relation, args=(started,), daemon=True)
                        relation_thread.start()
                    if index != 20:
                        code, body = raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-status',
                            {'board': board, 'subject': ids[10 + index % 30],
                             'status': 'done' if index % 2 == 0 else 'none'})
                        assert code == 200 and body['result']['isError'] is False, (index, code, body)
                    time.sleep(.02)
                    index += 1
                last_write = time.perf_counter()
                time.sleep(2)
            finally:
                done.set()
                reader.join()
            if rate_thread:
                rate_thread.join(timeout=1)
            if relation_thread:
                relation_thread.join(timeout=1)
            quiet_after = []
            for _ in range(3):
                started = time.perf_counter()
                ok(preview, 'api.get', {'board': board, 'lens': LENS})
                quiet_after.append(round(time.perf_counter() - started, 2))
            final_order = [row['subject'] for row in ok(preview, 'api.get', {'board': board, 'lens': LENS})['order']]
            ok(preview, 'api.reload', {'board': board, 'markdown': ''.join(f'## Item {n:02d}\n\nAbout item {n:02d}.\n\n' for n in range(40))})
            reloaded_order = [row['subject'] for row in ok(preview, 'api.get', {'board': board, 'lens': LENS})['order']]
            assert final_order == reloaded_order  # F-RNK-4: the burst left the durable order current.
            # F-RNK-4: one change settles in about two seconds; the person's read must not wait behind the agent.
            during = [duration for started, duration in reads if started < last_write]
            recovered = [duration for started, duration in reads if last_write <= started <= last_write + 10]
            after_burst = host_counts(preview)
            print('read median/max', statistics.median(during), max(during),
                'recovery', recovered, 'rate', rated, 'relation', relation_seen,
                'host deliveries/limits open/import/reload/relations/ratings/burst start/end',
                after_open, after_import, after_reload, after_relations, after_ratings,
                before_burst, after_burst, 'quiet before/after', quiet_before, quiet_after,
                'writes', index, flush=True)
            assert during and max(during) < 2, during
            assert any(duration < 1 for duration in recovered), recovered
            assert rated and max(rated) < 2, rated
            assert relation_seen and max(relation_seen) < 2, relation_seen
            if os.environ.get('S660_TRACE_DELIVERIES') == '1':
                assert after_burst[0] > before_burst[0] > 0, (before_burst, after_burst)  # F-RNK-4: count actual host deliveries.
            assert after_burst[1] == before_burst[1], (before_burst, after_burst)  # F-RNK-4: no delivery limit from the burst.
            print('regress_S660_agent_writes_starve_reads: ok', flush=True)
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

"""S640: an agent writing relations about once a second on a board of 40 items and 100 relations starves the person's reads (F-RNK-4, TECHNICAL 9)."""
import json, os, random, statistics, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.dont_write_bytecode = True
ROOT = Path(os.environ.get('TRIAGE_DIR', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'proof'))
from regress_S345_triage_item_read import check_pins, page_url, serve  # noqa: E402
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


def host_limit_lines(preview):
    port = preview['api'].split(':')[2].split('/')[0]
    previews = Path.home() / '.cache/watane-dev/previews'
    for ready in previews.glob('triage-*/ready.json'):
        if str(json.loads(ready.read_text()).get('port')) == port:
            log = ready.parent / 'watane.log'
            return [line for line in log.read_text().splitlines() if any(marker in line for marker in
                ('Limit(Inbound)', 'Limit(Memory)', 'event delivery limit reached'))]
    raise AssertionError('the served host log was not found')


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
            print('opened board', flush=True)
            for _ in range(20):
                approve(preview, SPACE)
                if ok(preview, 'api.continue-import', {'board': board}):
                    break
            frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            print('imported board', flush=True)
            limits_after_import = len(host_limit_lines(preview))
            ids = [item['subject'] for item in frame['items']]
            dims = {row['name']: row['id'] for row in frame['dimensions']}
            edges = {(0, 1), (1, 2), (2, 3), (0, 4), (1, 4), (2, 4), (3, 4)} | {(4, c) for c in range(5, 10)} | {(5 + c % 5, c) for c in range(10, 35)}
            while len(edges) < 100:
                edges.add(tuple(sorted(rng.sample(range(5, 40), 2))))
            for index, (a, b) in enumerate(sorted(edges)):
                ok(preview, 'api.set-blocker', {'board': board, 'blocker': ids[a], 'blocked': ids[b], 'present': True})
                if index % 10 == 9:
                    print('relations', index + 1, flush=True)
            limits_after_relations = len(host_limit_lines(preview))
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
            limits_after_ratings = len(host_limit_lines(preview))
            for _ in range(15):
                if not confirm(preview, SPACE):
                    break
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            ok(preview, 'api.test-top', {'board': board})
            time.sleep(5)
            quiet_before = []
            for _ in range(3):
                started = time.perf_counter()
                ok(preview, 'api.get', {'board': board, 'lens': LENS})
                quiet_before.append(round(time.perf_counter() - started, 2))
            limits_after_setup = len(host_limit_lines(preview))
            # A page sees the emitted event after the detached worker finishes, not
            # in the reply to the event that asked it to run.
            page = urlparse(page_url(preview, 'triage'))
            stream = urllib.request.urlopen(urllib.request.Request(
                f'http://localhost:{page.port}/events', headers={'Host': page.netloc}), timeout=20)
            page_events = []
            def listen_page():
                for line in stream:
                    if line.startswith(b'data: '):
                        payload = json.loads(line[6:])
                        if payload.get('type') == 'event' and payload.get('function') == 'board-changed':
                            page_events.append((time.perf_counter(), payload))
            threading.Thread(target=listen_page, daemon=True).start()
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
            duration = int(os.environ.get('S640_AGENT_SECONDS', '0'))
            writing_deadline = time.perf_counter() + duration
            index = 0
            final_write_started = None
            person_pin_started = None
            try:
                while (time.perf_counter() < writing_deadline if duration else index < 40):
                    # An allowed toolset agent over MCP, about once a second.
                    if index == 10:
                        rate_thread = threading.Thread(target=rate_hot, daemon=True)
                        rate_thread.start()
                    if index == 20:
                        started = time.perf_counter()
                        code, body = raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-blocker',
                            {'board': board, 'blocker': ids[0], 'blocked': ids[7], 'present': True})
                        assert code == 200, (code, body)
                        relation_thread = threading.Thread(target=watch_relation, args=(started,), daemon=True)
                        relation_thread.start()
                    if not duration and index == 39:
                        final_write_started = time.perf_counter()
                        ok(preview, 'api.set-blocker', {'board': board, 'blocker': ids[0],
                            'blocked': ids[39], 'present': True})
                    elif rng.random() < .35:
                        raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-status',
                                 {'board': board, 'subject': ids[rng.randrange(10, 40)],
                                  'status': rng.choice(['in-progress', 'none', 'none', 'done'])})
                    else:
                        a, b = sorted(rng.sample(range(8, 40), 2))
                        raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-blocker',
                                 {'board': board, 'blocker': ids[a], 'blocked': ids[b], 'present': rng.random() < .55})
                    if not duration and index == 30:
                        # The pass for this agent write has begun after its debounce.
                        time.sleep(.55)
                        person_pin_started = time.perf_counter()
                        pin = call(preview, 'ranking', 'api.pin-as', {'ranking': frame['ranking'],
                            'subject': ids[39], 'pinned': True, 'voice': 'self'})
                        assert 'ok' in pin, pin
                        time.sleep(.45)
                    else:
                        time.sleep(1)
                    index += 1
                last_write = time.perf_counter()
                limits_after_writes = len(host_limit_lines(preview))
                time.sleep(10)
                limits_after_recovery = len(host_limit_lines(preview))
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
            # F-RNK-4: one change settles in about two seconds; the person's read must not wait behind the agent.
            during = [duration for started, duration in reads if started < last_write]
            recovered = [duration for started, duration in reads if last_write <= started <= last_write + 10]
            limits = host_limit_lines(preview)
            print('read median/max', statistics.median(during), max(during),
                'recovery', recovered, 'rate', rated, 'relation', relation_seen,
                'host limits', len(limits), 'quiet before/after', quiet_before, quiet_after,
                'writes', index, 'host phases', [limits_after_import,
                limits_after_relations - limits_after_import,
                limits_after_ratings - limits_after_relations,
                limits_after_setup - limits_after_ratings,
                limits_after_writes - limits_after_setup,
                limits_after_recovery - limits_after_writes], flush=True)
            assert max(during) < 3, during
            assert any(duration < 1 for duration in recovered), recovered
            assert rated and max(rated) < 3, rated
            assert relation_seen and max(relation_seen) < 10, relation_seen
            assert limits_after_writes == limits_after_setup, ('writing', limits_after_writes - limits_after_setup, limits[-5:])
            assert limits_after_recovery == limits_after_writes, ('recovery', limits_after_recovery - limits_after_writes, limits[-5:])
            if final_write_started is not None:
                assert any(final_write_started <= at < final_write_started + 10 and
                    event['args']['board'] == board for at, event in page_events), page_events[-5:]
                assert person_pin_started is not None and any(at >= person_pin_started and
                    event['args']['board'] == board for at, event in page_events), page_events[-5:]
                final = ok(preview, 'api.get', {'board': board, 'lens': LENS})
                ranking = call(preview, 'ranking', 'api.standings', {'ranking': final['ranking'],
                    'lens': {'voices': ['people-first'], 'basis': 'both', 'weights': []}, 'k': 0})
                assert 'ok' in ranking, ranking
                ranked = [row['subject'] for row in ranking['ok'] if row['fused-milli'] is not None]
                assert final['order'][0]['subject'] == ranked[0], (final['order'], ranked)
                assert ranked[0] == ids[39], ranked
                assert any(row['subject'] == ranked[0] for row in final['tested']), (final['tested'], ranked[0])
                assert any(row['blocker'] == ids[0] and row['blocked'] == ids[39] for row in final['blockers'])
            print('regress_S640_agent_writes_starve_reads: ok', flush=True)
        finally:
            if 'stream' in locals():
                stream.close()
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

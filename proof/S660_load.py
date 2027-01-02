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


def ranking_rows(preview, ranking):
    result = call(preview, 'ranking', 'api.standings', {'ranking': ranking,
        'lens': {'voices': [], 'basis': 'both', 'weights': []}, 'k': 40})
    assert 'ok' in result, result
    return {row['subject']: row for row in result['ok']}


def score_rows(preview, scale):
    result = call(preview, 'rating', 'api.scores', {'scale': scale,
        'lens': {'population': 'people-first', 'basis': 'both'}})
    assert 'ok' in result, result
    return {row['subject']: row for row in result['ok']}


def reachable(start, links):
    seen, pending = set(), [start]
    while pending:
        node = pending.pop()
        for a, b in links:
            if a == node and b != start and b not in seen:
                seen.add(b)
                pending.append(b)
    return seen


def oracle_prior(subject, scores, links, statuses):
    row = scores[subject]
    if row['score'] is None:
        return None
    active = [(a, b) for a, b in links if statuses.get(a) != 'done' and statuses.get(b) != 'done']
    value = lambda target: int(scores[target]['value'] * 1000 + .5)
    own = value(subject)
    unlocked = 0 if statuses.get(subject) == 'done' or row['override-value'] is not None else sum(
        value(target) for target in reachable(subject, active)
        if scores[target]['score'] is not None and statuses.get(target) != 'done')
    factor = int((row['factor'] or 1) * 1000 + .5)
    cost = int((row['cost'] or 1) * 1000 + .5)
    weighted = ((own + unlocked) * factor + 500) // 1000
    return (weighted * 1000 + (weighted + cost) // 2) // (weighted + cost)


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
                    if index == 39 and name == 'importance':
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
            quiet_versions = []
            for _ in range(3):
                started = time.perf_counter()
                quiet_versions.append(ok(preview, 'api.get', {'board': board, 'lens': LENS})['order-version'])
                quiet_before.append(round(time.perf_counter() - started, 2))
            if os.environ.get('S660_BASELINE') == '1':
                print('quiet get', quiet_before, 'versions', quiet_versions, flush=True)
                version_costs = []
                for _ in range(3):
                    started = time.perf_counter()
                    result = call(preview, 'ranking', 'api.order-version', {'ranking': frame['ranking']})
                    assert 'ok' in result, result
                    version_costs.append(round(time.perf_counter() - started, 2))
                print('Ranking order-version', version_costs, flush=True)
                print('provider call trace', [line for line in host_log(preview)
                    if 's660 trace: call' in line and 'mod=attitudes' not in line][-80:], flush=True)
                print('instance trace', [line for line in host_log(preview)
                    if 's660 trace: instance identity=' in line][-12:], flush=True)
                print('guest trace', [line for line in host_log(preview)
                    if 's660 trace: guest s660 read:' in line][-8:], flush=True)
                return
            equal_before = host_counts(preview)
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            equal_after = host_counts(preview)
            if os.environ.get('S660_TRACE_DELIVERIES') == '1':
                assert equal_after == equal_before, (equal_before, equal_after)  # F-RNK-4: an equal set emits nothing.
            reads, done = [], threading.Event()
            rated, relation_seen = [], []
            statuses = {}
            live_edges = {(ids[a], ids[b]) for a, b in edges}

            def rate_hot():
                started = time.perf_counter()
                before = ranking_rows(preview, frame['ranking'])[ids[39]]['prior-milli']
                ok(preview, 'api.rate', {'board': board, 'subject': ids[39],
                    'dimension': dims['importance'], 'milli': 9000 if hot_milli != 9000 else 2000})
                expected = oracle_prior(ids[39], score_rows(preview, frame['scale']), live_edges, statuses)
                assert expected != before, (before, expected)
                while time.perf_counter() - started < 5:
                    if ranking_rows(preview, frame['ranking'])[ids[39]]['prior-milli'] == expected:
                        rated.append(time.perf_counter() - started)
                        return
                    time.sleep(.05)

            def person():  # the person's page re-reads the board
                while not done.is_set():
                    started = time.perf_counter()
                    ok(preview, 'api.get', {'board': board, 'lens': LENS})
                    reads.append((started, round(time.perf_counter() - started, 2)))
                    time.sleep(1)

            reader = threading.Thread(target=person)
            reader.start()
            rate_thread = None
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
                        pair = next(((ids[a], ids[b]) for a in range(5, 39) for b in range(a + 1, 40)
                            if ids[b] not in reachable(ids[a], live_edges)
                            and statuses.get(ids[a]) != 'done' and statuses.get(ids[b]) != 'done'), None)
                        assert pair, 'a scored relation must add new reachable value'
                        before = ranking_rows(preview, frame['ranking'])[pair[0]]['prior-milli']
                        started = time.perf_counter()
                        code, body = raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-blocker',
                            {'board': board, 'blocker': pair[0], 'blocked': pair[1], 'present': True})
                        assert code == 200 and body['result']['isError'] is False, (code, body)
                        live_edges.add(pair)
                        expected = oracle_prior(pair[0], score_rows(preview, frame['scale']), live_edges, statuses)
                        assert expected != before, (pair, before, expected)  # F1.6: relation changes the prior.
                        while time.perf_counter() - started < 5:
                            if ranking_rows(preview, frame['ranking'])[pair[0]]['prior-milli'] == expected:
                                relation_seen.append(time.perf_counter() - started)
                                break
                            time.sleep(.05)
                    if index != 20:
                        subject = ids[10 + index % 30]
                        status = 'done' if index % 2 == 0 else 'none'
                        code, body = raw_tool(preview['mcp']['url'], preview['mcp']['token'], 'set-status',
                            {'board': board, 'subject': subject, 'status': status})
                        assert code == 200 and body['result']['isError'] is False, (index, code, body)
                        statuses[subject] = status
                    time.sleep(.02)
                    index += 1
                last_write = time.perf_counter()
                time.sleep(2)
            finally:
                done.set()
                reader.join()
            if rate_thread:
                rate_thread.join(timeout=1)
            direct_scores = score_rows(preview, frame['scale'])
            stated = {subject: row['prior-milli'] for subject, row in
                ranking_rows(preview, frame['ranking']).items()}
            expected = {subject: oracle_prior(subject, direct_scores, live_edges, statuses)
                for subject in ids if direct_scores[subject]['score'] is not None}
            assert stated == expected, (stated, expected)  # F1.6: direct Ranking read precedes any repairing Triage read.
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
            assert after_ratings[1] == after_relations[1] == after_reload[1] == after_import[1] == after_open[1]  # F1.6: setup never reaches the host limit.
            assert after_burst[1] == before_burst[1], (before_burst, after_burst)  # F-RNK-4: no delivery limit from the burst.
            print('regress_S660_agent_writes_starve_reads: ok', flush=True)
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

"""Served S660 score and relation proof on pinned providers (TECHNICAL sections 2, 6, 9)."""
import os
import faulthandler
import json
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, page_url, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm  # noqa: E402

faulthandler.register(signal.SIGUSR1)

SPACE = 's660-unlocks'
LENS = {'population': 'people-first'}
FULL = {'voices': [], 'basis': 'both', 'weights': []}


def retry(preview, name, args):
    for _ in range(12):
        result = call(preview, 'triage', name, args)
        if 'ok' in result:
            return result['ok']
        if result.get('err') == 'conflict':
            time.sleep(.02)  # A status event may still be restating its affected prior.
            continue
        assert result.get('err') == 'not_granted', (name, result)
        approve(preview, SPACE)
    raise AssertionError((name, result))


def view(preview, board):
    return retry(preview, 'api.get', {'board': board, 'lens': LENS})


def prior(preview, ranking, subject):
    result = call(preview, 'ranking', 'api.standings', {
        'ranking': ranking, 'lens': FULL, 'k': 0})
    assert 'ok' in result, result
    return next(row for row in result['ok'] if row['subject'] == subject)


def expected_prior(part):
    # A top deliberation can revise the item's own value while this proof runs.
    own = int(part['own-value'] * 1000 + .5)
    unlocked = int(part['unlocked-value'] * 1000 + .5)
    cost = int(part['cost'] * 1000 + .5)
    total = own + unlocked
    return (total * 1000 + (total + cost) // 2) // (total + cost)


def settled(preview, board, ranking, subject, expected_unlocked):
    for _ in range(40):
        frame = view(preview, board)
        part = next(row for row in frame['ratings'] if row['subject'] == subject)
        row = prior(preview, ranking, subject)
        if expected_unlocked(frame, part) and row['prior-milli'] == expected_prior(part):
            return frame, part, row
        time.sleep(.05)
    raise AssertionError((frame['ratings'], frame['blockers'], frame.get('legacy-issue'), row))


def triage_prior_sequences(preview, ranking, subjects):
    sequences = {}
    for subject in subjects:
        result = call(preview, 'ranking', 'api.inspect', {
            'ranking': ranking, 'target': subject, 'lens': FULL})
        assert 'ok' in result, result
        sequences[subject] = max((row['seq'] for row in result['ok']
            if row['voice'].endswith('for:local/triage') and row['state'] == 'stated'
            and 'rating scores@1' in row['source']), default=0)
    return sequences


def restart_after_saved_relation(tmp, env, preview, board, ranking, blocker, blocked):
    # F-RNK-4: refuse the Ranking pass after Triage saves its relation, then stop
    # the mod instance. The next board read in the new instance must repair it.
    prior_before = prior(preview, ranking, blocker)['prior-milli']
    access = call(preview, 'attitudes', 'owner.access', {'space': SPACE})
    assert 'ok' in access, access
    row = next(row for row in access['ok'] if any(
        kind.endswith('#ranking.prior') for kind in row['approved-writes']))
    withheld = next(kind for kind in row['approved-writes'] if kind.endswith('#ranking.prior'))
    revised = [kind for kind in row['approved-writes'] if kind != withheld]
    result = call(preview, 'attitudes', 'owner.approve', {'space': SPACE,
        'identity': row['identity'], 'reads': row['approved-reads'], 'writes': revised})
    assert 'ok' in result, result
    result = call(preview, 'triage', 'api.set-blocker', {'board': board,
        'blocker': blocker, 'blocked': blocked, 'present': True})
    assert result.get('err') == 'not_granted', result  # own save succeeds; refused pass is reported.
    before = prior(preview, ranking, blocker)
    assert before['prior-milli'] == prior_before, before  # Ranking pass was refused.
    home = Path(preview['home'])
    marker = home / 'run.json'
    pid = json.loads(marker.read_text())['pid']
    os.kill(pid, signal.SIGTERM)
    for _ in range(200):
        if not marker.exists():
            break
        time.sleep(.1)
    assert not marker.exists(), 'preview host did not stop'
    restarted = subprocess.run(['watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage')],
        env=env, capture_output=True, text=True, timeout=1200, check=True)
    preview = json.loads(restarted.stdout.splitlines()[-1])['result']
    approve(preview, SPACE)
    read = call(preview, 'triage', 'api.read-order', {'board': board})
    assert 'ok' in read, read
    assert prior(preview, ranking, blocker)['prior-milli'] != prior_before  # F-OUT-3: an agent read repairs derived priors first.
    repaired, part, row = settled(preview, board, ranking, blocker,
        lambda frame, value: value['unlocked-value'] > 0)
    assert row['prior-milli'] == expected_prior(part) and row['comparisons'] == 0, row
    print('restarted after saved relation; next read-order repaired the agent set', flush=True)
    return preview


def check_change_cost(preview):
    # F-RNK-4: the measured call runs on forty items and one hundred active relations.
    markdown = ''.join(f'## Item {n}\n\n' for n in range(40))
    board = retry(preview, 'api.open-board', {'space': SPACE, 'source': 'many.md',
        'markdown': markdown, 'rater-profile': None, 'comparer-profile': None,
        'deliberation-roles': []})
    approve(preview, SPACE)
    for _ in range(12):
        if retry(preview, 'api.continue-import', {'board': board}):
            break
    frame = view(preview, board)
    ids = [row['subject'] for row in frame['items']]
    assert len(ids) == 40, len(ids)
    edges = [(a, b) for a in range(20) for b in range(a + 1, 20)][:99] + [(38, 39)]
    for a, b in edges:
        retry(preview, 'api.set-blocker', {'board': board, 'blocker': ids[a],
            'blocked': ids[b], 'present': True})
    assert len(view(preview, board)['blockers']) == 100
    dims = {row['name']: row['id'] for row in frame['dimensions']}
    for index, subject in enumerate(ids):
        value = 9000 if index == 39 else 3000
        for name, milli in [('importance', value), ('urgency', value), ('effort', 3000)]:
            retry(preview, 'api.rate', {'board': board, 'subject': subject,
                'dimension': dims[name], 'milli': milli})
        if index % 10 == 9:
            print('change-cost ratings', index + 1, flush=True)
    retry(preview, 'api.bridge', {'board': board, 'lens': LENS})
    assert sum(row['score'] is not None for row in view(preview, board)['ratings']) == 40  # F-RNK-4: a fully scored board.
    settled(preview, board, frame['ranking'], ids[38],
        lambda current, part: part['unlocked-value'] > 0)
    before_unrelated = [row['subject'] for row in view(preview, board)['order'] if row['subject'] != ids[38]]
    before = triage_prior_sequences(preview, frame['ranking'], ids)
    started = time.perf_counter()
    retry(preview, 'api.set-blocker', {'board': board, 'blocker': ids[38],
        'blocked': ids[39], 'present': False})
    replied = time.perf_counter() - started
    after_frame, part, row = settled(preview, board, frame['ranking'], ids[38],
        lambda current, value: value['unlocked-value'] == 0)
    assert [entry['subject'] for entry in after_frame['order'] if entry['subject'] != ids[38]] == before_unrelated  # F-RNK-4: a relation never demotes any nonblocker.
    settled_time = time.perf_counter() - started
    after = triage_prior_sequences(preview, frame['ranking'], ids)
    changed = [subject for subject in ids if before[subject] != after[subject]]
    assert changed == [ids[38]], changed  # F-RNK-4: one prior write, not forty.
    assert row['comparisons'] == 0  # F-RNK-4: no relation preference.
    assert replied < 2.0, replied  # F-RNK-4: the first change answers within two seconds.
    assert settled_time < 6.0, settled_time  # F-RNK-4: background bridge finishes promptly.
    print(f'S660 40 scored items, 100 relations: reply {replied:.2f}s; settled {settled_time:.2f}s; one prior changed, no preferences', flush=True)


def check_best_blocked(preview):
    board = retry(preview, 'api.open-board', {'space': SPACE, 'source': 'best.md',
        'markdown': '## Small repair\n\n## Critical water\n\n## Other work\n',
        'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []})
    approve(preview, SPACE)
    for _ in range(12):
        if retry(preview, 'api.continue-import', {'board': board}):
            break
    frame = view(preview, board)
    a, b, c = [row['subject'] for row in frame['items']]
    dims = {row['name']: row['id'] for row in frame['dimensions']}
    for subject, value, effort in ((a, 1000, 9000), (b, 9000, 1000), (c, 3000, 3000)):
        for name, milli in (('importance', value), ('urgency', value), ('effort', effort)):
            retry(preview, 'api.rate', {'board': board, 'subject': subject,
                'dimension': dims[name], 'milli': milli})
    retry(preview, 'api.bridge', {'board': board, 'lens': LENS})
    without = view(preview, board)
    assert without['order'][0]['subject'] == b, without['order']
    retry(preview, 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': b, 'present': True})
    with_relation, _, blocker = settled(preview, board, frame['ranking'], a,
        lambda current, part: part['unlocked-value'] > 0)
    assert with_relation['order'][0]['subject'] == b, with_relation['order']
    assert blocker['comparisons'] == 0
    assert [row['subject'] for row in without['order'] if row['subject'] != a] == [
        row['subject'] for row in with_relation['order'] if row['subject'] != a]
    listed = retry(preview, 'api.read-order', {'board': board})
    assert listed[0]['subject'] == b and a in listed[0]['blocked-by'], listed
    print('best item remains first while blocked; all nonblockers keep relative order', flush=True)
    return board, a, b


def check_real_page(preview, board, blocker, best):
    from playwright.sync_api import sync_playwright
    screenshots = os.getenv('S660_SCREENSHOTS') == '1'
    out = ROOT / 'proof/S660'
    if screenshots:
        out.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_EXECUTABLE') or
            ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None),
            args=['--no-sandbox', '--host-resolver-rules=MAP *.localhost 127.0.0.1'])
        try:
            for width in (375, 1280):
                context = browser.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=1)
                context.add_init_script("localStorage.setItem('triage-board', '" + board + "')")
                page = context.new_page()
                page.goto(page_url(preview, 'triage'))
                first = page.locator('.order li[data-subject]').first
                first.wait_for(timeout=30000)
                assert first.get_attribute('data-subject') == best
                assert 'blocked by Small repair' in first.inner_text()
                overview = page.locator('[aria-label="Item overview"]')
                parts = overview.locator('tr').filter(has_text='Small repair').locator('.unlocked-parts')
                parts.wait_for(timeout=30000)
                assert 'value' in parts.inner_text() and 'unlocks' in parts.inner_text(), parts.inner_text()
                assert page.locator('.order li[data-subject="' + blocker + '"]').count() == 1
                if screenshots:
                    page.locator('.order').screenshot(path=str(out / f'best-blocked-order-{width}.png'), animations='disabled')
                    overview.screenshot(path=str(out / f'best-blocked-overview-{width}.png'), animations='disabled')
                page.reload()
                first = page.locator('.order li[data-subject]').first
                first.wait_for(timeout=30000)
                assert first.get_attribute('data-subject') == best
                assert 'blocked by Small repair' in first.inner_text()
                context.close()
        finally:
            browser.close()
    print('real page at 375 and 1280 px keeps the blocked best item first across reload', flush=True)


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s660-', dir=ROOT.parent) as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            print('served pinned providers', flush=True)
            board = retry(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': '## Repair bridge\n\n## Restore lights\n', 'rater-profile': None,
                'comparer-profile': None, 'deliberation-roles': []})
            print('opened two-item board', flush=True)
            approve(preview, SPACE)
            for _ in range(12):
                if retry(preview, 'api.continue-import', {'board': board}):
                    break
            print('completed two-item import', flush=True)
            before = view(preview, board)
            a, b = [item['subject'] for item in before['items']]
            dims = {row['name']: row['id'] for row in before['dimensions']}
            for subject, value in [(a, 3000), (b, 9000)]:
                for name, milli in [('importance', value), ('urgency', value), ('effort', 3000)]:
                    retry(preview, 'api.rate', {'board': board, 'subject': subject,
                        'dimension': dims[name], 'milli': milli})
            print('rated two-item board', flush=True)
            confirm(preview, SPACE)
            print('confirmed two-item ratings', flush=True)
            retry(preview, 'api.bridge', {'board': board, 'lens': LENS})
            print('bridged two-item scores', flush=True)
            assert prior(preview, before['ranking'], a)['prior-milli'] == 500  # F-RNK-4: own 3 / effort 3
            assert prior(preview, before['ranking'], b)['prior-milli'] == 750
            retry(preview, 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': b, 'present': True})
            immediate = prior(preview, before['ranking'], a)
            assert immediate['prior-milli'] in (500, 800), immediate  # F-RNK-4: the saved relation triggers a set pass.
            approve(preview, SPACE)
            raised, part, row = settled(preview, board, before['ranking'], a,
                lambda frame, value: value['unlocked-value'] > 0)
            assert part['unlocked-value'] > 0 and abs(part['score'] - (part['own-value'] + part['unlocked-value']) / part['cost']) < .002, part  # F-OUT-2: accepted parts explain the score.
            assert row['prior-milli'] == expected_prior(part), row  # F-RNK-4: atomic prior matches the shown arithmetic
            assert row['comparisons'] == 0, row  # F-RNK-4: relation states no preference.
            assert raised['order'][0]['subject'] == a, raised['order']  # F-RNK-4: agent signal moves the order
            people = retry(preview, 'api.get', {'board': board, 'lens': {'population': 'people'}})
            plain = next(row for row in people['ratings'] if row['subject'] == a)
            assert plain['unlocked-value'] == 0 and abs(plain['score'] - plain['own-value'] / plain['cost']) < .002, plain  # F-RNK-4: people only excludes the agent bridge.
            retry(preview, 'api.set-status', {'board': board, 'subject': b, 'status': 'done'})
            _, after_done_part, after_done_prior = settled(preview, board, before['ranking'], a,
                lambda frame, part: part['unlocked-value'] == 0)
            assert after_done_part['unlocked-value'] == 0, after_done_part  # F-RNK-4: done adds zero
            assert after_done_prior['prior-milli'] == expected_prior(after_done_part), (after_done_prior, after_done_part)
            retry(preview, 'api.set-status', {'board': board, 'subject': b, 'status': 'none'})
            _, restored_part, restored_prior = settled(preview, board, before['ranking'], a,
                lambda frame, part: abs(part['unlocked-value'] - round(next(row for row in frame['ratings'] if row['subject'] == b)['own-value'] * 1000) / 1000) < .001)
            assert restored_prior['prior-milli'] == expected_prior(restored_part)
            retry(preview, 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': b, 'present': False})
            _, removed_part, removed_prior = settled(preview, board, before['ranking'], a,
                lambda frame, part: part['unlocked-value'] == 0)
            assert removed_part['unlocked-value'] == 0, removed_part
            assert removed_prior['prior-milli'] == expected_prior(removed_part)  # F-RNK-4: removal retracts
            assert removed_prior['comparisons'] == 0  # F-RNK-4: no preference remains
            preview = restart_after_saved_relation(tmp, env, preview, board,
                before['ranking'], a, b)
            best_board, blocker, best = check_best_blocked(preview)
            check_change_cost(preview)
            if os.getenv('S660_SCREENSHOTS') == '1':
                check_real_page(preview, best_board, blocker, best)
            print('S660 pinned provider proof: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=30)


if __name__ == '__main__':
    main()

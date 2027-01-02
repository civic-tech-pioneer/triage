"""Signed publisher and mixed-publisher board proof (TECHNICAL 6, 9; F-ITM-1, F-RNK-1, F-TOP-2, F-TOP-4)."""
import json
import os
import signal
import subprocess
import tempfile
from contextlib import contextmanager
import urllib.request
import urllib.error
from urllib.parse import parse_qs, urlparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = Path(os.environ.get('S652_PROVIDERS', ROOT.parent))
RUNNER = PROVIDERS / 'attitudes/runner/target/debug/attitudes-release-runner'
FOLDERS = [PROVIDERS / 'agentic-harness/mock', *[PROVIDERS / name for name in
           ('attitudes', 'rating', 'ranking', 'deliberation', 'system-one', 'gateway', 'vault')], ROOT]
OLD_TRIAGE = None
@contextmanager
def built_inputs():
    """Build the pinned runner and stage the provider stack with the local proof harness."""
    global FOLDERS
    subprocess.run(['cargo', 'build', '--manifest-path', str(PROVIDERS / 'attitudes/runner/Cargo.toml'), '--locked'], check=True)
    with built_mods():
        yield


@contextmanager
def built_mods():
    global FOLDERS, OLD_TRIAGE
    import sys
    sys.path.insert(0, str(ROOT / 'tests'))
    from regress_S345_triage_item_read import check_pins, serve
    os.environ['PROVIDERS_DIR'] = str(PROVIDERS)
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s652-', dir=ROOT.parent) as name:
        temporary = Path(name)
        env = dict(os.environ, PROVIDERS_DIR=str(PROVIDERS), WATANE_HOME=str(temporary / 'home'))
        serve(temporary, env)
        subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(temporary / 'triage')],
                       env=env, capture_output=True, check=True, timeout=30)
        FOLDERS = [temporary / 'mock', *[temporary / mod for mod in
                   ('attitudes', 'rating', 'ranking', 'deliberation', 'system-one', 'gateway', 'vault')],
                   temporary / 'triage']
        assert all((folder / 'logic.wasm').is_file() for folder in FOLDERS), FOLDERS
        old_source = Path(os.environ['TRIAGE_MAIN_DIR']).resolve()
        old = temporary / 'triage-main'
        from regress_S345_triage_item_read import copy_mod
        copy_mod(old_source, old)
        (old / '.watane-dev.json').write_text((temporary / 'triage/.watane-dev.json').read_text())
        subprocess.run(['watane-dev', 'test', '--json', '--dir', str(old)], env=env,
                       capture_output=True, check=True, timeout=300)
        assert (old / 'logic.wasm').is_file(), old
        OLD_TRIAGE = old
        yield


LENS = {'population': 'both'}
SPACE = 's652-published'


def start(mode, home, folders=None):
    command = [str(RUNNER), '--identity', mode, '--home', str(home), '--port', '0']
    if mode == 'per-mod':
        command.append('--pick-providers')
    command.extend(map(str, folders if folders is not None else FOLDERS))
    process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    line = process.stdout.readline()
    if not line:
        raise RuntimeError(f'runner exited: {process.stderr.read()}')
    ready = json.loads(line)
    mods = {row['identity'].rsplit('/', 1)[1]: row for row in ready['mods']}
    assert set(mods) == {'agent', 'attitudes', 'rating', 'ranking', 'deliberation',
                         'system-one', 'gateway', 'vault', 'triage'}, mods
    return process, ready, mods


def stop(process):
    process.send_signal(signal.SIGTERM)
    try:
        process.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        raise
    assert process.returncode == 0, process.returncode


def call(ready, mod, fn, args):
    port = ready['port']
    data = json.dumps({'fn': fn, 'args': args}).encode()
    request = urllib.request.Request(f'http://127.0.0.1:{port}/call', data, headers={
        'Host': f"{mod['local']}.localhost:{port}", 'Origin': mod['url'].rstrip('/'),
        'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(request))['value']
    except urllib.error.HTTPError as error:
        raise RuntimeError(f'{mod["identity"]} {fn}: HTTP {error.code}: {error.read().decode()}') from error


def ok(ready, mod, fn, args):
    result = call(ready, mod, fn, args)
    assert 'ok' in result, (fn, result)
    return result['ok']


def approve(ready, mods):
    for row in ok(ready, mods['attitudes'], 'owner.access', {'space': SPACE}):
        ok(ready, mods['attitudes'], 'owner.approve', {'space': SPACE,
           'identity': row['identity'], 'reads': row['declared-reads'], 'writes': row['declared-writes']})


def view(ready, mods, board):
    return ok(ready, mods['triage'], 'api.get', {'board': board, 'lens': LENS})


def agent_input(ready, mods, subject):
    row = ok(ready, mods['attitudes'], 'api.get', {'id': subject})
    refs = [ok(ready, mods['attitudes'], 'api.get', {'id': ref}) for ref in row['refs']]
    return json.dumps({'body': row['body'], 'refs': [{'title': ref['title'], 'type': ref['kind']} for ref in refs],
                       'title': row['title'], 'type': row['kind']}, sort_keys=True, separators=(',', ':'))


def script(ready, mods, profile, subject, answer):
    blocks = json.dumps([{'type': 'text', 'text': json.dumps(list(answer.encode()))}], separators=(',', ':'))
    ok(ready, mods['agent'], 'script.install', {'profile': profile, 'subject': subject,
       'answer': blocks, 'failed': False})
    ok(ready, mods['agent'], 'script.allow', {'client': mods['attitudes']['identity'], 'profile': profile})


def assert_first_comparison(order, standings, pair, items):
    """One answered A-over-B pair counts once for each side and not for the third item."""
    assert [row['subject'] for row in order] == [pair['a'], pair['b']], order
    assert [row['comparisons'] for row in order] == [1, 1], order
    counts = {row['subject']: row['comparisons'] for row in standings}
    assert len(counts) == 3 and counts[pair['a']] == 1 and counts[pair['b']] == 1, counts
    third = next(subject for subject in items if subject not in (pair['a'], pair['b']))
    assert counts[third] == 0, counts


def assert_rating_and_carried(ratings, carried, rated_subject, tested_subject, scale, question):
    assert any(row['state'] == 'stated' and row['value'] == 8000 for row in ratings), ratings
    assert any(row['subject'] == rated_subject and row['kind'] == 'rating score'
               and row['source'] == scale for row in carried), carried
    assert any(row['subject'] == tested_subject and row['kind'] == 'deliberation'
               and row['source'] == question for row in carried), carried


def assert_ranking_prior(rows, triage_name, ranking_name, scale):
    """The Rating score reached Ranking under the host's installed caller name."""
    source = f'{triage_name}: rating scores@1 {scale}'
    voice = f'agent:{ranking_name}/for:{triage_name}'
    assert any(row['state'] == 'stated' and row['voice'] == voice
               and row['source'] == source
               and json.loads(bytes(row['value']).decode())['source'] == source
               and json.loads(bytes(row['value']).decode())['label'] == 'rating score'
               for row in rows), rows


def assert_rating_hold(rows, triage_name, rating_name, question):
    """The Deliberation answer reached Rating, not only triage's own board view."""
    source = f'caller:{triage_name}; deliberation answer@1 {question}'
    voice = f'agent:{rating_name}/for:{triage_name}'
    assert any(row['state'] == 'stated' and row['voice'] == voice
               and row['source'] == source and row['value'] == 6600 for row in rows), rows


def assert_answer(tested_rows, subject, question):
    row = next(row for row in tested_rows if row['subject'] == subject and row['question'] == question)
    assert row['answer'] == 700, row
    assert row['holds-up'] == 6600, row


def assert_next_comparer(first, second, returned):
    assert second != first and returned == second, (first, second, returned)


def assert_tool_order(order, tool_rows):
    placed = [row for row in tool_rows if row['place'] is not None]
    assert [row['subject'] for row in placed] == [row['subject'] for row in order], (order, tool_rows)
    assert [row['place'] for row in placed] == list(range(1, len(placed) + 1)), tool_rows


def check_page(mods, tested_subject, expected_voice, expected_question, expected_order, expected_titles):
    """Check the live published page at both widths; capture only on request."""
    from playwright.sync_api import sync_playwright
    screenshots = os.getenv('S652_SCREENSHOTS') == '1'
    out = ROOT / 'proof/S652'
    if screenshots:
        out.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_EXECUTABLE') or None,
            args=['--no-sandbox', '--host-resolver-rules=MAP *.localhost 127.0.0.1'])
        try:
            for width in (375, 1280):
                context = browser.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=1)
                page = context.new_page()
                page.goto(mods['triage']['url'])
                page.locator('.order li').first.wait_for(timeout=30000)
                score = page.get_by_label('Alpha: importance')
                score.select_option('7000')
                page.locator('.items [role="status"]').wait_for(timeout=30000)
                if screenshots:
                    page.locator('.grid > .panel').nth(1).screenshot(path=str(out / f'rating-{width}.png'), animations='disabled')
                    page.locator('.order').screenshot(path=str(out / f'order-{width}.png'), animations='disabled')
                page.locator(f'[id="ratings-{tested_subject}"]').click()
                source = page.locator('.row-detail a').filter(has_text='from triage: deliberation').first
                source.wait_for(timeout=30000)
                assert parse_qs(urlparse(source.get_attribute('href')).query).get('question') == [expected_question]
                full_voice = page.locator('.row-detail .kit-voice-full').filter(has_text=expected_voice).first
                full_voice.locator('summary').click()
                assert expected_voice in full_voice.locator('code').inner_text()
                if screenshots:
                    page.locator('.row-detail').first.screenshot(path=str(out / f'voice-detail-{width}.png'), animations='disabled')
                before = page.locator('.order li[data-subject]:not(.unplaced)').evaluate_all('(rows) => rows.map(row => row.dataset.subject)')
                assert before == expected_order, (before, expected_order)
                overview = page.locator('[aria-label="Item overview"] tbody tr')
                assert overview.count() == 3
                titles = overview.locator('.overview-title .kit-subject strong').all_inner_texts()
                assert sorted(titles) == ['Alpha', 'Beta', 'Gamma'], titles
                assert titles[:len(expected_titles)] == expected_titles, (titles, expected_titles)
                page.reload()
                page.locator('.order li').first.wait_for(timeout=30000)
                after = page.locator('.order li[data-subject]:not(.unplaced)').evaluate_all('(rows) => rows.map(row => row.dataset.subject)')
                assert after == expected_order, (expected_order, after)
                assert page.locator('[aria-label="Item overview"] tbody tr').count() == 3
                assert page.get_by_label('Alpha: importance').count() == 1
                context.close()
        finally:
            browser.close()


def exercise(mode):
    with tempfile.TemporaryDirectory(prefix=f'triage-s652-{mode}-', dir=ROOT.parent) as name:
        return exercise_in_home(mode, Path(name))


def exercise_in_home(mode, home):
    process, ready, mods = start(mode, home)
    try:
        triage_name = mods['triage']['identity']
        ranking_name = mods['ranking']['identity']
        assert (triage_name.split('/')[0] != ranking_name.split('/')[0]) == (mode == 'per-mod')
        args = {'space': SPACE, 'source': 'plan.md', 'markdown': '- Alpha\n- Beta\n- Gamma\n',
                'rater-profile': 'careful', 'comparer-profile': 'careful', 'deliberation-roles': []}
        for _ in range(10):
            opened = call(ready, mods['triage'], 'api.open-board', args)
            if 'ok' in opened:
                break
            assert opened == {'err': 'not_granted'}, opened
            approve(ready, mods)
        board = opened['ok']
        approve(ready, mods)
        for _ in range(10):
            if ok(ready, mods['triage'], 'api.continue-import', {'board': board}):
                break
        current = view(ready, mods, board)
        items = [row['subject'] for row in current['items']]
        assert len(items) == 3 and all(subject.startswith(f'{triage_name}#triage.item:') for subject in items), items  # F-ITM-1
        for role in ok(ready, mods['attitudes'], 'api.roles', {'space': SPACE}):
            ok(ready, mods['attitudes'], 'owner.enable-role', {'space': SPACE,
                'identity': role['identity'], 'name': role['name'], 'enabled': True})
        dim = next(row['id'] for row in current['dimensions'] if row['name'] == 'importance')
        rater_args = {'board': board, 'subject': items[0], 'dimension': dim}
        first = call(ready, mods['triage'], 'api.run-rater', rater_args)
        assert first == {'err': 'refused'}, first
        todos = ok(ready, mods['attitudes'], 'api.current', {'space': SPACE,
            'kinds': [f"{mods['rating']['identity']}#rating.todo"], 'subjects': None})
        assert todos, todos
        ask = agent_input(ready, mods, todos[0]['subject'])
        script(ready, mods, 'careful', ask, '8')
        assert 'ok' in call(ready, mods['triage'], 'api.run-rater', rater_args)  # F-RNK-1
        current = view(ready, mods, board)
        assert any(row['subject'] == items[0] for row in current['ratings']), current['ratings']
        role = 'comparer-careful'
        voice = ok(ready, mods['ranking'], 'api.role-voice',
                   {'ranking': current['ranking'], 'role': role, 'profile': 'careful'})
        assert voice.startswith(f'agent:{ranking_name}/'), voice
        rank_lens = {'voices': [], 'basis': 'both', 'weights': []}
        pairs = ok(ready, mods['ranking'], 'api.next-pairs', {'ranking': current['ranking'],
            'lens': rank_lens, 'taker': voice, 'count': 20})
        assert pairs, pairs
        pair = pairs[0]['id']
        script(ready, mods, 'careful', agent_input(ready, mods, pair), 'a')
        compared = ok(ready, mods['triage'], 'api.run-comparer', {'board': board, 'lens': LENS, 'skip': []})
        assert compared == pair, (compared, pair)
        after_pair = view(ready, mods, board)
        standings = ok(ready, mods['ranking'], 'api.standings', {'ranking': current['ranking'],
            'lens': rank_lens, 'k': 20})
        assert_first_comparison(after_pair['order'], standings, pairs[0], items)
        later = ok(ready, mods['ranking'], 'api.next-pairs', {'ranking': current['ranking'],
            'lens': rank_lens, 'taker': voice, 'count': 20})
        assert pair not in [row['id'] for row in later], later  # F-RNK-1: an answered pair does not return
        second = later[0]['id']
        script(ready, mods, 'careful', agent_input(ready, mods, second), 'a')
        returned = ok(ready, mods['triage'], 'api.run-comparer', {'board': board, 'lens': LENS, 'skip': []})
        assert_next_comparer(pair, second, returned)
        effort = next(row['id'] for row in current['dimensions'] if row['name'] == 'effort')
        effort_args = {'board': board, 'subject': items[0], 'dimension': effort}
        effort_first = call(ready, mods['triage'], 'api.run-rater', effort_args)
        assert effort_first == {'err': 'refused'}, effort_first
        todos = ok(ready, mods['attitudes'], 'api.current', {'space': SPACE,
            'kinds': [f"{mods['rating']['identity']}#rating.todo"], 'subjects': None})
        effort_ask = agent_input(ready, mods, todos[-1]['subject'])
        script(ready, mods, 'careful', effort_ask, '2')
        ok(ready, mods['triage'], 'api.run-rater', effort_args)
        current = view(ready, mods, board)
        ranking_prior_rows = ok(ready, mods['ranking'], 'api.inspect',
            {'ranking': current['ranking'], 'target': items[0], 'lens': rank_lens})
        assert_ranking_prior(ranking_prior_rows, triage_name, ranking_name, current['scale'])  # F-RNK-1
        for _ in range(10):
            tested = call(ready, mods['triage'], 'api.test-top', {'board': board})
            if 'ok' in tested:
                break
            assert tested == {'err': 'not_granted'}, tested
            approve(ready, mods)
        current = view(ready, mods, board)
        assert current['order'] and current['tested'], current  # F-TOP-1
        tested = current['tested'][0]
        question = next(row for row in ok(ready, mods['deliberation'], 'api.list', {'space': SPACE})
                        if row['id'] == tested['question'])
        root = question['roots'][0]
        draft = ok(ready, mods['deliberation'], 'api.stance', {'space': SPACE, 'node': root,
            'per-mille': 700, 'basis': 'opinion', 'mode': 'draft'})
        ok(ready, mods['attitudes'], 'owner.confirm', {'space': SPACE,
            'decisions': [{'id': draft, 'action': 'confirm', 'value': None}]})
        ok(ready, mods['triage'], 'api.test-top', {'board': board})
        current = view(ready, mods, board)
        assert_rating_and_carried(ok(ready, mods['rating'], 'api.inspect', {'scale': current['scale'],
            'subject': items[0], 'dimension': dim}), current['carried'], items[0], tested['subject'],
            current['scale'], tested['question'])
        assert_answer(current['tested'], tested['subject'], tested['question'])
        tool_order = ok(ready, mods['triage'], 'api.read-order', {'board': board})
        assert_tool_order(current['order'], tool_order)
        assert any(row['subject'] == tested['subject'] and row['holds-up'] is not None
                   for row in current['tested']), current['tested']  # F-TOP-2
        holds = next(row['id'] for row in current['dimensions'] if row['name'] == 'holds up')
        details = ok(ready, mods['rating'], 'api.inspect', {'scale': current['scale'],
            'subject': tested['subject'], 'dimension': holds})
        assert_rating_hold(details, triage_name, mods['rating']['identity'], tested['question'])  # F-TOP-4
        assert current['triage-voice'] == f'agent:{triage_name}'
        assert view(ready, mods, board)['items'] == current['items']  # saved board reads the same
        stop(process)
        process = None
        process, restarted, restarted_mods = start(mode, home)
        assert {name: mod['identity'] for name, mod in restarted_mods.items()} == {
            name: mod['identity'] for name, mod in mods.items()}
        assert all(mod['change'] == 'unchanged' for mod in restarted_mods.values()), restarted_mods
        after_restart = view(restarted, restarted_mods, board)
        assert after_restart['items'] == current['items']
        assert after_restart['order'] == current['order']
        assert after_restart['tested'] == current['tested']  # F-ITM-1, F-TOP-2: host restart kept the board
        restarted_tool_order = ok(restarted, restarted_mods['triage'], 'api.read-order', {'board': board})
        assert_tool_order(after_restart['order'], restarted_tool_order)
        assert restarted_tool_order == tool_order
        if mode == 'per-mod':
            voice = next(row['voice'] for row in details if row['state'] == 'stated'
                         and row['voice'].endswith(f'/for:{triage_name}'))
            titles = {row['subject']: row['title'] for row in current['items']}
            check_page(restarted_mods, tested['subject'], voice, tested['question'],
                       [row['subject'] for row in current['order']],
                       [titles[row['subject']] for row in current['order']])
        print(f'{mode}: {triage_name}, {ranking_name}, board {board}, pair {pair}')
        return ready, mods
    finally:
        if process is not None and process.poll() is None:
            stop(process)


def kept_local_board():
    """A board written by current main's local triage survives an update on one home."""
    assert OLD_TRIAGE is not None
    with tempfile.TemporaryDirectory(prefix='triage-s652-kept-', dir=ROOT.parent) as name:
        home = Path(name)
        process, ready, mods = start('local', home, [*FOLDERS[:-1], OLD_TRIAGE])
        try:
            args = {'space': 's652-kept', 'source': 'before.md',
                    'markdown': '- Repair bridge\n- Restore lights\n',
                    'rater-profile': 'careful', 'comparer-profile': 'careful', 'deliberation-roles': []}
            for _ in range(10):
                result = call(ready, mods['triage'], 'api.open-board', args)
                if 'ok' in result:
                    break
                assert result == {'err': 'not_granted'}, result
                for row in ok(ready, mods['attitudes'], 'owner.access', {'space': 's652-kept'}):
                    ok(ready, mods['attitudes'], 'owner.approve', {'space': 's652-kept',
                       'identity': row['identity'], 'reads': row['declared-reads'], 'writes': row['declared-writes']})
            board = result['ok']
            for _ in range(10):
                if ok(ready, mods['triage'], 'api.continue-import', {'board': board}):
                    break
            before = view(ready, mods, board)
            assert len(before['items']) == 2, before
            items = [row['subject'] for row in before['items']]
            for role in ok(ready, mods['attitudes'], 'api.roles', {'space': 's652-kept'}):
                ok(ready, mods['attitudes'], 'owner.enable-role', {'space': 's652-kept',
                    'identity': role['identity'], 'name': role['name'], 'enabled': True})
            dimension = next(row['id'] for row in before['dimensions'] if row['name'] == 'importance')
            assert call(ready, mods['triage'], 'api.run-rater', {'board': board,
                'subject': items[0], 'dimension': dimension}) == {'err': 'refused'}
            todos = ok(ready, mods['attitudes'], 'api.current', {'space': 's652-kept',
                'kinds': [f"{mods['rating']['identity']}#rating.todo"], 'subjects': None})
            assert todos, todos
            script(ready, mods, 'careful', agent_input(ready, mods, todos[0]['subject']), '8')
            ok(ready, mods['triage'], 'api.run-rater', {'board': board,
                'subject': items[0], 'dimension': dimension})
            before = view(ready, mods, board)
            voice = ok(ready, mods['ranking'], 'api.role-voice',
                {'ranking': before['ranking'], 'role': 'comparer-careful', 'profile': 'careful'})
            pairs = ok(ready, mods['ranking'], 'api.next-pairs', {'ranking': before['ranking'],
                'lens': {'voices': [], 'basis': 'both', 'weights': []}, 'taker': voice, 'count': 20})
            assert pairs, pairs
            script(ready, mods, 'careful', agent_input(ready, mods, pairs[0]['id']), 'a')
            ok(ready, mods['triage'], 'api.run-comparer', {'board': board, 'lens': LENS, 'skip': []})
            for _ in range(10):
                tested = call(ready, mods['triage'], 'api.test-top', {'board': board})
                if 'ok' in tested:
                    break
                assert tested == {'err': 'not_granted'}, tested
                for row in ok(ready, mods['attitudes'], 'owner.access', {'space': 's652-kept'}):
                    ok(ready, mods['attitudes'], 'owner.approve', {'space': 's652-kept',
                       'identity': row['identity'], 'reads': row['declared-reads'], 'writes': row['declared-writes']})
            before = view(ready, mods, board)
            assert before['tested'], before
            question = next(row for row in ok(ready, mods['deliberation'], 'api.list', {'space': 's652-kept'})
                            if row['id'] == before['tested'][0]['question'])
            draft = ok(ready, mods['deliberation'], 'api.stance', {'space': 's652-kept',
                'node': question['roots'][0], 'per-mille': 700, 'basis': 'opinion', 'mode': 'draft'})
            ok(ready, mods['attitudes'], 'owner.confirm', {'space': 's652-kept',
                'decisions': [{'id': draft, 'action': 'confirm', 'value': None}]})
            ok(ready, mods['triage'], 'api.test-top', {'board': board})
            before = view(ready, mods, board)
            assert before['order'] and before['ratings'] and before['carried'], before
            stop(process)
            process = None
            process, restarted, updated = start('local', home)
            assert updated['triage']['change'] == 'update', updated['triage']
            assert all(row['change'] == 'unchanged' for name, row in updated.items() if name != 'triage'), updated
            assert updated['triage']['identity'] == mods['triage']['identity'] == 'local/triage'
            after = view(restarted, updated, board)
            assert after['items'] == before['items'], (before, after)
            assert after['order'] == before['order'], (before, after)
            # S660 adds explanatory values to a rating row; the kept rating
            # fields still describe the person's original board unchanged.
            assert [{key: value for key, value in row.items()
                     if key not in ('own-value', 'unlocked-value')}
                    for row in after['ratings']] == before['ratings'], (before, after)
            assert all(row['unlocked-value'] == 0 for row in after['ratings']), after['ratings']
            assert after['carried'] == before['carried'], (before, after)
            print(f'local kept board: {board}, order and carried values retained')
        finally:
            if process is not None and process.poll() is None:
                stop(process)


if __name__ == '__main__':
    with built_inputs():
        exercise('shared')
        exercise('per-mod')
        kept_local_board()

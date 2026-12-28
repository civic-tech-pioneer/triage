"""Served S632 proof: page and tool status, done filtering, source integrity (TECHNICAL 6)."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve, call  # noqa: E402
from regress_S610_read_order import tool  # noqa: E402


def raw_tool(url, token, name, args):
    request = urllib.request.Request(url, json.dumps({
        'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
        'params': {'name': f'triage_api_{name}', 'arguments': args},
    }).encode(), headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'})
    try:
        response = urllib.request.urlopen(request)
        return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def tool_write(preview, name, args):
    request = urllib.request.Request(preview['mcp']['url'], json.dumps({
        'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
        'params': {'name': f'triage_api_{name}', 'arguments': args},
    }).encode(), headers={'Authorization': f"Bearer {preview['mcp']['token']}", 'Content-Type': 'application/json'})
    response = json.load(urllib.request.urlopen(request))
    result = response['result']
    assert result.get('isError') is False, result

from regress_S613_judge import approve  # noqa: E402
from regress_S285_slow_agent import input_for, script  # noqa: E402


def ok(preview, name, args):
    result = call(preview, 'triage', name, args)
    assert 'ok' in result, (name, result)
    return result['ok']


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s632-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        source = tmp / 'source.md'
        source.write_bytes(b'## Alpha\nprivate body\n\n## Beta\nother body\n')
        original = source.read_bytes()
        preview = serve(tmp, env)
        try:
            args = {'space': 's632', 'source': 'source.md', 'markdown': original.decode(),
                    'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            for _ in range(10):
                opened = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                assert opened.get('err') == 'not_granted', opened
                approve(preview, 's632')
            board = opened['ok']
            approve(preview, 's632')
            before = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            subjects = [item['subject'] for item in before['items']]
            assert len(subjects) == 2, before
            first = subjects[0]
            assert all(item['status'] is None for item in before['items'])
            assert all(row['status'] is None for row in tool(preview, 'read-order', {'board': board}))
            for dimension in before['dimensions']:
                if dimension['name'] in ('importance', 'urgency', 'effort'):
                    ok(preview, 'api.rate', {'board': board, 'subject': first, 'dimension': dimension['id'], 'milli': 7000 if dimension['name'] != 'effort' else 2000})
            for _ in range(20):
                scored = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
                if any(row['subject'] == first for row in scored['order']):
                    break
            assert any(row['subject'] == first for row in scored['order']), scored['order']  # F-ITM-8: prior survives done
            for _ in range(10):
                tested = call(preview, 'triage', 'api.test-top', {'board': board})
                if 'ok' in tested:
                    break
                assert tested.get('err') == 'not_granted', tested
                approve(preview, 's632')
            assert 'ok' in tested, tested
            before_done = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            original_rating = next(row for row in before_done['ratings'] if row['subject'] == first)
            assert any(row['subject'] == first or row.get('other') == first for row in before_done['work']), before_done['work']  # P1.4
            original_question = next((row['question'] for row in before_done['tested'] if row['subject'] == first), None)
            assert original_question, before_done['tested']
            ok(preview, 'api.set-status', {'board': board, 'subject': first, 'status': 'start-requested'})
            started = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            by_page = next(item['status'] for item in started['items'] if item['subject'] == first)
            assert by_page['value'] == 'start-requested' and by_page['by'] == 'page' and by_page['at'] > 0, by_page  # F-ITM-8
            tool_write(preview, 'set-status', {'board': board, 'subject': first, 'status': 'in-progress'})
            in_progress = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            by_agent = next(item['status'] for item in in_progress['items'] if item['subject'] == first)
            assert by_agent['value'] == 'in-progress' and by_agent['by'].startswith('agent:') and by_agent['at'] >= by_page['at'], by_agent  # F-ITM-8
            rows = tool(preview, 'read-order', {'board': board})
            assert next(row for row in rows if row['subject'] == first)['status'] == 'in-progress', rows  # F-OUT-3
            tool_write(preview, 'set-status', {'board': board, 'subject': first, 'status': 'done'})
            done = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            assert next(item for item in done['items'] if item['subject'] == first)['status']['value'] == 'done'
            assert first not in [row['subject'] for row in done['order']]
            assert first not in [row['subject'] for row in done['work']]
            assert first not in [row.get('other') for row in done['work']]  # P1.5: both sides of work filter
            assert first not in [row['subject'] for row in done['tested']]
            assert first not in [row['subject'] for row in tool(preview, 'read-order', {'board': board})]
            assert call(preview, 'triage', 'api.set-status', {'board': board, 'subject': 'foreign', 'status': 'done'}) == {'err': 'item_not_on_board'}
            other_args = {**args, 'source': 'other.md', 'markdown': '## Gamma\nother board\n'}
            other_board = ok(preview, 'api.open-board', other_args)
            foreign = ok(preview, 'api.get', {'board': other_board, 'lens': {'population': 'people-first'}})['items'][0]['subject']
            assert call(preview, 'triage', 'api.set-status', {'board': board, 'subject': foreign, 'status': 'done'}) == {'err': 'item_not_on_board'}  # F-ITM-8: another board
            assert call(preview, 'triage', 'api.set-status', {'board': board, 'subject': first, 'status': 'blocked'}) == {'err': 'unknown_status'}
            ok(preview, 'api.reload', {'board': board, 'markdown': '## Beta\nother body\n'})
            gone = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            assert next(item for item in gone['items'] if item['subject'] == first)['gone'] is True
            ok(preview, 'api.reload', {'board': board, 'markdown': original.decode()})
            assert next(item for item in ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['items'] if item['subject'] == first)['status']['value'] == 'done'
            ok(preview, 'api.set-status', {'board': board, 'subject': first, 'status': 'none'})
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == first)['status'] is None
            restored = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            assert any(row['subject'] == first for row in restored['order']), restored['order']
            assert next(row['question'] for row in restored['tested'] if row['subject'] == first) == original_question  # F-TOP-3
            deadline = time.monotonic() + 2
            while next(row for row in restored['ratings'] if row['subject'] == first) != original_rating and time.monotonic() < deadline:
                time.sleep(.05)
                restored = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            assert next(row for row in restored['ratings'] if row['subject'] == first) == original_rating  # P1.4: score is kept
            assert next(item for item in restored['items'] if item['subject'] == first)['status'] is None
            assert next(item for item in restored['items'] if item['subject'] == first)['set-back']['by'] == 'page'
            # F1.6: send the real write through tokens that cannot reach the function.
            write = {'board': board, 'subject': first, 'status': 'done'}
            base = preview['mcp']['url'].rsplit('/', 1)[0]
            code, body = raw_tool(preview['mcp']['url'], 'wt_not-a-live-token', 'set-status', write)
            assert code == 401, (code, body)
            code, body = raw_tool(base + '/s632-limited', preview['mcp']['token'], 'set-status', write)
            assert code == 403 and 'another toolset' in body['error']['message'], (code, body)
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == first)['status'] is None
            # F1.1/F1.2/F1.3: done frees a top place and leaves moves and comparer work.
            five = {'space': 's632', 'source': 'five.md', 'markdown': '- Alpha\n- Beta\n- Gamma\n- Delta\n- Epsilon\n',
                    'rater-profile': None, 'comparer-profile': 'careful', 'deliberation-roles': []}
            for _ in range(10):
                opened = call(preview, 'triage', 'api.open-board', five)
                if 'ok' in opened:
                    break
                assert opened.get('err') == 'not_granted', opened
                approve(preview, 's632')
            five_board = opened['ok']
            approve(preview, 's632')
            for _ in range(15):
                if ok(preview, 'api.continue-import', {'board': five_board}):
                    break
            five_view = ok(preview, 'api.get', {'board': five_board, 'lens': {'population': 'people-first'}})
            subjects = [item['subject'] for item in five_view['items']]
            assert len(subjects) == 5, subjects
            for dimension in five_view['dimensions']:
                if dimension['name'] in ('importance', 'urgency', 'effort'):
                    for index, subject in enumerate(subjects):
                        ok(preview, 'api.rate', {'board': five_board, 'subject': subject, 'dimension': dimension['id'],
                            'milli': 2000 if dimension['name'] == 'effort' else 9000 - index * 1000})
            for _ in range(20):
                five_view = ok(preview, 'api.get', {'board': five_board, 'lens': {'population': 'people-first'}})
                if len(five_view['order']) >= 5:
                    break
            assert [row['subject'] for row in five_view['order']] == subjects, five_view['order']
            for _ in range(10):
                tested = call(preview, 'triage', 'api.test-top', {'board': five_board})
                if 'ok' in tested:
                    break
                assert tested.get('err') == 'not_granted', tested
                approve(preview, 's632')
            assert 'ok' in tested, tested
            before_status = ok(preview, 'api.get', {'board': five_board, 'lens': {'population': 'people-first'}})
            assert {row['subject'] for row in before_status['tested']} == set(subjects[:3]), before_status['tested']
            done_subject = subjects[1]
            assert any(row.get('other') == done_subject for row in before_status['work']), before_status['work']  # P1.5: pair-side work exists before done
            tool_write(preview, 'set-status', {'board': five_board, 'subject': done_subject, 'status': 'done'})
            assert call(preview, 'triage', 'api.run-rater', {'board': five_board, 'subject': done_subject, 'dimension': five_view['dimensions'][0]['id']}) == {'err': 'item_done'}  # P1.6
            import time
            for _ in range(20):
                five_view = ok(preview, 'api.get', {'board': five_board, 'lens': {'population': 'people-first'}})
                if subjects[3] in {row['subject'] for row in five_view['tested']}:
                    break
                time.sleep(.5)
            top = [row['subject'] for row in five_view['order']][:3]
            questioned = {row['subject'] for row in five_view['tested']}
            assert subjects[3] in top and subjects[3] in questioned, (top, questioned)  # F1.1
            assert all(done_subject not in (row['subject'], row.get('other')) for row in five_view['work']), five_view['work']  # P1.5
            active_order = [row['subject'] for row in five_view['order']]
            moved = call(preview, 'triage', 'api.move-item', {'board': five_board,
                'subject': active_order[-2], 'before': active_order[-1], 'after': ''})
            assert 'ok' in moved, moved  # F1.2
            rank_lens = {'voices': [], 'basis': 'both', 'weights': []}
            pairs = call(preview, 'ranking', 'api.next-pairs', {'ranking': five_view['ranking'],
                'lens': rank_lens, 'taker': 'agent:local/ranking/comparer-careful/careful', 'count': 50})['ok']
            assert any(done_subject in (pair['a'], pair['b']) for pair in pairs), pairs
            active = [pair['id'] for pair in pairs if done_subject not in (pair['a'], pair['b'])]
            compared = call(preview, 'triage', 'api.run-comparer', {'board': five_board,
                'lens': {'population': 'people-first'}, 'skip': active})
            assert compared == {'err': 'no-pair'}, compared  # F1.3
            # F2.1: the only active pair lies beyond the first 20 ranking offers.
            nine = {**five, 'source': 'nine.md', 'markdown': ''.join(f'- Item {i}\n' for i in range(9))}
            nine_board = ok(preview, 'api.open-board', nine)
            approve(preview, 's632')
            for _ in range(15):
                if ok(preview, 'api.continue-import', {'board': nine_board}):
                    break
            nine_view = ok(preview, 'api.get', {'board': nine_board, 'lens': {'population': 'people-first'}})
            nine_subjects = [item['subject'] for item in nine_view['items']]
            assert len(nine_subjects) == 9, nine_subjects
            nine_pairs = call(preview, 'ranking', 'api.next-pairs', {'ranking': nine_view['ranking'],
                'lens': rank_lens, 'taker': 'agent:local/ranking/comparer-careful/careful', 'count': 100})['ok']
            assert len(nine_pairs) > 20, nine_pairs
            active_pair = nine_pairs[-1]
            active_subjects = {active_pair['a'], active_pair['b']}
            assert active_subjects <= set(nine_subjects), active_pair
            for subject in nine_subjects:
                if subject not in active_subjects:
                    tool_write(preview, 'set-status', {'board': nine_board, 'subject': subject, 'status': 'done'})
            nine_view = ok(preview, 'api.get', {'board': nine_board, 'lens': {'population': 'people-first'}})
            nine_pairs = call(preview, 'ranking', 'api.next-pairs', {'ranking': nine_view['ranking'],
                'lens': rank_lens, 'taker': 'agent:local/ranking/comparer-careful/careful', 'count': 100})['ok']
            active = [pair['id'] for pair in nine_pairs if pair['a'] in active_subjects and pair['b'] in active_subjects]
            assert active and [pair['id'] for pair in nine_pairs].index(active[0]) >= 20, nine_pairs
            roles = call(preview, 'attitudes', 'api.roles', {'space': 's632'})['ok']
            comparer_role = next(role for role in roles if role['name'] == 'comparer-careful')
            enabled = call(preview, 'attitudes', 'owner.enable-role', {'space': 's632',
                'identity': comparer_role['identity'], 'name': comparer_role['name'], 'enabled': True})
            assert 'ok' in enabled, enabled
            script(preview, 'careful', input_for(preview, active[0], False), 'a')
            compared = call(preview, 'triage', 'api.run-comparer', {'board': nine_board,
                'lens': {'population': 'people-first'}, 'skip': []})
            assert compared == {'ok': active[0]}, (compared, [pair['id'] for pair in nine_pairs].index(active[0]))
            assert source.read_bytes() == original  # F-ITM-3
            print('S632: page and tool status, done, reload, refusal, source: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=30)


if __name__ == '__main__':
    main()

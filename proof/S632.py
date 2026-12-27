"""Served S632 proof: page and tool status, done filtering, source integrity (TECHNICAL 6)."""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import urllib.error
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve, call  # noqa: E402
from regress_S610_read_order import tool  # noqa: E402


def tool_write(preview, name, args):
    request = urllib.request.Request(preview['mcp']['url'], json.dumps({
        'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
        'params': {'name': f'triage_api_{name}', 'arguments': args},
    }).encode(), headers={'Authorization': f"Bearer {preview['mcp']['token']}", 'Content-Type': 'application/json'})
    response = json.load(urllib.request.urlopen(request))
    result = response['result']
    assert result.get('isError') is False, result

from regress_S613_judge import approve  # noqa: E402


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
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == first)['status'] == 'none'
            restored = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            assert any(row['subject'] == first for row in restored['order']), restored['order']
            assert next(row['question'] for row in restored['tested'] if row['subject'] == first) == original_question  # F-TOP-3
            request = urllib.request.Request(preview['mcp']['url'], json.dumps({
                'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
                'params': {'name': 'triage_api_status-not-in-toolset', 'arguments': {'board': board, 'subject': first, 'status': 'done'}},
            }).encode(), headers={'Authorization': f"Bearer {preview['mcp']['token']}", 'Content-Type': 'application/json'})
            try:
                denied = json.load(urllib.request.urlopen(request))
                assert 'error' in denied or denied.get('result', {}).get('isError'), denied
            except urllib.error.HTTPError as error:
                assert error.code in (400, 403, 404), error.code
            # F-ITM-8: the host refuses a function absent from the token's toolset.
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == first)['status'] == 'none'
            assert source.read_bytes() == original  # F-ITM-3
            print('S632: page and tool status, done, reload, refusal, source: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=30)


if __name__ == '__main__':
    main()

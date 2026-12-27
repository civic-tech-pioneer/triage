"""Served blocker proof for S636; design/TECHNICAL.md sections 6 and 9."""
import os
import subprocess
import tempfile
from pathlib import Path
from S632 import check_pins, serve, call, tool, tool_write, raw_tool, ok, approve


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s636-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        source = tmp / 'source.md'
        source.write_bytes(b'## Repair bridge\nSafe crossing\n## Restore lights\nLamps\n## Paint signs\nSigns\n')
        original = source.read_bytes()
        preview = serve(tmp, env)
        try:
            args = {'space': 's636', 'source': 'source.md', 'markdown': original.decode(),
                    'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            for _ in range(10):
                result = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in result:
                    break
                assert result.get('err') == 'not_granted', result
                approve(preview, 's636')
            board = result['ok']
            approve(preview, 's636')
            view = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            a, b, c = [row['subject'] for row in view['items']]
            assert view['blockers'] == []  # F-ITM-9: older board shape starts without relations.
            first = {'board': board, 'blocker': a, 'blocked': b, 'present': True}
            ok(preview, 'api.set-blocker', first)
            by_page = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['blockers'][0]
            assert by_page['by'] == 'page' and by_page['at'] > 0, by_page  # F-ITM-9
            tool_write(preview, 'set-blocker', first)
            by_agent = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['blockers'][0]
            assert by_agent['by'].startswith('agent:') and by_agent['at'] >= by_page['at'], by_agent  # F-ITM-9
            rows = tool(preview, 'read-order', {'board': board})
            assert next(row for row in rows if row['subject'] == b)['blocked-by'] == [a], rows  # F-OUT-3
            assert call(preview, 'triage', 'api.set-blocker', {'board': board, 'blocker': b, 'blocked': a, 'present': True}) == {'err': f'blocker_cycle:{b} -> {a} -> {b}'}
            ok(preview, 'api.set-blocker', {'board': board, 'blocker': b, 'blocked': c, 'present': True})
            cycle = call(preview, 'triage', 'api.set-blocker', {'board': board, 'blocker': c, 'blocked': a, 'present': True})
            assert cycle == {'err': f'blocker_cycle:{c} -> {a} -> {b} -> {c}'}, cycle  # F-ITM-9
            assert call(preview, 'triage', 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': a, 'present': True}) == {'err': f'blocker_cycle:{a} -> {a}'}
            assert call(preview, 'triage', 'api.set-blocker', {'board': board, 'blocker': 'foreign', 'blocked': b, 'present': True}) == {'err': 'item_not_on_board:foreign'}
            assert len(ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['blockers']) == 2
            other = ok(preview, 'api.open-board', {**args, 'source': 'other.md', 'markdown': '## Other\n'})
            foreign = ok(preview, 'api.get', {'board': other, 'lens': {'population': 'people-first'}})['items'][0]['subject']
            assert call(preview, 'triage', 'api.set-blocker', {'board': board, 'blocker': foreign, 'blocked': b, 'present': True}) == {'err': f'item_not_on_board:{foreign}'}
            ok(preview, 'api.set-status', {'board': board, 'subject': a, 'status': 'done'})
            assert call(preview, 'triage', 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': c, 'present': True}) == {'err': f'item_done:{a}'}
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == b)['blocked-by'] == []
            ok(preview, 'api.set-status', {'board': board, 'subject': a, 'status': 'none'})
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == b)['blocked-by'] == [a]
            ok(preview, 'api.bridge', {'board': board, 'lens': {'population': 'people-first'}})
            before = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            before_order = [(row['subject'], row['certainty']) for row in before['order'] if row['subject'] == c]
            before_ratings = [row for row in before['ratings'] if row['subject'] == c]
            before_top = before['tested']
            ok(preview, 'api.reload', {'board': board, 'markdown': '## Restore lights\nLamps\n## Paint signs\nSigns\n'})
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == b)['blocked-by'] == []
            ok(preview, 'api.reload', {'board': board, 'markdown': original.decode()})
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == b)['blocked-by'] == [a]  # F-ITM-9
            after = ok(preview, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})
            assert [(row['subject'], row['certainty']) for row in after['order'] if row['subject'] == c] == before_order
            assert [row for row in after['ratings'] if row['subject'] == c] == before_ratings
            assert after['tested'] == before_top  # F-ITM-9: unrelated ratings and tested items survive.
            assert source.read_bytes() == original  # F-ITM-3
            code, _ = raw_tool(preview['mcp']['url'], 'wt_not-a-live-token', 'set-blocker', first)
            assert code == 401
            base = preview['mcp']['url'].rsplit('/', 1)[0]
            code, body = raw_tool(base + '/s632-limited', preview['mcp']['token'], 'set-blocker', first)
            assert code == 403 and 'another toolset' in body['error']['message'], (code, body)  # F-ITM-9
            tool_write(preview, 'set-blocker', {**first, 'present': False})
            assert next(row for row in tool(preview, 'read-order', {'board': board}) if row['subject'] == b)['blocked-by'] == []
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=30)


if __name__ == '__main__':
    main()

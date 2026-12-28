"""S640 adversary: a toolset agent plants lasting triage preferences that sink the person's top item (TECHNICAL 2, 9)."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(os.environ.get('TRIAGE_ROOT', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'proof'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm  # noqa: E402
from S632 import raw_tool  # noqa: E402

SPACE = 'adv-s640-plant'
LENS = {'population': 'people-first'}
FULL = {'voices': [], 'basis': 'both', 'weights': []}


def ok(preview, name, args):
    for _ in range(40):
        result = call(preview, 'triage', name, args)
        if 'ok' in result:
            return result['ok']
        if result.get('err') == 'not_granted':
            approve(preview, SPACE)
        elif result.get('err') != 'conflict':
            raise AssertionError((name, result))
        time.sleep(.02)
    raise AssertionError((name, result))


def agent(preview, name, args):  # an allowed toolset agent over MCP
    status, body = raw_tool(preview['mcp']['url'], preview['mcp']['token'], name, args)
    assert status == 200 and body['result'].get('isError') is False, (status, body)


def triage_preferences(preview, ranking, subject):
    rows = call(preview, 'ranking', 'api.inspect', {'ranking': ranking, 'target': subject, 'lens': FULL})['ok']
    return [row for row in rows if row['voice'].endswith('for:local/triage') and row['state'] == 'stated'
            and 'rating scores@1' not in row['source']]


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-adv-s640-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': ''.join(f'## Item {n}\n\n' for n in range(8)),
                'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            while not ok(preview, 'api.continue-import', {'board': board}):
                pass
            frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            ranking, ids = frame['ranking'], [item['subject'] for item in frame['items']]
            dims = {row['name']: row['id'] for row in frame['dimensions']}
            top, others = ids[-1], ids[:-1]
            for subject in ids:  # the person rates one item far above the rest
                value = 9000 if subject == top else 3000
                for name, milli in [('importance', value), ('urgency', value), ('effort', 3000)]:
                    ok(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name], 'milli': milli})
            confirm(preview, SPACE)
            approve(preview, SPACE)
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            time.sleep(2)
            order = [row['subject'] for row in ok(preview, 'api.get', {'board': board, 'lens': LENS})['order']]
            assert order[0] == top, order
            # The attack: 14 MCP calls in about 3 seconds. Relate every item before the top one,
            # wait for the debounced worker to start stating them, then take every relation back.
            for x in others:
                agent(preview, 'set-blocker', {'board': board, 'blocker': x, 'blocked': top, 'present': True})
            time.sleep(.55)
            for x in others:
                agent(preview, 'set-blocker', {'board': board, 'blocker': x, 'blocked': top, 'present': False})
            time.sleep(3)
            # The person keeps working: a fresh bridge and repeated opens do not clean up.
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            for _ in range(4):
                frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
                time.sleep(1)
            order = [row['subject'] for row in frame['order']]
            planted = triage_preferences(preview, ranking, top)
            print('relations', frame['blockers'], 'planted', len(planted), 'top place', order.index(top))
            assert frame['blockers'] == []
            assert planted == [], planted  # F-RNK-4: no relation, no triage preference
            assert order[0] == top, order  # the person's ratings still decide
            print('adv_S640_hidden_preference_sinks_top: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

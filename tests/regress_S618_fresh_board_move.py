"""S618 outcome 1: on a new, unscored board, a confirmed move is the people-first order (C-pf-rank)."""
import os, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(os.environ.get('TRIAGE_ROOT', Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm, ok  # noqa: E402

SPACE = 's618-fresh-move'


def retry(preview, name, args):
    for _ in range(10):
        value = call(preview, 'triage', name, args)
        if 'ok' in value:
            return value['ok']
        assert value.get('err') == 'not_granted', (name, value)
        approve(preview, SPACE)
    raise AssertionError((name, value))


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s618-fresh-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            board = retry(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': '- Alpha\n- Beta\n- Gamma\n- Delta\n', 'rater-profile': None,
                'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            for _ in range(10):
                if retry(preview, 'api.continue-import', {'board': board}):
                    break
            lens = {'population': 'people-first'}
            a, b, c, d = [row['subject'] for row in retry(preview, 'api.get', {'board': board, 'lens': lens})['items']]
            # The person drags Gamma between Alpha and Beta, then Alpha between Gamma and Beta.
            retry(preview, 'api.move-item', {'board': board, 'subject': c, 'before': a, 'after': b})
            confirm(preview, SPACE)
            first = retry(preview, 'api.get', {'board': board, 'lens': lens})
            first_order = [row['subject'] for row in first['order']]
            assert first_order.index(a) < first_order.index(c) < first_order.index(b), first_order  # F-AGT-2
            remaining = [subject for subject in first_order if subject != a]
            before = c
            after = remaining[remaining.index(before) + 1]
            retry(preview, 'api.move-item', {'board': board, 'subject': a, 'before': before, 'after': after})
            confirm(preview, SPACE)
            view = retry(preview, 'api.get', {'board': board, 'lens': lens})
            second_order = [row['subject'] for row in view['order']]
            assert second_order.index(before) < second_order.index(a) < second_order.index(after), second_order  # F-AGT-2
            shown = [row['subject'] for row in view['order']] + [
                row['subject'] for row in view['items'] if row['subject'] not in {r['subject'] for r in view['order']}]
            # The board shows ranking's people-first order of the confirmed relations.
            ranked = [row['subject'] for row in ok(preview, 'ranking', 'api.order', {'ranking': view['ranking'],
                'lens': {'voices': ['people-first'], 'basis': 'both', 'weights': []}})]
            placed = [s for s in ranked if s in (a, b, c)]
            assert [s for s in shown if s in placed] == placed, (shown, ranked)  # F-AGT-2
            assert {r['subject'] for r in view['order']} >= set(placed), view['order']  # not "not placed yet"
            print('regress_S618_fresh_board_move: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

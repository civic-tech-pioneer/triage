"""Served S618 correction journey on CI-pinned providers; no live agent or key."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm, ok  # noqa: E402


def retry(preview, space, name, args):
    for _ in range(10):
        value = call(preview, 'triage', name, args)
        if 'ok' in value:
            return value['ok']
        assert value.get('err') == 'not_granted', (name, value)
        approve(preview, space)
    raise AssertionError((name, value))


def board_view(preview, space, board):
    return retry(preview, space, 'api.get', {'board': board, 'lens': {'population': 'people-first'}})


def main():
    check_pins()
    folder = ROOT.parent / '.s618-run'
    if folder.exists():
        raise RuntimeError(f'previous S618 run still exists: {folder}')
    folder.mkdir()
    env = dict(os.environ, WATANE_HOME=str(folder / 'home'))
    preview = None
    try:
        preview = serve(folder, env)
        space = 's618-corrections'
        source = '- Alpha\n- Beta\n- Gamma\n'
        board = retry(preview, space, 'api.open-board', {'space': space, 'source': 'plan.md',
            'markdown': source, 'rater-profile': None, 'comparer-profile': None,
            'deliberation-roles': []})
        approve(preview, space)
        for _ in range(10):
            if ok(preview, 'triage', 'api.continue-import', {'board': board}):
                break
        initial = board_view(preview, space, board)
        assert initial['population'] == 'people-first', initial  # F-AGT-2
        assert initial['ranking-review-unavailable'], initial  # F-AGT-3: pinned ranking refuses self
        assert any(row['source'] == 'rating' for row in initial['work']), initial  # F-AGT-3
        a, b, c = [row['subject'] for row in initial['items']]
        retry(preview, space, 'api.move-item', {'board': board, 'subject': c,
            'before': a, 'after': b})
        drafts = confirm(preview, space)
        assert len([row for row in drafts if row['kind'].endswith('ranking.prefer')]) == 2, drafts  # F-AGT-2
        moved = board_view(preview, space, board)
        assert [row['subject'] for row in moved['order']].index(c) < [row['subject'] for row in moved['order']].index(b), moved
        retry(preview, space, 'api.pin', {'board': board, 'subject': b, 'pinned': True})
        drafts = confirm(preview, space)
        assert any(row['kind'].endswith('ranking.pin') for row in drafts), drafts  # F-AGT-2
        retry(preview, space, 'api.reload', {'board': board, 'markdown': source + '- Delta\n'})
        for _ in range(10):
            if ok(preview, 'triage', 'api.continue-import', {'board': board}):
                break
        pinned = board_view(preview, space, board)
        assert pinned['order'][0]['subject'] == b, pinned  # F-AGT-2: new item below pin
        retry(preview, space, 'api.pin', {'board': board, 'subject': b, 'pinned': False})
        confirm(preview, space)
        unpinned = board_view(preview, space, board)
        assert unpinned['order'][0]['subject'] != b, unpinned  # F-AGT-2
        dimension = next(row['id'] for row in unpinned['dimensions'] if row['name'] == 'importance')
        retry(preview, space, 'api.rate', {'board': board, 'subject': a, 'dimension': dimension, 'milli': 9000})
        drafts = confirm(preview, space)
        assert any(row['kind'].endswith('rating.score') for row in drafts), drafts  # F-TOP-4
        cells = ok(preview, 'rating', 'api.cells', {'scale': unpinned['scale'],
            'lens': {'population': 'people-first', 'basis': 'both'}})
        assert any(row['subject'] == a and row['dimension'] == dimension and row['mean'] == 9
                   and row['decided-by'] == 'people' for row in cells), cells  # F-AGT-2
        print('S618 proof: ok (pinned providers, default, move, pin, unpin, score, refused review)')
    finally:
        if preview is not None:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(folder / 'triage')],
                           env=env, capture_output=True)
        shutil.rmtree(folder)


if __name__ == '__main__':
    main()

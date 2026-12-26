"""Served S618 correction journey on CI-pinned providers; no live agent or key."""
import os
import shutil
import subprocess
import sys
import time
sys.dont_write_bytecode = True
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
        else:
            raise AssertionError('initial import did not finish')
        initial = board_view(preview, space, board)
        assert initial['population'] == 'people-first', initial  # F-AGT-2
        assert any(row['source'] == 'rating' for row in initial['work']), initial  # F-AGT-3
        a, b, c = [row['subject'] for row in initial['items']]
        assert not initial['order'], initial  # F-AGT-2: unscored items stay unplaced
        assert not initial['tested'], initial  # F-TOP-1: no unsolicited top questions
        # Give all three items stated scores so the correction remains visible
        # after a later pin is removed.
        for subject, milli, effort in ((a, 7000, 2000), (b, 5000, 4000), (c, 3000, 6000)):
            for dimension in initial['dimensions']:
                retry(preview, space, 'api.rate', {'board': board, 'subject': subject,
                    'dimension': dimension['id'],
                    'milli': effort if dimension['name'] == 'effort' else milli})
        for _ in range(20):
            placed = board_view(preview, space, board)
            if len(placed['order']) == 3:
                break
            time.sleep(0.25)
        else:
            raise AssertionError(('scored board not placed', placed))
        retry(preview, space, 'api.move-item', {'board': board, 'subject': c,
            'before': a, 'after': b})
        relations = ok(preview, 'ranking', 'api.inspect', {'ranking': placed['ranking'],
            'target': placed['ranking'], 'lens': {'voices': [], 'basis': 'both', 'weights': []}})
        assert len([row for row in relations if row['voice'] == 'self' and row['state'] == 'stated']) >= 2, relations  # F-AGT-2
        drafts = ok(preview, 'attitudes', 'api.drafts', {'space': space})
        assert not any(row['kind'].endswith('ranking.prefer') for row in drafts), drafts
        moved = board_view(preview, space, board)
        assert [row['subject'] for row in moved['order']] == [a, c, b], moved
        retry(preview, space, 'api.pin', {'board': board, 'subject': b, 'pinned': True})
        drafts = ok(preview, 'attitudes', 'api.drafts', {'space': space})
        assert not any(row['kind'].endswith('ranking.pin') for row in drafts), drafts  # F-AGT-2
        retry(preview, space, 'api.reload', {'board': board, 'markdown': source + '- Delta\n'})
        for _ in range(10):
            if ok(preview, 'triage', 'api.continue-import', {'board': board}):
                break
        else:
            raise AssertionError('reload import did not finish')
        pinned = board_view(preview, space, board)
        delta = next(row['subject'] for row in pinned['items'] if row['title'] == 'Delta')
        assert pinned['order'][0]['subject'] == b, pinned  # F-AGT-2: new item below pin
        assert delta not in [row['subject'] for row in pinned['order']], pinned
        visible = [row['subject'] for row in pinned['order']] + [
            row['subject'] for row in pinned['items'] if row['subject'] not in {entry['subject'] for entry in pinned['order']}]
        assert visible.index(delta) > visible.index(b), visible
        retry(preview, space, 'api.pin', {'board': board, 'subject': b, 'pinned': False})
        unpinned = board_view(preview, space, board)
        assert [row['subject'] for row in unpinned['order'] if row['subject'] in (a, b, c)] == [a, c, b], unpinned  # F-AGT-2
        dimension = next(row['id'] for row in unpinned['dimensions'] if row['name'] == 'importance')
        retry(preview, space, 'api.rate', {'board': board, 'subject': a, 'dimension': dimension, 'milli': 9000})
        before_cells = ok(preview, 'rating', 'api.cells', {'scale': unpinned['scale'],
            'lens': {'population': 'people-first', 'basis': 'both'}})
        assert any(row['subject'] == a and row['dimension'] == dimension and row['mean'] == 9
                   and row['decided-by'] == 'people' for row in before_cells), before_cells  # F-TOP-4: direct score counts
        drafts = ok(preview, 'attitudes', 'api.drafts', {'space': space})
        assert not any(row['kind'].endswith('rating.score') for row in drafts), drafts
        cells = ok(preview, 'rating', 'api.cells', {'scale': unpinned['scale'],
            'lens': {'population': 'people-first', 'basis': 'both'}})
        assert any(row['subject'] == a and row['dimension'] == dimension and row['mean'] == 9
                   and row['decided-by'] == 'people' for row in cells), cells  # F-AGT-2
        without_a = '- Beta\n- Gamma\n- Delta\n'
        retry(preview, space, 'api.reload', {'board': board, 'markdown': without_a})
        for _ in range(10):
            if retry(preview, space, 'api.continue-import', {'board': board}):
                break
        removed = board_view(preview, space, board)
        assert not any(row['subject'] == a for row in removed['carried']), removed  # F1.2: gone scored item retracts
        retry(preview, space, 'api.reload', {'board': board, 'markdown': without_a + '- Echo\n'})
        for _ in range(10):
            if retry(preview, space, 'api.continue-import', {'board': board}):
                break
        assert any(row['title'] == 'Echo' for row in board_view(preview, space, board)['items'])
        print('S618 proof: ok (pinned providers, default, move, pin, unpin, score, rating worklist)')
    finally:
        if preview is not None:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(folder / 'triage')],
                           env=env, capture_output=True)
        shutil.rmtree(folder)


if __name__ == '__main__':
    main()

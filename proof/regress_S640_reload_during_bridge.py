"""S640: removing a source item during a bridge cannot leave its triage preference behind (TECHNICAL 9)."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proof'))
from adv_S640_hidden_preference_sinks_top import (  # noqa: E402
    LENS, SPACE, agent, ok, triage_preferences,
)
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, confirm  # noqa: E402


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s640-reload-bridge-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            full = '## Repair bridge\n\n## Restore lights\n\n'
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'reload.md',
                'markdown': full, 'rater-profile': None, 'comparer-profile': None,
                'deliberation-roles': []})
            approve(preview, SPACE)
            while not ok(preview, 'api.continue-import', {'board': board}):
                pass
            frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            blocker, top = [item['subject'] for item in frame['items']]
            dims = {row['name']: row['id'] for row in frame['dimensions']}
            for subject, value in ((blocker, 3000), (top, 9000)):
                for name, milli in (('importance', value), ('urgency', value), ('effort', 3000)):
                    ok(preview, 'api.rate', {'board': board, 'subject': subject,
                        'dimension': dims[name], 'milli': milli})
            confirm(preview, SPACE)
            approve(preview, SPACE)
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            time.sleep(2)  # Let the initial top test finish; the race below is the relation bridge.
            agent(preview, 'set-blocker', {'board': board, 'blocker': blocker,
                'blocked': top, 'present': True})
            time.sleep(.55)
            ok(preview, 'api.reload', {'board': board, 'markdown': '## Restore lights\n\n'})
            while not ok(preview, 'api.continue-import', {'board': board}):
                pass
            ok(preview, 'api.bridge', {'board': board, 'lens': LENS})
            for _ in range(20):
                frame = ok(preview, 'api.get', {'board': board, 'lens': LENS})
                planted = triage_preferences(preview, frame['ranking'], top)
                if not frame['blockers'] and not planted:
                    break
                time.sleep(.25)
            print('items', [(row['title'], row['gone']) for row in frame['items']],
                  'active relations', frame['blockers'], 'planted', len(planted), flush=True)
            assert frame['blockers'] == []
            assert planted == [], planted  # F-RNK-4: a removed endpoint has no surviving triage preference.
            assert frame['order'][0]['subject'] == top
            print('regress_S640_reload_during_bridge: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

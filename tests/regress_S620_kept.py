"""A pre-S620 board keeps dimensions and score after the new mod loads it (TECHNICAL 2, 4)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import regress_S345_triage_item_read as stack  # noqa: E402
from regress_S613_judge import approve, call, confirm  # noqa: E402

SPACE = 's620-kept'
LENS = {'population': 'people-first'}


def retry(preview, name, args):
    for _ in range(10):
        value = call(preview, 'triage', name, args)
        if 'ok' in value:
            return value['ok']
        assert value.get('err') == 'not_granted', (name, value)
        approve(preview, SPACE)
    raise AssertionError((name, value))


def stop(tmp, env):
    subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                   env=env, capture_output=True, check=True)


def settled(preview, board):
    previous = None
    quiet = 0
    for _ in range(40):
        drafts = confirm(preview, SPACE)
        view = retry(preview, 'api.get', {'board': board, 'lens': LENS})
        snapshot = (view['dimensions'], view['ratings'], view['order'])
        quiet = quiet + 1 if not drafts and snapshot == previous else 0
        if quiet >= 8:
            return view
        previous = snapshot
        time.sleep(.25)
    raise AssertionError('old board did not settle')


def main():
    stack.check_pins()
    old = Path(os.environ['TRIAGE_OLD_DIR']).resolve()
    with tempfile.TemporaryDirectory(prefix='triage-s620-kept-', dir=ROOT.parent) as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        stack.ROOT = old
        preview = stack.serve(tmp, env)
        try:
            board = retry(preview, 'api.open-board', {'space': SPACE, 'source': 'old.md',
                'markdown': '- Kept item\n', 'rater-profile': None,
                'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            for _ in range(10):
                if retry(preview, 'api.continue-import', {'board': board}):
                    break
            before = retry(preview, 'api.get', {'board': board, 'lens': LENS})
            assert [row['name'] for row in before['dimensions']] == ['importance', 'urgency'], before  # F-RAT-1
            subject = before['items'][0]['subject']
            for dimension in before['dimensions']:
                retry(preview, 'api.rate', {'board': board, 'subject': subject,
                    'dimension': dimension['id'], 'milli': 6000})
            before = settled(preview, board)
            assert 'effort' not in [row['name'] for row in before['dimensions']], before  # F-RAT-1
            assert before['ratings'][0]['score'] is not None, before  # F-RAT-2
            settings = (tmp / 'triage/.watane-dev.json').read_text()
            shutil.rmtree(tmp / 'triage')
            stack.ROOT = ROOT
            stack.copy_mod(ROOT, tmp / 'triage')
            (tmp / 'triage/.watane-dev.json').write_text(settings)
            output = stack.command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env)
            preview = json.loads(output.splitlines()[-1])['result']
            after = retry(preview, 'api.get', {'board': board, 'lens': LENS})
            assert after['dimensions'] == before['dimensions'], (before, after)  # F-RAT-1
            assert after['ratings'][0]['score'] == before['ratings'][0]['score'], after  # F-RAT-2
            assert after['order'] == before['order'], (before, after)  # F-RNK-1: no migration places an item
            assert after['ratings'][0]['cost'] is None, after
            print('regress_S620_kept: ok')
        finally:
            stop(tmp, env)


if __name__ == '__main__':
    main()

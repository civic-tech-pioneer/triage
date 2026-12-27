"""S640: a board made on main with effort and a blocker shows unlocked value it never states (TECHNICAL 2, 5)."""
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
from regress_S613_judge import approve, call  # noqa: E402

SPACE = 's640-kept-effort'
LENS = {'population': 'people-first'}


def ok(preview, name, args, package='triage'):
    for _ in range(20):
        result = call(preview, package, name, args)
        if 'ok' in result:
            return result['ok']
        if result.get('err') == 'not_granted':
            approve(preview, SPACE)
        elif result.get('err') != 'conflict':
            raise AssertionError((name, result))
        time.sleep(.05)
    raise AssertionError((name, result))


def main():
    stack.check_pins()
    old = Path(os.environ['TRIAGE_OLD_DIR']).resolve()  # origin/main
    with tempfile.TemporaryDirectory(prefix='triage-s640-kept-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        stack.ROOT = old
        preview = stack.serve(tmp, env)
        try:
            board = ok(preview, 'api.open-board', {'space': SPACE, 'source': 'plan.md',
                'markdown': '## Repair bridge\n\n## Restore lights\n', 'rater-profile': None,
                'comparer-profile': None, 'deliberation-roles': []})
            approve(preview, SPACE)
            while not ok(preview, 'api.continue-import', {'board': board}):
                pass
            view = ok(preview, 'api.get', {'board': board, 'lens': LENS})
            a, b = [row['subject'] for row in view['items']]
            dims = {row['name']: row['id'] for row in view['dimensions']}
            for subject, value in [(a, 3000), (b, 9000)]:
                for name, milli in [('importance', value), ('urgency', value), ('effort', 3000)]:
                    ok(preview, 'api.rate', {'board': board, 'subject': subject, 'dimension': dims[name], 'milli': milli})
            ok(preview, 'api.set-blocker', {'board': board, 'blocker': a, 'blocked': b, 'present': True})
            time.sleep(2)
            settings = (tmp / 'triage/.watane-dev.json').read_text()
            shutil.rmtree(tmp / 'triage')
            stack.copy_mod(ROOT, tmp / 'triage')
            (tmp / 'triage/.watane-dev.json').write_text(settings)
            preview = json.loads(stack.command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env).splitlines()[-1])['result']
            for _ in range(20):  # what the page does when it opens the board
                view = ok(preview, 'api.get', {'board': board, 'lens': LENS})
                time.sleep(.25)
            part = next(row for row in view['ratings'] if row['subject'] == a)
            assert part['unlocked-value'] > 0, part  # the overview reads "value 3 + unlocks 9"
            prior = next(row for row in ok(preview, 'api.standings', {'ranking': view['ranking'],
                'lens': {'voices': [], 'basis': 'both', 'weights': []}, 'k': 0}, 'ranking') if row['subject'] == a)
            print('order:', [row['title'] for row in view['order']], 'prior:', prior['prior-milli'], prior['prior-source'])
            assert '+ unlocks' in prior['prior-source'], prior  # F-RNK-4, F-OUT-2: what is shown is what counts
            print('regress_S640_kept_effort_board_stale: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()

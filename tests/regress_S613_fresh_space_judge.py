"""Review F1.1: the page's fresh-space judge retry path."""
import os
import subprocess
import time
from pathlib import Path
from regress_S613_judge import (ROOT, check_pins, serve, run_dir, call, ok, approve,
    board, view, test_top, roots, impressions, confirm)

SPACE = 's613-fresh-judge'

def main():
    check_pins()
    with run_dir() as directory:
        env = dict(os.environ, WATANE_HOME=str(Path(directory) / 'home'))
        env['SYSTEM_ONE_MOD_DIR'] = str(Path(os.environ.get('PROVIDERS_DIR', ROOT.parent)) / 'system-one' / 'fake')
        previous = os.environ.get('SYSTEM_ONE_MOD_DIR')
        os.environ['SYSTEM_ONE_MOD_DIR'] = env['SYSTEM_ONE_MOD_DIR']
        try:
            preview = serve(Path(directory), env)
        finally:
            if previous is None:
                os.environ.pop('SYSTEM_ONE_MOD_DIR', None)
            else:
                os.environ['SYSTEM_ONE_MOD_DIR'] = previous
        try:
            ident = board(preview, SPACE, ['judge'])
            items = [row['subject'] for row in view(preview, ident)['items']]
            for first, second in zip(items, items[1:]):
                ok(preview, 'triage', 'api.prefer', {'board': ident, 'a': first, 'b': second, 'choice': 'a'})
                confirm(preview, SPACE)
            for dimension in view(preview, ident)['dimensions']:
                if dimension['name'] in ('importance', 'urgency'):
                    ok(preview, 'triage', 'api.rate', {'board': ident, 'subject': items[3],
                        'dimension': dimension['id'], 'milli': 4000})
                    confirm(preview, SPACE)
            for _ in range(8):
                confirm(preview, SPACE)
            test_top(preview, ident, SPACE)
            assert view(preview, ident)['tested'], 'Test the top should open the questions'
            names = {r['name'] for r in ok(preview, 'attitudes', 'api.roles', {'space': SPACE})}
            assert {'judge-claim', 'judge-edge'} <= names, names
            for name in ('judge-claim', 'judge-edge'):
                ok(preview, 'attitudes', 'owner.enable-role', {
                    'space': SPACE, 'identity': 'local/deliberation', 'name': name, 'enabled': True})
            tested = view(preview, ident)['tested']
            # The page asks the person to use Test the top again; triage owns the questions.
            test_top(preview, ident, SPACE)
            for row in tested:
                root = roots(preview, SPACE, row['question'])[0]
                for _ in range(360):
                    if impressions(preview, SPACE, row['question'], root):
                        break
                    time.sleep(0.25)
                assert impressions(preview, SPACE, row['question'], root), row
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(Path(directory) / 'triage')],
                           env=env, capture_output=True)

if __name__ == '__main__':
    main()

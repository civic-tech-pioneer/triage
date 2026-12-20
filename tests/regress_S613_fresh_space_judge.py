"""Review F1.1: the page's fresh-space judge retry path."""
import os
import subprocess
from pathlib import Path
from regress_S613_judge import (ROOT, check_pins, serve, run_dir, call, ok, approve,
    board, view, test_top, roots, impressions)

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
            test_top(preview, ident, SPACE)
            names = {r['name'] for r in ok(preview, 'attitudes', 'api.roles', {'space': SPACE})}
            assert {'judge-claim', 'judge-edge'} <= names, names
            for name in ('judge-claim', 'judge-edge'):
                ok(preview, 'attitudes', 'owner.enable-role', {
                    'space': SPACE, 'identity': 'local/deliberation', 'name': name, 'enabled': True})
            tested = view(preview, ident)['tested']
            for row in tested:  # "save their governance in Deliberation to retry Jev"
                saved = call(preview, 'deliberation', 'api.govern', {'space': SPACE, 'question': row['question'],
                    'budget': None, 'roles': None, 'judges': None, 'muted': None})
                assert 'ok' in saved, f'the person cannot save governance of a triage-opened question: {saved}'
            # then: every tested root gets a deliberation.impression within 90 s
            for row in tested:
                root = roots(preview, SPACE, row['question'])[0]
                assert impressions(preview, SPACE, row['question'], root), row
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(Path(directory) / 'triage')],
                           env=env, capture_output=True)

if __name__ == '__main__':
    main()

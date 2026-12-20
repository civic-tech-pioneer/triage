"""Review F1.2: unchecking Judge before reload must match the page promise."""
import os
import subprocess
from pathlib import Path
import regress_S613_judge as R

def main():
    R.check_pins()
    with R.run_dir() as directory:
        env = dict(os.environ, WATANE_HOME=str(Path(directory) / 'home'))
        env['SYSTEM_ONE_MOD_DIR'] = str(Path(os.environ.get('PROVIDERS_DIR', R.ROOT.parent)) / 'system-one' / 'fake')
        previous = os.environ.get('SYSTEM_ONE_MOD_DIR')
        os.environ['SYSTEM_ONE_MOD_DIR'] = env['SYSTEM_ONE_MOD_DIR']
        try:
            preview = R.serve(Path(directory), env)
        finally:
            if previous is None:
                os.environ.pop('SYSTEM_ONE_MOD_DIR', None)
            else:
                os.environ['SYSTEM_ONE_MOD_DIR'] = previous
        try:
            space = 's613-reload-judge'
            ident = R.board(preview, space, ['judge'], '- A\n- B\n')
            again = R.board(preview, space, [], '- A\n- B\n')  # Judge unchecked, "Open or reload file"
            assert again == ident
            roles = R.view(preview, ident)['deliberation-roles']
            assert 'judge' not in roles, roles  # F-AGT-1, TECHNICAL 9.4
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(Path(directory) / 'triage')],
                           env=env, capture_output=True)

if __name__ == '__main__':
    main()

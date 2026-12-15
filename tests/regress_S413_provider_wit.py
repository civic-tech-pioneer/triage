"""S413-2 AC2: the provider-interface check names the provider whose copy drifted, and only it.

Copies triage, refreshes the copy from pinned providers, then changes deliberation's interface:
the check exits 1 with only its DRIFT line. It refreshes again, probes a changed wasi-clocks
copy, and checks for exit 0 after restoring it. Then it changes an expected pin and checks for
exit 2. Needs provider checkouts beside triage (or
PROVIDERS_DIR) and the pinned watane-dev on PATH. CI runs it in provider-wit.yml.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the mod folder
ROOT = Path(__file__).resolve().parent.parent
IGNORE = shutil.ignore_patterns('.git', 'target', 'node_modules', 'logic.wasm')


def check(folder, env, *args):
    done = subprocess.run([sys.executable, str(folder / 'scripts/provider_wit.py'), *args], env=env, text=True, capture_output=True)
    return done.returncode, done.stdout + done.stderr


def main():
    env = dict(os.environ, PROVIDERS_DIR=os.environ.get('PROVIDERS_DIR', str(ROOT.parent)))
    failures = []
    with tempfile.TemporaryDirectory(prefix='triage-s413-') as tmp:
        copy = Path(tmp) / 'triage'
        shutil.copytree(ROOT, copy, ignore=IGNORE)
        # Normalize the copy to the providers currently checked out beside this repo.
        code, out = check(copy, env, '--write')
        if code != 0:
            failures.append(f'baseline refresh: exit {code}, want 0\n{out}')
        wit = copy / 'wit/deps/deliberation/deliberation.wit'
        source = wit.read_text()
        assert source.count('claim-id: async func') == 1
        wit.write_text(source.replace('claim-id: async func', 'claim-id-drifted: async func', 1))
        code, out = check(copy, env)
        drifted = [line for line in out.splitlines() if 'DRIFT in' in line]
        if code != 1:
            failures.append(f'drifted copy: exit {code}, want 1\n{out}')
        if drifted != [line for line in drifted if 'DRIFT in wit/deps/deliberation (deliberation.wit)' in line] or not drifted:
            failures.append(f'drifted copy: want one DRIFT line naming wit/deps/deliberation, got\n{out}')
        code, out = check(copy, env, '--write')
        if code != 0:
            failures.append(f'refresh: exit {code}, want 0\n{out}')
        clocks = copy / 'wit/deps/wasi-clocks/clocks.wit'
        original_clocks = clocks.read_text()
        clocks.write_text(original_clocks + '\n// S547 drift probe\n')
        code, out = check(copy, env)
        drifted = [line for line in out.splitlines() if 'DRIFT in' in line]
        if code != 1 or len(drifted) != 1 or 'DRIFT in wit/deps/wasi-clocks' not in drifted[0]:
            failures.append(f'wasi-clocks drift: want one wasi-clocks DRIFT line, got exit {code}\n{out}')
        clocks.write_text(original_clocks)
        code, out = check(copy, env)
        if code != 0:
            failures.append(f'after wasi-clocks restore: exit {code}, want 0\n{out}')
        # S477 AC1 (#118): a different pin cannot silently compare moving provider main.
        manifest = copy / '.github/workflows/provider-wit.yml'
        pinned = manifest.read_text()
        manifest.write_text(re.sub(r'(?<=PIN_ATTITUDES: )[0-9a-f]{40}', '0' * 40, pinned, count=1))
        code, out = check(copy, env)
        if code != 2 or 'expected pinned commit' not in out:
            failures.append(f'wrong pin: exit {code}, want 2 and pinned-commit error\n{out}')
    for failure in failures:
        print('FAIL', failure)
    print('regress_S413_provider_wit:', 'FAIL' if failures else 'ok')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())

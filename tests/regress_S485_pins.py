"""S485-1 AC1/AC2: local proof pin and destination errors name an actionable fix."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # importing the local helper must not dirty the checkout
sys.path.insert(0, str(ROOT / 'scripts'))
import provider_pins  # noqa: E402


def run(script, *args, env=None):
    return subprocess.run([sys.executable, str(ROOT / script), *map(str, args)],
                          env=env, text=True, capture_output=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / 'missing'
        env = dict(os.environ, PROVIDERS_DIR=str(empty))
        for script in ('tests/regress_S345_large_board.py', 'tests/regress_S345_triage_item_read.py'):
            result = run(script, env=env)
            output = result.stdout + result.stderr
            assert result.returncode != 0 and 'attitudes: expected pinned commit' in output, (script, output)
            assert 'Traceback' not in output, (script, output)
            wrong = run(script, env=dict(env, ATTITUDES_MOD_DIR=str(ROOT)))
            output = wrong.stdout + wrong.stderr
            assert wrong.returncode != 0 and 'attitudes: expected pinned commit' in output, (script, output)
            assert 'got no checkout' not in output and 'Traceback' not in output, (script, output)
        destination = Path(tmp) / 'occupied'
        destination.mkdir()
        (destination / 'existing').touch()
        result = run('scripts/provider_pins.py', destination)
        output = result.stdout + result.stderr
        assert result.returncode != 0 and 'empty' in output.lower(), output
        assert 'Traceback' not in output, output
        workspace = Path(tmp) / 'workspace'
        (workspace / 'triage').mkdir(parents=True)
        with patch.object(provider_pins, 'pins', return_value={}), patch.object(provider_pins, 'checked'):
            provider_pins.materialize(workspace)  # CI checks out triage here before materializing providers.
    print('regress_S485_pins: ok')


if __name__ == '__main__':
    main()

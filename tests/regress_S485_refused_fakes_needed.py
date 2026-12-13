"""regress_S485_refused_fakes_needed: every fake in a refusal contract is reached (#101 P1.1).

Slow: removes each fake and runs the contract; no single normal run shows which fakes are unused.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
FILES = ['prior-refused', 'choose-prior-refused', 'top-rate-refused']

def main():
    unreached = []
    with tempfile.TemporaryDirectory() as tmp:
        mod = Path(tmp) / 'triage'
        shutil.copytree(ROOT, mod, ignore=shutil.ignore_patterns('.git', 'node_modules', 'target', 'ui-src'))
        for f in FILES:
            orig = json.loads((ROOT / 'tests' / f'{f}.json').read_text())
            for prov, calls in orig['fakes'].items():
                for call in calls:
                    d = json.loads(json.dumps(orig)); del d['fakes'][prov][call]
                    for p in (mod / 'tests').glob('*'): p.unlink()
                    (mod / 'tests' / f'{f}.json').write_text(json.dumps(d))
                    env = {**os.environ, 'WATANE_HOME': str(Path(tmp) / 'home')}
                    if subprocess.run(['watane-dev', 'test', '--dir', str(mod)], capture_output=True, env=env).returncode == 0:
                        unreached.append(f'{f}: {prov} {call}')
    if unreached:
        sys.exit('unreached fakes:\n' + '\n'.join(unreached))
    print('regress_S485_refused_fakes_needed: ok')

main()

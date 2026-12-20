"""S607 spike (throwaway, never merged): the S597 slow proof with per-call traces.

Runs the S597 page import fresh, after 4 and after 16 populated spaces, on instrumented copies of
triage and the pinned providers (spike/s607.rs timers), and prints every mod's span table after
each import. Skips the pin check: the providers are pinned commits plus the timers only.
usage: PROVIDERS_DIR=<instrumented pins> python3 spike/s607_probe.py [steps, default 0,4,16]
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
import regress_S597_import_slope as s597
from regress_S345_triage_item_read import call, serve

HIJACK = {'triage': ('api.get', lambda v: {'board': v, 'lens': {'population': 'both'}}),
          'attitudes': ('api.get', lambda v: {'id': v}),
          'rating': ('api.get', lambda v: {'scale': v}),
          'ranking': ('api.standings', lambda v: {'ranking': v, 'lens': {'voices': [], 'basis': 'both', 'weights': []}, 'k': 0}),
          'deliberation': ('api.list', lambda v: {'space': v})}


def find_trace(value):
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            found = find_trace(item)
            if found is not None:
                return found
        return None
    if isinstance(value, str):
        if value.startswith('S607TRACE'):
            return json.loads(value[9:])
        try:
            return find_trace(json.loads(value))
        except ValueError:
            return None
    return None


def traces(preview, value):
    out = {}
    for package, (name, args) in HIJACK.items():
        reply = call(preview, package, name, args(value))
        found = find_trace(reply)
        out[package] = found if found is not None else {'unreadable': str(reply)[:300]}
    return out


def main():
    steps = [int(n) for n in (sys.argv[1] if len(sys.argv) > 1 else '0,4,16').split(',')]
    results = {}
    with tempfile.TemporaryDirectory(prefix='triage-s607-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            populated = 0
            for target in steps:
                for n in range(populated + 1, target + 1):
                    space = f's607-other-{n}'
                    s597.board(preview, space, f'{space}-thirty.md', 30)
                    s597.board(preview, space, f'{space}-ten.md', 10)
                populated = target
                space = f's607-at-{target}'
                s597.board(preview, space, f'{space}-seed.md', 1)
                traces(preview, 's607-reset')
                seconds = s597.page_import(preview, env, space)
                results[target] = {'seconds': seconds, 'traces': traces(preview, 's607-trace')}
                print(f'S607 step {target} spaces: page import {seconds:.2f}s', flush=True)
                print('S607JSON ' + json.dumps({target: results[target]}), flush=True)
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()

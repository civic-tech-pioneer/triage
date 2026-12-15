#!/usr/bin/env python3
"""S413: checks (or, with --write, refreshes) triage's copies of its providers' WIT under wit/deps/.

design/TECHNICAL.md section 6, "Provider interfaces", owns it. The copies must be what
`watane-dev add <provider folder>` writes from each pinned provider checkout
(materialized by scripts/provider_pins.py) with the watane-dev on PATH, the version triage's CI pins. The script
works on copies in a temporary folder, so no checkout changes unless --write is given:

1. copies triage, each mod triage needs directly or through another provider, and the agent mock
   (../agentic-harness/mock, which stands in for mods:agent as in the S345 and S355 tests);
2. empties triage's dependency copies except watane-host, then gives every copy
   the pinned watane-dev host interface (what `watane-dev new` writes), since
   `watane-dev add` refuses two copies of it that differ;
3. runs `watane-dev add` for each provider, providers first, ending with triage's own;
4. compares the result with triage's wit/deps/ and deps.json, and names each provider that differs.

Exit 0: every copy matches. Exit 1: drift, one line per provider. Exit 2: the check could not run.
Environment: PROVIDERS_DIR (default: the folder holding this checkout); its pinned
agentic-harness/mock is the agent provider.
"""
import sys
# The local provider_pins import must not leave __pycache__ in a mod checkout.
sys.dont_write_bytecode = True

import argparse
import filecmp
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import provider_pins

ROOT = Path(__file__).resolve().parent.parent
IGNORE = shutil.ignore_patterns('.git', 'target', 'node_modules', 'logic.wasm', '.watane-dev.json')
IMPORT = re.compile(r'^\s*import\s+mods:([a-z0-9-]+)/', re.M)


class Failed(Exception):
    """The check could not run (exit 2), as opposed to a drifted copy (exit 1)."""


def providers(folder):
    """The mods a mod imports in its wit/world.wit, sorted."""
    return sorted(set(IMPORT.findall((folder / 'wit/world.wit').read_text())))


def watane_dev(*args, cwd, env):
    done = subprocess.run(['watane-dev', *args, '--json'], cwd=cwd, env=env, text=True, capture_output=True)
    lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
    reply = json.loads(lines[-1]) if lines else {}
    if done.returncode or not reply.get('ok'):
        raise Failed(f'watane-dev {" ".join(args)} in {cwd.name}: {(done.stdout + done.stderr).strip()[-1500:]}')
    return reply


def source_of(name, base, mock):
    folder = mock if name == 'agent' else base / name
    if not (folder / 'wit/world.wit').is_file():
        raise Failed(f'provider {name}: no checkout at {folder} (wit/world.wit missing)')
    return folder


def stage(work, base, mock):
    """Copies triage and every provider it needs into work; returns name -> its copy."""
    copies = {'triage': work / 'triage'}
    shutil.copytree(ROOT, copies['triage'], ignore=IGNORE)
    for dependency in (copies['triage'] / 'wit/deps').iterdir():
        if dependency.name != 'watane-host':
            shutil.rmtree(dependency)
    todo = providers(copies['triage'])
    while todo:
        name = todo.pop()
        if name in copies:
            continue
        copies[name] = work / name
        shutil.copytree(source_of(name, base, mock), copies[name], ignore=IGNORE)
        todo += providers(copies[name])
    return copies


def host_wit(work, env):
    """The host interface the pinned watane-dev writes into a new mod."""
    watane_dev('new', 'host-probe', cwd=work, env=env)
    return (work / 'host-probe/wit/deps/watane-host/host.wit').read_text()


def refresh(copies, env, host):
    # The agent mock carries the host accounts extension and its WASI types.
    # `add` compares a provider's dependency package as a whole, so stage that
    # same host package for every mod before walking the graph.
    agent_deps = copies['agent'] / 'wit/deps'
    for folder in copies.values():
        deps = folder / 'wit/deps'
        copy = deps / 'watane-host/host.wit'
        if copy.parent.is_dir():
            copy.write_text(host)
            if deps != agent_deps:
                shutil.copy(agent_deps / 'watane-host/accounts.wit', copy.parent / 'accounts.wit')
        for wasi in agent_deps.glob('wasi-*'):
            if not (deps / wasi.name).exists():
                shutil.copytree(wasi, deps / wasi.name)
    # Providers may carry copies from an earlier release. Recreate every copy from the
    # pinned graph so `add` never compares a refreshed package with a stale dependency.
    for folder in copies.values():
        for copy in (folder / 'wit/deps').iterdir():
            if not copy.name.startswith(('watane-', 'wasi-')):
                shutil.rmtree(copy)
    done = set()

    def add_all(name):
        if name in done:
            return
        done.add(name)
        for provider in providers(copies[name]):
            add_all(provider)
            watane_dev('add', str(copies[provider]), cwd=copies[name], env=env)

    add_all('triage')


def differences(fresh, ours):
    """Paths under wit/deps/ (and deps.json) that differ between two triage folders."""
    found = []
    left, right = fresh / 'wit/deps', ours / 'wit/deps'
    names = sorted({p.name for p in left.iterdir()} | {p.name for p in right.iterdir()})
    for name in names:
        a, b = left / name, right / name
        if not a.is_dir() or not b.is_dir():
            found.append((name, 'missing in ' + ('wit/deps (refresh adds it)' if a.is_dir() else 'the refresh (stale copy)')))
            continue
        files = sorted({p.name for p in a.iterdir()} | {p.name for p in b.iterdir()})
        changed = [f for f in files if not (a / f).is_file() or not (b / f).is_file() or not filecmp.cmp(a / f, b / f, shallow=False)]
        if changed:
            found.append((name, ', '.join(changed)))
    if json.loads((fresh / 'deps.json').read_text()) != json.loads((ours / 'deps.json').read_text()):
        found.append(('deps.json', 'its provider list'))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--write', action='store_true', help="refresh triage's wit/deps/ and deps.json in place")
    args = parser.parse_args()
    base = Path(os.environ.get('PROVIDERS_DIR', ROOT.parent)).resolve()
    mock = base / 'agentic-harness/mock'
    try:
        provider_pins.checked(base)
    except ValueError as error:
        print(f'provider-wit: could not check: {error}', file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix='triage-provider-wit-') as tmp:
        work = Path(tmp)
        env = dict(os.environ, WATANE_HOME=str(work / 'home'))  # never the real home
        (work / 'home').mkdir()
        try:
            copies = stage(work, base, mock)
            refresh(copies, env, host_wit(work, env))
        except Failed as error:
            print(f'provider-wit: could not check: {error}', file=sys.stderr)
            return 2
        fresh = copies['triage']
        found = differences(fresh, ROOT)
        if args.write:
            shutil.rmtree(ROOT / 'wit/deps')
            shutil.copytree(fresh / 'wit/deps', ROOT / 'wit/deps')
            shutil.copy(fresh / 'deps.json', ROOT / 'deps.json')
            for name, what in found:
                print(f'provider-wit: refreshed {name}: {what}')
            return 0
    version = subprocess.run(['watane-dev', '--version'], text=True, capture_output=True).stdout.strip()
    for name, what in found:
        where = name if name == 'deps.json' else f'wit/deps/{name}'
        origin = f'the host interface of {version}' if name == 'watane-host' else f'{name} pin, with {version}'
        print(f'provider-wit: DRIFT in {where} ({what}): not what `watane-dev add` writes from {origin}; '
              'refresh with scripts/provider_wit.py --write')
    if found:
        return 1
    print(f'provider-wit: ok ({version}; {len(copies) - 1} providers)')
    return 0


if __name__ == '__main__':
    sys.exit(main())

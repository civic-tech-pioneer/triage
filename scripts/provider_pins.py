#!/usr/bin/env python3
"""Materialize the provider commits pinned in provider-wit.yml (TECHNICAL 6)."""
import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / '.github/workflows/provider-wit.yml'
NAMES = ('attitudes', 'rating', 'ranking', 'deliberation', 'system-one', 'agentic-harness', 'gateway', 'vault')
PIN = re.compile(r'^  PIN_([A-Z_]+): ([0-9a-f]{40})$', re.M)


def pins():
    found = {name.lower().replace('_', '-'): sha for name, sha in PIN.findall(WORKFLOW.read_text())}
    if set(found) != set(NAMES):
        raise ValueError(f'provider pins must name exactly {", ".join(NAMES)}')
    return found


def checked(base):
    """Require every checkout at the exact pinned revision; no moving main fallback."""
    checked_paths({name: base / name for name in NAMES})


def checked_paths(folders):
    """Check explicit paths, including local proof overrides, against the shared pins."""
    for name, sha in pins().items():
        folder = folders[name]
        result = subprocess.run(['git', '-C', str(folder), 'rev-parse', 'HEAD'], text=True, capture_output=True)
        if result.returncode or result.stdout.strip() != sha:
            raise ValueError(f'{name}: expected pinned commit {sha} at {folder}, got {result.stdout.strip() or "no checkout"}; run scripts/provider_pins.py <dir> in an empty directory, then set PROVIDERS_DIR=<dir> for the proof')
        dirty = subprocess.run(['git', '-C', str(folder), 'status', '--porcelain'], text=True, capture_output=True, check=True)
        if dirty.stdout.strip():
            raise ValueError(f'{name}: pinned checkout at {folder} has local changes; use a clean checkout')


def materialize(base):
    # CI checks out triage in this parent before creating the provider siblings.
    if base.exists() and not base.is_dir():
        raise ValueError(f'{base} is not a directory; use an empty provider directory')
    if base.exists() and any(entry.name != 'triage' for entry in base.iterdir()):
        raise ValueError(f'{base} is not empty; use an empty provider directory')
    base.mkdir(parents=True, exist_ok=True)
    for name, sha in pins().items():
        folder = base / name
        if folder.exists():
            raise ValueError(f'{folder} already exists; use an empty provider directory')
        url = f'https://github.com/civic-tech-pioneer/{name}.git'
        subprocess.run(['git', 'init', '-q', str(folder)], check=True)
        subprocess.run(['git', '-C', str(folder), 'remote', 'add', 'origin', url], check=True)
        subprocess.run(['git', '-C', str(folder), 'fetch', '-q', '--depth', '1', 'origin', sha], check=True)
        subprocess.run(['git', '-C', str(folder), 'checkout', '-q', '--detach', 'FETCH_HEAD'], check=True)
    checked(base)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='empty parent directory for pinned provider checkouts')
    args = parser.parse_args()
    try:
        materialize(args.directory.resolve())
    except ValueError as error:
        parser.exit(2, f'provider pins: {error}\n')
    print('provider pins: ok')


if __name__ == '__main__':
    main()

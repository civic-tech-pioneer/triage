#!/usr/bin/env python3
"""Reject fixed local capability identities in shipped logic and page source (TECHNICAL 6)."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FIXED = re.compile(r'local/(?:triage|ranking|rating|deliberation)\b')
errors = []
for path in sorted((ROOT / 'logic/src').rglob('*.rs')):
    in_test = False
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if line == '#[cfg(test)]':
            in_test = True
        if not in_test and FIXED.search(line):
            errors.append(f'{path.relative_to(ROOT)}:{number}: fixed local capability identity')
        if in_test and line == '}':
            in_test = False
for path in sorted((ROOT / 'ui-src/src').rglob('*')):
    if path.suffix not in ('.ts', '.tsx') or '.test.' in path.name:
        continue
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if FIXED.search(line):
            errors.append(f'{path.relative_to(ROOT)}:{number}: fixed local capability identity')
if errors:
    raise SystemExit('\n'.join(errors))
print('owned names: ok')

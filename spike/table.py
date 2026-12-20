"""S607 spike (throwaway): turns s607_probe.py's S607JSON lines into per-call tables (ms)."""
import json, sys
steps = {}
for line in open(sys.argv[1]):
    if line.startswith('S607JSON '):
        steps.update(json.loads(line[9:]))
keys = sorted(steps, key=int)
minimum = float(sys.argv[2]) if len(sys.argv) > 2 else 50
print('page import s: ' + ', '.join(f'{k} spaces {steps[k]["seconds"]:.2f}' for k in keys))
for mod in ['triage', 'attitudes', 'rating', 'ranking', 'deliberation']:
    labels = sorted({l for k in keys for l in steps[k]['traces'][mod].get('spans', {})})
    rows = []
    for label in labels:
        cells = [steps[k]['traces'][mod]['spans'].get(label, [0, 0, 0]) for k in keys]
        if max(c[1] for c in cells) < minimum:
            continue
        growth = cells[-1][1] - cells[0][1]
        rows.append((growth, label, cells))
    print(f'\n### {mod} (calls x / total ms / max ms)')
    print('| call | ' + ' | '.join(f'{k} spaces' for k in keys) + ' | growth ms | per call fresh -> last |')
    print('|---|' + '---|' * (len(keys) + 2))
    for growth, label, cells in sorted(rows, reverse=True):
        per = [c[1] / c[0] if c[0] else 0 for c in cells]
        print(f'| `{label}` | ' + ' | '.join(f'{c[0]}x / {c[1]} / {c[2]}' for c in cells)
              + f' | {growth:+d} | {per[0]:.1f} -> {per[-1]:.1f} |')

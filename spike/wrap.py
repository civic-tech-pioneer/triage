"""S607 spike (throwaway): wraps provider calls in crate::s607::time, Rust source in place.

usage: wrap.py <file.rs> <prefix>=<label-prefix> ...   e.g. rating=rating ranking_adapter=triage.ranking_adapter
Only the code before the first #[cfg(test)] is touched.
"""
import re, sys
path = sys.argv[1]
names = dict(a.split('=') for a in sys.argv[2:])
text = open(path).read()
cut = text.rfind('#[cfg(test)]\nmod tests')
head, tail = (text, '') if cut < 0 else (text[:cut], text[cut:])
pat = re.compile(r'(?<![\w:])(' + '|'.join(map(re.escape, names)) + r')::([a-z_][a-z0-9_]*)\(')
out, i = [], 0
for m in pat.finditer(head):
    if m.start() < i:
        continue
    # skip `fn` definitions and use lines
    line_start = head.rfind('\n', 0, m.start()) + 1
    if head[line_start:m.start()].lstrip().startswith(('use ', 'fn ', 'pub fn', 'async fn')):
        continue
    depth, j = 0, m.end() - 1
    while True:
        c = head[j]
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                break
        j += 1
    label = f'{names[m.group(1)]}.{m.group(2)}'
    out.append(head[i:m.start()])
    out.append(f'crate::s607::time("{label}", {head[m.start():j + 1]})')
    i = j + 1
out.append(head[i:])
open(path, 'w').write(''.join(out) + tail)

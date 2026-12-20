"""S607 spike (throwaway): wraps each `state::get(<arg>)` in crate::s607::state_get, labelled by key.

usage: wrap_state.py <file.rs> <mod-label>
"""
import re, sys
path, mod = sys.argv[1:3]
text = open(path).read()
cut = text.rfind('#[cfg(test)]\nmod tests')
head, tail = (text, '') if cut < 0 else (text[:cut], text[cut:])
out, i = [], 0
for m in re.finditer(r'(?<![\w:])state::get\(', head):
    if m.start() < i:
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
    arg = head[m.end():j].strip()
    lit = re.match(r'^"([\w-]+)', arg) or re.match(r'^&?format!\("([\w-]+)', arg)
    key = lit.group(1) if lit else 'dyn'
    out.append(head[i:m.start()])
    out.append(f'crate::s607::state_get("{mod}.state.{key}", || {head[m.start():j + 1]})')
    i = j + 1
out.append(head[i:])
open(path, 'w').write(''.join(out) + tail)
print(path, len(out) // 2, 'reads wrapped')

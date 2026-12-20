"""S607 spike (throwaway): puts a crate::s607::Guard at the top of each exported Guest fn.

usage: guard_exports.py <lib.rs> <mod-label> <hijack-fn> <hijack-arg>
The hijack fn returns Err(dump) for arg == "s607-trace" and resets for "s607-reset".
"""
import re, sys
path, mod, hijack, arg = sys.argv[1:5]
t = open(path).read()
cut = -1
h, tail = (t, '') if cut < 0 else (t[:cut], t[cut:])
blocks = [m for m in re.finditer(r'^impl ([\w:]*?)(\w+)::Guest for Mod \{|^impl (\w*Guest) for Mod \{', h, re.M)]
edits = []
for b in blocks:
    iface = b.group(2) or b.group(3).replace('Guest', '').lower() or 'api'
    depth, j = 0, b.end() - 1
    while True:
        if h[j] == '{': depth += 1
        elif h[j] == '}':
            depth -= 1
            if depth == 0: break
        j += 1
    for f in re.finditer(r'^    (?:async )?fn (\w+)\(', h[b.start():j], re.M):
        start = b.start() + f.end() - 1
        d, k = 0, start
        while True:
            if h[k] == '(': d += 1
            elif h[k] == ')':
                d -= 1
                if d == 0: break
            k += 1
        body = h.find('{\n', k)
        name = f.group(1)
        insert = f'        let _s607 = crate::s607::Guard::new("{mod}.{iface}.{name}");\n'
        if name == hijack:
            insert = (f'        if {arg}.as_str() == "s607-trace" {{ return Err(crate::s607::dump().into()); }}\n'
                      f'        if {arg}.as_str() == "s607-reset" {{ crate::s607::reset(); return Err("s607-reset".to_string().into()); }}\n') + insert
        edits.append((body + 2, insert))
for pos, ins in sorted(edits, reverse=True):
    h = h[:pos] + ins + h[pos:]
h = h.replace('wit_bindgen::generate!', 'mod s607;\nwit_bindgen::generate!', 1)
open(path, 'w').write(h + tail)
print(path, len(edits), 'guards')

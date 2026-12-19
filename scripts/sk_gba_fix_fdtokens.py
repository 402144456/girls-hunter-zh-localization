import json, re

items = json.load(open(r'D:\金手指\sk_gba_unique_clean.json', encoding='utf-8'))
tr = json.load(open(r'D:\金手指\sk_gba_tr_map.json', encoding='utf-8'))

TOK = re.compile(r'\{([0-9A-F]{2})\}')


def fd_params(s):
    out = []
    for m in TOK.finditer(s):
        if m.group(1) == 'FD':
            j = m.end()
            out.append(s[j:j + 1])
    return out


fixed = 0
for i, it in enumerate(items):
    z = tr.get(str(i))
    if not z:
        continue
    srcp = fd_params(it['text'])
    if not srcp:
        continue
    # rebuild z: after each FD token ensure the param char
    res = []
    pos = 0
    k = 0
    changed = False
    for m in TOK.finditer(z):
        res.append(z[pos:m.end()])
        pos = m.end()
        if m.group(1) == 'FD' and k < len(srcp):
            want = srcp[k]
            if z[pos:pos + 1] != want:
                res.append(want)
                changed = True
            k += 1
    res.append(z[pos:])
    if changed:
        tr[str(i)] = ''.join(res)
        fixed += 1

print('fixed entries', fixed)
json.dump(tr, open(r'D:\金手指\sk_gba_tr_map_fd.json', 'w', encoding='utf-8'), ensure_ascii=False)

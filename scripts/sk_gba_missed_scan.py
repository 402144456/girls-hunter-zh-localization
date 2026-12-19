import json, re

cm = {}
for line in open(r'D:\金手指\_fr_charmap.txt', encoding='utf-8'):
    s = line.rstrip('\n')
    if '=' not in s or s.startswith('#'):
        continue
    lhs, rhs = s.split('=', 1)
    lhs = lhs.strip()
    if not lhs.startswith("'"):
        continue
    lhs = lhs[1:]
    if lhs.endswith("'"):
        lhs = lhs[:-1]
    try:
        code = int(rhs.strip(), 16)
    except ValueError:
        continue
    cm.setdefault(code, lhs)

items = json.load(open(r'D:\金手指\sk_gba_unique_clean.json', encoding='utf-8'))
covered = set(it['text'] for it in items)
short = json.load(open(r'D:\金手指\sk_gba_short_union.json', encoding='utf-8'))
covered |= set(short.keys())

files = {
    'gh1': r'C:\Users\qiu40\Downloads\Girls Hunter Version.gba',
    'gh2': r'C:\Users\qiu40\AppData\Local\Temp\Girls Hunter 2 Version.gba',
    'gh3': r'C:\Users\qiu40\Downloads\Girls Hunter 3 Version.gba',
    'ghh': r'C:\Users\qiu40\Downloads\Girls Hunter Halloween.gba',
}

good = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,!?\'"-:;()[]/&%$+*=<>\u00e9\u00c9\u2019\u2018\u201c\u201d\u2026'

union = {}
for name, path in files.items():
    d = open(path, 'rb').read()
    buf = 0
    cnt = 0
    seen = set()
    for i in range(len(d)):
        if d[i] == 0xFF:
            seg = d[buf:i]
            if 0 < len(seg) < 300:
                s = ''.join(cm.get(x, '{%02X}' % x) for x in seg)
                if s not in covered and s not in seen:
                    letters = sum(1 for c in s if c.isascii() and c.isalpha())
                    if letters >= 6:
                        okc = sum(1 for c in s if c in good)
                        toks = len(re.findall(r'\{[0-9A-F]{2}\}', s))
                        if (okc + toks) / max(1, len(s)) >= 0.8:
                            seen.add(s)
                            union.setdefault(s, []).append(name)
            buf = i + 1
    print(name, 'candidates', len(seen))

print('union', len(union))
for k in list(union)[:40]:
    print(repr(k[:110]))
json.dump(union, open(r'D:\金手指\sk_gba_missed_union.json', 'w', encoding='utf-8'), ensure_ascii=False)

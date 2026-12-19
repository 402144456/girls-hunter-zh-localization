import json, re

cm = {}
van = {}
for line in open(r'D:\金手指\_fr_charmap.txt', encoding='utf-8'):
    s = line.rstrip('\n')
    if '=' not in s or s.startswith('#'):
        continue
    l, r = s.split('=', 1)
    l = l.strip()
    if not l.startswith("'"):
        continue
    ch = l[1:]
    if ch.endswith("'"):
        ch = ch[:-1]
    try:
        c = int(r.strip(), 16)
        van.setdefault(ch, bytes.fromhex(r.strip()))
    except ValueError:
        continue
    cm.setdefault(c, ch)

PL = {0x01: 1, 0x02: 1, 0x03: 1, 0x04: 3, 0x05: 1, 0x06: 1, 0x07: 0, 0x08: 1, 0x09: 0,
      0x0a: 0, 0x0b: 2, 0x0c: 1, 0x0d: 1, 0x0e: 1, 0x0f: 0, 0x10: 2, 0x11: 1, 0x12: 1,
      0x13: 1, 0x14: 1, 0x15: 0, 0x16: 0}


def tobytes(t):
    out = bytearray()
    i = 0
    while i < len(t):
        if t[i] == '{' and i + 3 < len(t) and t[i + 3] == '}':
            try:
                out.append(int(t[i + 1:i + 3], 16))
                i += 4
                continue
            except ValueError:
                pass
        b = van.get(t[i])
        if b is None:
            return None
        out += b
        i += 1
    return bytes(out)


def parse_units(b):
    units = []
    i = 0
    cur = bytearray()
    n = len(b)
    while i < n:
        x = b[i]
        if x == 0xFC:
            if cur:
                units.append(('text', bytes(cur))); cur = bytearray()
            s = b[i + 1] if i + 1 < n else 0
            ln = 2 + PL.get(s, 0)
            units.append(('ctrl', b[i:i + ln])); i += ln
        elif x in (0xFD, 0xF7, 0xF8, 0xF9):
            if cur:
                units.append(('text', bytes(cur))); cur = bytearray()
            units.append(('ctrl', b[i:i + 2])); i += 2
        elif x in (0xFA, 0xFB, 0xFE):
            if cur:
                units.append(('text', bytes(cur))); cur = bytearray()
            units.append(('ctrl', b[i:i + 1])); i += 1
        else:
            cur.append(x); i += 1
    if cur:
        units.append(('text', bytes(cur)))
    return units


def dec(b):
    return ''.join(cm.get(x, '{%02X}' % x) for x in b)


good = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,!?'\"-:;()[]/&%$+*=<>\u00e9\u00c9\u2019\u2018\u201c\u201d\u2026")
kana = re.compile(r'[\u3040-\u30ff]')


def looks_en(t):
    if kana.search(t):
        return False
    letters = sum(1 for ch in t if ch.isascii() and ch.isalpha())
    if letters < 2:
        return False
    ok = sum(1 for ch in t if ch in good)
    return ok / max(1, len(t)) >= 0.85


tests = json.load(open(r'D:\金手指\sk_gba_rem_fd_list.json', encoding='utf-8'))
tests += json.load(open(r'D:\金手指\sk_gba_rem_en_list.json', encoding='utf-8'))

runs = set()
cands = []
for t in tests:
    b = tobytes(t)
    if b is None:
        continue
    cands.append(t)
    for kind, payload in parse_units(b):
        if kind == 'text':
            s = dec(payload)
            if looks_en(s):
                runs.add(s)

runs = sorted(runs)
print('candidates', len(cands), 'runs', len(runs))
json.dump(cands, open(r'D:\金手指\sk_gba_rem_cands.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(runs, open(r'D:\金手指\sk_gba_rem_runs.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(runs[:10])

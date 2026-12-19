import json, sys, os

sys.path.insert(0, r'D:\金手指')
from sk_gba_encode2 import encode as encode_zh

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
    """split byte string into [('ctrl', bytes) | ('text', bytes)]"""
    units = []
    i = 0
    cur = bytearray()
    n = len(b)
    while i < n:
        x = b[i]
        if x == 0xFC:
            if cur:
                units.append(('text', bytes(cur)))
                cur = bytearray()
            s = b[i + 1] if i + 1 < n else 0
            ln = 2 + PL.get(s, 0)
            units.append(('ctrl', b[i:i + ln]))
            i += ln
        elif x in (0xFD, 0xF7, 0xF8, 0xF9):
            if cur:
                units.append(('text', bytes(cur)))
                cur = bytearray()
            units.append(('ctrl', b[i:i + 2]))
            i += 2
        elif x in (0xFA, 0xFB, 0xFE):
            if cur:
                units.append(('text', bytes(cur)))
                cur = bytearray()
            units.append(('ctrl', b[i:i + 1]))
            i += 1
        elif x == 0xFF:
            i += 1
        else:
            cur.append(x)
            i += 1
    if cur:
        units.append(('text', bytes(cur)))
    return units


def dec(b):
    return ''.join(cm.get(x, '{%02X}' % x) for x in b)


def main(src, dst):
    fc = json.load(open(r'D:\金手指\sk_gba_rem3_list.json', encoding='utf-8'))
    data = bytearray(open(src, 'rb').read())
    if len(data) < 0x2000000:
        data.extend(b'\xFF' * (0x2000000 - len(data)))

    aligned = set()
    for i in range(0, len(data) - 3, 4):
        aligned.add(data[i] | (data[i + 1] << 8) | (data[i + 2] << 16) | (data[i + 3] << 24))

    fit = reloc = skip = notfound = 0
    reloc_list = []
    seen = set()
    for t in fc:
        orig = tobytes(t)
        if orig is None:
            continue
        if orig in seen:
            continue
        seen.add(orig)
        units = parse_units(orig)
        newparts = []
        changed = False
        for kind, payload in units:
            if kind == 'ctrl':
                newparts.append(payload)
                continue
            s = dec(payload).strip()
            z = tr_by_run.get(s)
            if z:
                newparts.append(encode_zh(z))
                changed = True
            else:
                newparts.append(payload)
        if not changed:
            continue
        new = b''.join(newparts)
        if new == orig:
            continue

        pat = orig + b'\xFF'
        pos = 0
        found = False
        while True:
            p = data.find(pat, pos)
            if p < 0:
                break
            found = True
            if len(new) <= len(orig):
                data[p:p + len(new)] = new
                data[p + len(new):p + len(orig)] = b'\xFF' * (len(orig) - len(new))
                fit += 1
            else:
                if (0x08000000 + p) in aligned:
                    reloc_list.append((p, new))
                    reloc += 1
                else:
                    skip += 1
            pos = p + 1
        if not found:
            notfound += 1

    print('fit', fit, 'reloc', reloc, 'skip', skip, 'notfound_strings', notfound)

    cursor = 0x01030000
    for off, new in reloc_list:
        if cursor % 4:
            cursor += 4 - cursor % 4
        data[cursor:cursor + len(new)] = new
        data[cursor + len(new)] = 0xFF
        old = (0x08000000 + off).to_bytes(4, 'little')
        newp = (0x08000000 + cursor).to_bytes(4, 'little')
        pos = 0
        while True:
            q = data.find(old, pos)
            if q < 0:
                break
            if q % 4 == 0:
                data[q:q + 4] = newp
            pos = q + 1
        cursor += len(new) + 1

    print('cursor', hex(cursor))
    open(dst, 'wb').write(bytes(data))
    print('written', dst)


# build lookup from run text -> zh
try:
    tr_by_run = {}
    for runs_p, tr_p in ((r'D:\金手指\sk_gba_fc_runs3.json', r'D:\金手指\sk_gba_fc_runs_tr.json'),
                         (r'D:\金手指\sk_gba_fc_runs_new.json', r'D:\金手指\sk_gba_fc_runs_new_tr.json')):
        try:
            runs = json.load(open(runs_p, encoding='utf-8'))
            trr = json.load(open(tr_p, encoding='utf-8'))
            tr_by_run.update({runs[int(k)]: v for k, v in trr.items()})
        except Exception:
            pass
except Exception as e:
    print('no fc translation file', e)
    tr_by_run = {}

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
# build lookup from run text -> zh
try:
    tr_by_run = {}
    for runs_p, tr_p in ((r'D:\金手指\sk_gba_rem3_runs.json', r'D:\金手指\sk_gba_rem3_runs_tr.json'),):
        try:
            runs = json.load(open(runs_p, encoding='utf-8'))
            trr = json.load(open(tr_p, encoding='utf-8'))
            tr_by_run.update({runs[int(k)]: v for k, v in trr.items()})
        except Exception:
            pass
except Exception as e:
    print('no fc translation file', e)
    tr_by_run = {}

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

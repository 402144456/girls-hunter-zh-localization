import json, os, sys, glob

sys.path.insert(0, r'D:\金手指')
from sk_gba_encode2 import encode as encode_zh

NAMES = json.load(open(r'D:\金手指\sk_gba_names_list.json', encoding='utf-8'))

# merge name partials
TR = {}
for f in glob.glob(r'D:\金手指\sk_gba_names_partial_*.json'):
    d = json.load(open(f, encoding='utf-8'))
    for k, v in d.items():
        TR[int(k)] = v

LOOK = {}
for i, x in enumerate(NAMES):
    LOOK[(x['t'], x['s'])] = i

TABLES = [
    ('species', 0x245eeb, 11, 411),
    ('moves', 0x2470a1, 13, 354),
    ('abilities', 0x24fc4d, 13, 77),
]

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


def dec(b):
    return ''.join(cm.get(x, '{%02X}' % x) for x in b)


src = sys.argv[1]
dst = sys.argv[2]
data = bytearray(open(src, 'rb').read())

ok = skip = 0
for kind, off, stride, count in TABLES:
    for i in range(count):
        s = dec(data[off + i * stride:off + (i + 1) * stride])
        s = s.split('$')[0].strip()
        idx = LOOK.get((kind, s))
        if idx is None or idx not in TR:
            skip += 1
            continue
        zh = encode_zh(TR[idx])
        if len(zh) + 1 > stride:
            print('too long', kind, i, s, TR[idx], len(zh))
            skip += 1
            continue
        slot = zh + b'\xFF' + b'\x00' * (stride - len(zh) - 1)
        data[off + i * stride:off + (i + 1) * stride] = slot
        ok += 1

print('names patched', ok, 'skipped', skip)
open(dst, 'wb').write(bytes(data))
print('written', dst)

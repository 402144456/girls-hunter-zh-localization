import json, sys, os

sys.path.insert(0, r'D:\金手指')
from sk_gba_encode2 import encode as encode_zh

# vanilla charmap (text -> bytes) for matching the original item names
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
        b = bytes.fromhex(r.strip())
    except ValueError:
        continue
    van.setdefault(ch, b)

names = json.load(open(r'D:\金手指\sk_gba_items_list.json', encoding='utf-8'))
tr = json.load(open(r'D:\金手指\sk_gba_items_tr.json', encoding='utf-8'))

src = sys.argv[1]
dst = sys.argv[2]
data = bytearray(open(src, 'rb').read())
if len(data) < 0x2000000:
    data.extend(b'\xFF' * (0x2000000 - len(data)))

A, B = 0x3db000, 0x3e4000
region = bytes(data[A:B])

fit = skip_long = miss = 0
for i, nm in enumerate(names):
    z = tr.get(str(i))
    if not z:
        continue
    zb = encode_zh(z)
    sb = bytearray()
    ok = True
    for ch in nm:
        b = van.get(ch)
        if b is None:
            ok = False
            break
        sb += b
    if not ok:
        miss += 1
        continue
    pat = bytes(sb) + b'\xFF'
    p = region.find(pat)
    if p < 0:
        miss += 1
        continue
    while p >= 0:
        if len(zb) <= len(sb):
            off = A + p
            data[off:off + len(zb)] = zb
            data[off + len(zb):off + len(sb)] = b'\xFF' * (len(sb) - len(zb))
            fit += 1
        else:
            skip_long += 1
        p = region.find(pat, p + 1)

print('item names patched', fit, 'too_long', skip_long, 'not_found', miss)
open(dst, 'wb').write(bytes(data))
print('written', dst)

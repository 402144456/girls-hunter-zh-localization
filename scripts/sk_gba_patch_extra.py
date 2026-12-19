import json, os, sys, struct, glob

sys.path.insert(0, r'D:\金手指')
from sk_gba_encode2 import encode as encode_zh

# vanilla english charmap (decode)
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


def decode(seg):
    return ''.join(cm.get(x, '{%02X}' % x) for x in seg)


SRC = json.load(open(r'D:\金手指\sk_gba_missed_list.json', encoding='utf-8'))
part = {}
for f in glob.glob(r'D:\金手指\sk_gba_missed_partial_*.json'):
    for k, v in json.load(open(f, encoding='utf-8')).items():
        part[int(k)] = v

EXCL = set(int(x) for x in os.environ.get("EXTRA_EXCL", "").split(",") if x.strip())
RNG = os.environ.get("EXTRA_RANGE", "")
if RNG:
    ranges = []
    for seg in RNG.split(";"):
        a, b = (int(x) for x in seg.split(","))
        ranges.append((a, b))
    part = {k: v for k, v in part.items() if any(a <= k <= b for a, b in ranges)}
IDS = os.environ.get("EXTRA_IDS", "")
if IDS:
    idset = set(int(x) for x in IDS.split(",") if x.strip())
    part = {k: v for k, v in part.items() if int(k) in idset}
if os.environ.get("EXTRA_ONLY_CHANGED"):
    part = {k: v for k, v in part.items() if v != SRC[int(k)]}
EXTRA = {SRC[i]: part[i] for i in part if i not in EXCL}
print('extra translations', len(EXTRA))

src = sys.argv[1]
dst = sys.argv[2]

data = bytearray(open(src, 'rb').read())
if len(data) < 0x2000000:
    data.extend(b'\xFF' * (0x2000000 - len(data)))
aligned = set(x[0] for x in struct.iter_unpack('<I', bytes(data[:(len(data) // 4) * 4])))

fit = reloc = skip = 0
reloc_list = []
buf = 0
i = 0
n = len(data)
while i < n:
    if data[i] == 0xFF:
        seg = bytes(data[buf:i])
        if 0 < len(seg) < 300:
            s = decode(seg)
            z = EXTRA.get(s)
            if z:
                zhb = encode_zh(z)
                origlen = i - buf
                if len(zhb) <= origlen:
                    data[buf:buf + len(zhb)] = zhb
                    pad = origlen + 1 - len(zhb)
                    if pad > 0:
                        data[buf + len(zhb):i + 1] = b'\xFF' * pad
                    fit += 1
                elif (0x08000000 + buf) in aligned and not os.environ.get('EXTRA_NORELOC'):
                    reloc_list.append((buf, zhb))
                    reloc += 1
                else:
                    skip += 1
        buf = i + 1
    i += 1

print('extra fit', fit, 'reloc', reloc, 'skip', skip)

cursor = 0x01020000
for off, zhb in reloc_list:
    if cursor % 4:
        cursor += 4 - cursor % 4
    new_off = cursor
    data[new_off:new_off + len(zhb)] = zhb
    data[new_off + len(zhb)] = 0xFF
    cursor = new_off + len(zhb) + 1
    old = (0x08000000 + off).to_bytes(4, 'little')
    new = (0x08000000 + new_off).to_bytes(4, 'little')
    pos = 0
    cnt = 0
    while True:
        p = data.find(old, pos)
        if p < 0:
            break
        if p % 4 == 0:
            data[p:p + 4] = new
            cnt += 1
        pos = p + 1
    if cnt == 0:
        print('WARN no aligned ptr', hex(off))

print('cursor', hex(cursor))
open(dst, 'wb').write(bytes(data))
print('written', dst)

import json, os, sys, struct

sys.path.insert(0, r'D:\金手指')
from sk_gba_encode2 import encode as encode_zh

# vanilla english charmap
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

rev = {v: k for k, v in cm.items()}


def encode_en(s):
    out = bytearray()
    i = 0
    while i < len(s):
        if s[i] == '{' and i + 3 < len(s) and s[i + 3] == '}':
            h = s[i + 1:i + 3]
            if all(c in '0123456789ABCDEF' for c in h):
                out.append(int(h, 16))
                i += 4
                continue
        ch = s[i]
        if ch in rev:
            out.append(rev[ch])
        else:
            out.append(0xFF)
        i += 1
    return bytes(out)


DB = json.load(open(r'D:\金手指\sk_gba_textdb2.json', encoding='utf-8'))
ITEMS = json.load(open(r'D:\金手指\sk_gba_unique_clean.json', encoding='utf-8'))
TR = json.load(open(os.environ.get('TR_MAP', r'D:\金手指\sk_gba_tr_map.json'), encoding='utf-8'))
text2id = {it['text']: i for i, it in enumerate(ITEMS)}

name = sys.argv[1]
src = sys.argv[2]
dst = sys.argv[3]

data = bytearray(open(src, 'rb').read())
if len(data) < 0x2000000:
    data.extend(b'\xFF' * (0x2000000 - len(data)))

# collect all 0xFF-delimited segments that we have translations for
seg_offsets = {}
buf = 0
n = len(data)
i = 0
while i < n:
    if data[i] == 0xFF:
        seg = data[buf:i]
        if seg:
            s = ''.join(cm.get(x, '{%02X}' % x) for x in seg)
            if s in text2id:
                seg_offsets.setdefault(s, []).append(buf)
        buf = i + 1
    i += 1

print('segments with translations:', sum(len(v) for v in seg_offsets.values()), 'unique texts found', len(seg_offsets))

aligned = set(x[0] for x in struct.iter_unpack('<I', bytes(data[:(len(data) // 4) * 4])))

fit = reloc = skip = noid = 0
reloc_list = []
for text, offs in seg_offsets.items():
    i2 = text2id.get(text)
    if i2 is None:
        continue
    z = TR.get(str(i2))
    if z is None:
        noid += 1
        continue
    zhb = encode_zh(z)
    for off in offs:
        origlen = len(encode_en(text))
        end = data.find(0xFF, off)
        origlen2 = end - off
        if len(zhb) <= origlen2:
            data[off:off + len(zhb)] = zhb
            n2 = origlen2 + 1 - len(zhb)
            if n2 > 0:
                data[off + len(zhb):off + origlen2 + 1] = b'\xFF' * n2
            fit += 1
        else:
            if (0x08000000 + off) in aligned:
                reloc_list.append((off, zhb))
                reloc += 1
            else:
                skip += 1

print('fit', fit, 'reloc', reloc, 'skip', skip, 'noid', noid)

cursor = 0x01000000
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
        print('WARN no aligned ptr for reloc', hex(off))

print('cursor end', hex(cursor))
open(dst, 'wb').write(bytes(data))
print('written', dst)

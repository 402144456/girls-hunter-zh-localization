import json, re, collections

TBL = r'D:\金手指\Pokemon_GBA_Font_Patch_zip\Wokann-Pokemon_GBA_Font_Patch-5a78e4d\pokeFRLG\PMRSEFRLG_charmap.txt'
enc = {}
for line in open(TBL, encoding='utf-8', errors='replace'):
    if '=' not in line:
        continue
    code, text = line.rstrip('\n').split('=', 1)
    code = code.strip()
    if not re.fullmatch(r'[0-9A-Fa-f]{2,4}', code):
        continue
    enc.setdefault(text, bytes.fromhex(code))

# vanilla charmap fallback: control-parameter chars missing from the Chinese
# charmap must keep their original byte value (e.g. FD 10 = Œ, FD 1F = ま).
_VFALL = {}
for _line in open(r'D:\金手指\_fr_charmap.txt', encoding='utf-8'):
    _s = _line.rstrip('\n')
    if '=' not in _s or _s.startswith('#'):
        continue
    _l, _r = _s.split('=', 1)
    _l = _l.strip()
    if not (_l.startswith("'") and _l.endswith("'")):
        continue
    _ch = _l[1:-1]
    _r = _r.strip()
    try:
        _vb = bytes.fromhex(_r)
    except ValueError:
        continue
    _VFALL.setdefault(_ch, _vb)

SUBST = {
    '—': '－', '（': '(', '）': ')', '「': '“', '」': '”', '《': '“', '》': '”',
    'カ': '卡', '啰': '罗', '’': '', '屄': '逼', '瘆': '渗',
    'Ｂ': 'B', '／': '/', 'Ａ': 'A', 'Ｘ': 'X', '＋': '+',
    '【': '“', '】': '”', '機': '机', '會': '会', '惣': '总', '屌': '棒',
}

CTRL = re.compile(r'^\{([0-9A-F]{2})\}$')


def encode(text, missing=None):
    out = bytearray()
    i = 0
    n = len(text)
    while i < n:
        if text[i] == '{' and i + 3 < n and text[i + 3] == '}':
            h = text[i + 1:i + 3]
            if re.fullmatch(r'[0-9A-F]{2}', h):
                out.append(int(h, 16))
                i += 4
                continue
        ch = text[i]
        b = enc.get(ch)
        if b is None and ch in SUBST:
            sub = SUBST[ch]
            if sub == '':
                i += 1
                continue
            b = enc.get(sub)
        if b is None:
            b = _VFALL.get(ch)
        if b is None:
            if missing is not None:
                missing[ch] += 1
            out += b'?'
        else:
            out += b
        i += 1
    return bytes(out)


if __name__ == '__main__':
    tr = json.load(open(r'D:\金手指\sk_gba_tr_map.json', encoding='utf-8'))
    items = json.load(open(r'D:\金手指\sk_gba_unique_clean.json', encoding='utf-8'))
    missing = collections.Counter()
    n = 0
    for i, it in enumerate(items):
        z = tr.get(str(i)) or tr.get(i)
        if z is None:
            continue
        encode(z, missing)
        n += 1
    print('encoded', n, 'missing', missing.most_common(20))

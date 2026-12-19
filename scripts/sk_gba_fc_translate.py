import json, os, re, sys, time, urllib.request

API = 'http://192.168.3.111:8081/v1/chat/completions'
RUNS = json.load(open(os.environ.get('FC_RUNS', r'D:\金手指\sk_gba_fc_runs3.json'), encoding='utf-8'))
PART = os.environ.get('FC_OUT', r'D:\金手指\sk_gba_fc_runs_tr.json')

SYS = ('你是宝可梦游戏的汉化翻译。输入是 JSON 数组，每项 {"k":"序号","s":"英文片段"}。'
       '请把 s 翻译成简体中文（宝可梦官方译名优先：POKéMON=宝可梦，POKé BALL=精灵球），保留原有标点和省略号。'
       '这些片段是完整句子的一部分，请按其字面意思翻译，不要补全上下文。'
       '只输出一个 JSON 数组，每项 {"k":"同键","z":"中文译文"}，顺序与输入一致，不要输出其它文字。')


def ask(items):
    payload = {
        'messages': [
            {'role': 'system', 'content': SYS},
            {'role': 'user', 'content': json.dumps(items, ensure_ascii=False)},
        ],
        'max_tokens': 1200,
        'temperature': 0.2,
        'chat_template_kwargs': {'enable_thinking': False},
    }
    req = urllib.request.Request(API, data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as r:
        j = json.loads(r.read().decode('utf-8'))
    return j['choices'][0]['message'].get('content', '')


def parse_array(text):
    i = text.find('[')
    j = text.rfind(']')
    if i < 0 or j < 0:
        return None
    s = text[i:j + 1]
    for cand in (s, re.sub(r',\s*([\]}])', r'\1', s)):
        try:
            return json.loads(cand)
        except Exception:
            pass
    return None


part = {}
if os.path.exists(PART):
    try:
        part = json.load(open(PART, encoding='utf-8'))
    except Exception:
        part = {}

todo = [i for i in range(len(RUNS)) if str(i) not in part]
print('todo', len(todo), flush=True)

for k0 in range(0, len(todo), 20):
    ids = todo[k0:k0 + 20]
    items = [{'k': str(i), 's': RUNS[i]} for i in ids]
    for attempt in range(3):
        try:
            out = ask(items)
        except Exception as e:
            print('http err', e, flush=True)
            time.sleep(5)
            continue
        arr = parse_array(out)
        if not isinstance(arr, list):
            print('no array', len(out), flush=True)
            continue
        d = {}
        for x in arr:
            if isinstance(x, dict) and 'k' in x and 'z' in x:
                d[str(x['k'])] = x['z']
        for i in ids:
            if str(i) in d and d[str(i)]:
                part[str(i)] = d[str(i)]
        if all(str(i) in part for i in ids):
            break
    json.dump(part, open(PART, 'w', encoding='utf-8'), ensure_ascii=False)
    print('chunk', k0, 'have', len(part), flush=True)

print('done', len(part), flush=True)

# 日本食品標準成分表(八訂)増補2023年 と 2010年版の食品名別索引から、アプリ用の食品データを作る
import sys, re, json, openpyxl
xlsx, index_json, out_js = sys.argv[1:4]

def val(v):
    if v is None: return None
    s = str(v).strip().replace('(', '').replace(')', '').replace('（', '').replace('）', '')
    if s in ('', '*', '-', '…'): return None
    if s == 'Tr': return 0.0
    try: return float(s)
    except ValueError: return None

wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
groups = {}
for ws in wb.worksheets[1:]:
    m = re.match(r'(\d+)(.+)', ws.title)
    groups['%02d' % int(m.group(1))] = m.group(2)
rows = list(wb.worksheets[0].iter_rows(values_only=True))
foods = []
for r in rows[12:]:
    if not r or not r[1] or not re.fullmatch(r'\d{5}', str(r[1])): continue
    kcal, p, f, c = val(r[6]), val(r[9]), val(r[12]), val(r[20])
    if kcal is None: continue
    foods.append({'code': str(r[1]), 'group': str(r[0]).zfill(2), 'raw': str(r[3]), 'n': [kcal, p or 0, f or 0, c or 0]})
codes = {fd['code'] for fd in foods}

# 索引の別名を食品番号ごとに集める
aliases = {}
def expand(spec):
    out = []
    for part in spec.split('、'):
        if '～' in part:
            a, b = part.split('～')
            out += [x for x in codes if x[:2] == a[:2] and int(a) <= int(x) <= int(b)]
        else:
            out.append(part)
    return out
unresolved = []
# 2023年版で名前が変わった食品
RENAMED = {'清見': ['07163'], '不知火': ['07165'], 'デコポン': ['07165'], 'タンゴール': ['07163', '07165']}
for nm, cds in RENAMED.items():
    for cd in cds: aliases.setdefault(cd, set()).add(nm)
for name, target, spec in json.load(open(index_json, encoding='utf-8')):
    name = re.sub(r'.*＞\s*', '', name).strip()
    hit = [cd for cd in expand(spec) if cd in codes]
    if not hit:
        # 2010年版から番号が変わった食品は、名前で探す
        for nm in (target, name):
            key = re.sub(r'（.*?）', '', nm or '').replace(' ', '')
            if key:
                hit = [fd['code'] for fd in foods if key in fd['raw'].replace('\u3000', '')]
                if hit: break
    if not hit and not ({name, target} & set(RENAMED)): unresolved.append((name, target, spec))
    for cd in hit:
        for nm in (name, target):
            if nm: aliases.setdefault(cd, set()).add(nm.replace(' ', ''))

# 普段の言葉(漢字)でも見つかるようにする言い換え
SYN = [('ぶた', '豚'), ('うし', '牛'), ('にわとり', '鶏'), ('若どり', '鶏'), ('こめ', '米'), ('めし', 'ご飯'), ('鶏卵', '卵'),
       ('しろさけ', '鮭'), ('さけ', '鮭'), ('ささ身', 'ささみ'), ('だいず', '大豆'), ('とうふ', '豆腐'), ('豆腐', 'とうふ'),
       ('納豆', 'なっとう'), ('牛乳', 'ぎゅうにゅう'), ('食パン', 'しょくぱん'), ('ひき肉', 'ミンチ')]

def clean(raw):
    s = raw.replace('　', ' ')
    s = re.sub(r'＜[^＞]*＞', ' ', s)
    s = re.sub(r'^\s*（[^）]*類）', ' ', s)
    s = s.replace('［', ' ').replace('］', ' ')
    return re.sub(r'\s+', ' ', s).strip()

out = []
for fd in foods:
    name = clean(fd['raw'])
    base = re.sub(r'［[^］]*］|＜[^＞]*＞|（[^）]*類）', '', fd['raw']).replace('　', '')
    base2 = re.sub(r'＜[^＞]*＞|（[^）]*類）|[［］]', '', fd['raw']).replace('\u3000', '')
    variants = {base, base2}
    for a, b in SYN:
        variants |= {v.replace(a, b) for v in variants if a in v}
    kw = ' '.join(sorted((variants | aliases.get(fd['code'], set())) - {name.replace(' ', '')}))
    n = [round(x, 1) for x in fd['n']]
    out.append([fd['code'], name, kw] + n)

with open(out_js, 'w', encoding='utf-8') as w:
    w.write('// 日本食品標準成分表(八訂)増補2023年(文部科学省)の全食品。可食部100gあたり\n')
    w.write('// [食品番号, 食品名, 検索用の別名(2010年版の食品名別索引と言い換え), kcal, たんぱく質, 脂質, 炭水化物]\n')
    w.write('// scripts/build_mext.py で生成。手で編集しない\n')
    w.write('const MEXT_GROUPS = ' + json.dumps(groups, ensure_ascii=False) + ';\n')
    w.write('const MEXT_FOODS = [\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in out) + '\n];\n')
idx_codes = set()
for name, target, spec in json.load(open(index_json, encoding='utf-8')):
    for part in spec.split('、'):
        if '～' in part:
            a, b = part.split('～'); idx_codes |= {'%05d' % i for i in range(int(a), int(b) + 1)}
        else: idx_codes.add(part)
missing = sorted(c for c in idx_codes if c not in codes)
print('unresolved', len(unresolved), unresolved[:20]); print('foods', len(out), 'with aliases', sum(1 for r in out if r[0] in aliases), 'index codes', len(idx_codes), 'not in 2023 data', len(missing), missing[:30])

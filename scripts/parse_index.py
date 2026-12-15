import re, sys, json
text = open(sys.argv[1], encoding='utf-8').read()
CODE = r'\d{5}(?:\s*[、～]\s*\d{5})*'
pat = re.compile(r'(?P<name>[^\s→＜＞][^→\n]*?)\s+(?:→\s*(?P<target>[^\n（]+?)\s*（(?P<c1>' + CODE + r')）|(?P<c2>' + CODE + r'))(?=\s|$)')
entries = []
for line in text.splitlines():
    if '食品番号' in line or '食品名別' in line: continue
    for m in pat.finditer(line):
        name = m.group('name').strip()
        codes = m.group('c1') or m.group('c2')
        entries.append((name, (m.group('target') or '').strip(), codes.replace(' ', '')))
print(len(entries), file=sys.stderr)
json.dump(entries, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
for e in entries[:8] + entries[400:405] + entries[-4:]: print(e, file=sys.stderr)

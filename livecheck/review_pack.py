#!/usr/bin/env python3
"""Review of SUSPECTS (not of errors) by a cheap model, then the decision memory.
  python3 review_pack.py pack <check_all outdir> <snapshot> <batch outdir> [--per 40]   -> batch-N.json with {key, rule, lang, field, msg, es_title, es_body, tgt_title, tgt_body}
  (a Sonnet reviewer answers each batch with [{key, verdict: false|real|doubt, reason}] — brief: review_pack.md; only «doubt» goes to a stronger model)
  python3 review_pack.py apply <check_all outdir> <snapshot> <answers.json ...>  -> adds decisions (false/real, hash of the CURRENT texts) to decisions.json; keys of todo.tsv (errors) are accepted too, verdict «accepted» = «false»
Nothing is written to the shop here."""
import sys, os, json, csv, re, html
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import decisions as dc
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def rows(out, files=('sospechas.tsv',)): return [r for fn in files if os.path.exists(f'{out}/{fn}') for r in csv.DictReader(open(f'{out}/{fn}'), delimiter='\t')]
def prod(snap, l, pid): return next((p for p in json.load(open(f'{snap}/products-{l}.json')) if p['id'] == pid), {})
def pack(out, snap, bo, per=40):
    os.makedirs(bo, exist_ok=True); R = rows(out); cache = {}
    def P(l):
        if l not in cache: cache[l] = {p['id']: p for p in json.load(open(f'{snap}/products-{l}.json'))}
        return cache[l]
    items = []
    for r in R:
        pid = int(r['id']); es = P('es').get(pid, {}); tg = P(r['lang']).get(pid, {})
        items.append(dict(key=r['key'], rule=r['kind'], lang=r['lang'], field=r['field'], msg=r['fragment'], es_title=es.get('title'), es_body=txt(es.get('body_html'))[:1500], tgt_title=tg.get('title'), tgt_body=txt(tg.get('body_html'))[:1500]))
    for i in range(0, len(items), per): json.dump(items[i:i + per], open(f'{bo}/batch-{i // per + 1}.json', 'w'), ensure_ascii=False, indent=0)
    open(f'{bo}/review_pack.md', 'w').write("""Task: for each item decide if the alarm is a REAL error of the translation (or Spanish text) or a FALSE alarm of the script.
Compare the Spanish text (master) with the target text. Answer a JSON list [{"key": ..., "verdict": "real"|"false"|"doubt", "reason": "one short sentence"}].
real = the target text is really wrong (number, unit, side, model, wrong language, foreign topic, broken text). false = faithful or harmless (the script misread). doubt = you cannot tell from the texts.
Do not fix texts. Do not guess: doubt goes to a stronger model.\n""")
    print(len(items), 'suspects in', (len(items) + per - 1) // per, 'batches ->', bo)
def apply(out, snap, answers):
    dec = dc.load(); R = {r['key']: r for r in rows(out, ('sospechas.tsv', 'todo.tsv'))}   # answers may also accept an ERROR of todo.tsv (e.g. an eWheel source defect we may not change): verdict false/accepted + reason, hash of the current texts
    n = {'false': 0, 'real': 0, 'doubt': 0}; ERR = {r['key'] for r in rows(out, ('todo.tsv',))}; refused = []
    for fn in answers:
        for a in json.load(open(fn)):
            r = R.get(a['key']); v = a.get('verdict'); v = 'false' if v == 'accepted' else v
            if not r or v not in ('false', 'real', 'doubt'): continue
            if r['key'] in ERR and v == 'false' and not (a.get('source') and a.get('reason')): refused.append(a['key']); continue   # closing an ERROR needs a concrete reason AND a source (eWheel line or a quote of the text)
            n[v] += 1
            if v == 'doubt': continue
            pid = int(r['id']); es = prod(snap, 'es', pid); tg = prod(snap, r['lang'], pid) if r['lang'] != 'es' else es
            dec = dc.add(dec, r['kind'], pid, r['lang'], r['field'], dc.text_hash(r['kind'], es, tg), v, a.get('reason') or 'reviewed', by=a.get('by') or 'sonnet', source=a.get('source', ''))
    dc.save(dec); print(n, 'decisions total', len(dec), '| refused (error without source/reason):', len(refused), refused[:5])
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'pack': pack(a[1], a[2], a[3], int(a[a.index('--per') + 1]) if '--per' in a else 40)
    elif a[0] == 'apply': apply(a[1], a[2], a[3:])

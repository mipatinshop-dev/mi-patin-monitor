#!/usr/bin/env python3
"""Search by what a buyer types, checked against the data (28.12, thread «categorías, filtros, búsqueda»). Read-only, plain HTTP, ~1 req/1.5 s.
Complements search_langs.py (voltage, type x model, suggest) and search_modelo_check.mjs. Needs the export dir (cat_export/out).
Queries (es, add LANGS=de,... only for the size/code ones, they are language-free):
  size   every tyre size with >=3 active products, written 3 ways («10x2,5», «10x2.5», «10 x 2,5»): >=90 % of the products with that size must be on page 1 of /search;
  code   a product code taken from a title («EWTB-003», «S866», «EWLK022»): that product must be in the results;
  parte  «<part> <model>» for the biggest model x sub-type pairs («neumático xiaomi pro 2»): >=60 % of the first 24 results are members of that model + sub-type.
usage: EXPORT_DIR=cat_export/out [N=25] [LANGS=es] python3 buscar_cat.py     |     python3 buscar_cat.py --selftest   exit 0 ok, 1 problems, 2 blind"""
import gzip, html, json, os, re, subprocess, sys, time, urllib.parse
B = 'https://tienda.mi-patin.es'; UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36'
PART = {'neumatico': 'neumático', 'rueda-maciza': 'rueda maciza', 'camara': 'cámara', 'disco': 'disco de freno', 'pastilla': 'pastillas de freno', 'bateria': 'batería',
        'controladora': 'controladora', 'pantalla-display': 'display', 'maneta-de-freno': 'maneta de freno', 'guardabarros-traseros': 'guardabarros trasero', 'motor': 'motor'}
def variants(size):
    m = re.match(r'^(\d+(?:,\d+)?)x(\d+(?:,\d+)?)(.*)$', size)
    out = [size, size.replace(',', '.')]
    if m: out.append(f'{m[1]} x {m[2]}{m[3]}')
    return list(dict.fromkeys(out))
def judge(kind, q, expected, got):
    """expected = set of handles that must be found; got = handles of page 1 in order. -> problem string or ''"""
    if not got: return f'{kind} «{q}»: sin resultados'
    need = {'size': 0.9, 'code': 1.0, 'parte': 0.6}[kind]
    if kind == 'parte':
        share = sum(h in expected for h in got[:24]) / min(24, len(got))
        return '' if share >= need else f'{kind} «{q}»: solo {share:.0%} de los primeros resultados son de ese modelo y tipo (mínimo {need:.0%})'
    rec = len(expected & set(got)) / min(len(expected), 24)
    return '' if rec >= need else f'{kind} «{q}»: aparecen {rec:.0%} de los {min(len(expected), 24)} esperados (mínimo {need:.0%}); falta {sorted(expected - set(got))[:2]}'
def queries(P, M, n, C=()):
    act = [p for p in P if p['status'] == 'ACTIVE']; Q = []
    sz = {}
    for p in act:
        v = p['mp_spec'].get('medida_neumatico')
        if v: sz.setdefault(v, set()).add(p['handle'])
    for v, hs in sorted(sz.items(), key=lambda x: -len(x[1])):
        if len(hs) >= 3:
            for w in variants(v): Q.append(('size', w, hs))
    for p in act:
        m = re.search(r'\b(EW[A-Z]{2}-?\d{3}|[A-Z]{1,2}\d{3,4}[A-Z]?)\b', p['title'])
        if m and sum(m[1] in x['title'] for x in act) == 1: Q.append(('code', m[1], {p['handle']}))
    bh = {p['handle']: p for p in act}; best = []; TT = {c['handle']: c['title'] for c in C if not c.get('ruleSet') and len(c['title'].split()) >= 2 and not any(k.startswith('mp_hub') for k in c.get('mf', []))}   # model pages only
    for col, hs in M.items():
        if col not in TT: continue
        by = {}
        for h in hs:
            if h in bh:
                for s in bh[h]['tags']:
                    if s.startswith('sub:') and s[4:] in PART: by.setdefault(s[4:], set()).add(h)
        for s, x in by.items():
            if len(x) >= 5: best.append((len(x), col, s, x))
    for _, col, s, x in sorted(best, reverse=True)[:n]:
        Q.append(('parte', f'{PART[s]} {TT[col]}', x))
    return Q
def fetch(q, lang):
    url = B + ('' if lang == 'es' else '/' + lang) + '/search?type=product&q=' + urllib.parse.quote(q)
    for k in range(3):
        r = subprocess.run(['curl', '-s', '-g', '-m', '40', '-A', UA, '-w', '\n%{http_code}', url], capture_output=True, text=True); time.sleep(1.5)
        body, _, code = r.stdout.rpartition('\n')
        if code == '200' and 'product-card' in body or code == '200' and 'data-results-count' in body:
            return re.findall(r'&quot;handle&quot;:&quot;([^&]+)&quot;', body)
        time.sleep(20 * (k + 1))
    return None
def selftest():
    e = {'a', 'b', 'c', 'd'}
    assert not judge('size', '10x2,5', e, ['a', 'b', 'c', 'd', 'x'])
    assert judge('size', '10x2.5', e, []) and judge('size', '10x2.5', e, ['a', 'x', 'y', 'z']) and judge('code', 'S866', {'a'}, ['x'])
    assert not judge('parte', 'q', e, ['a', 'b', 'c', 'x']) and judge('parte', 'q', e, ['a', 'x', 'y', 'z'])
    assert variants('10x2,5-6,5') == ['10x2,5-6,5', '10x2.5-6.5', '10 x 2,5-6,5']
    P = [{'handle': f'r{i}', 'status': 'ACTIVE', 'title': f'Rueda {i}', 'tags': ['sub:neumatico'], 'mp_spec': {'medida_neumatico': '10x3'}} for i in range(3)] + [{'handle': 'c', 'status': 'ACTIVE', 'title': 'Candado EWLK022', 'tags': [], 'mp_spec': {}}]
    Q = queries(P, {}, 5); assert [q[0] for q in Q].count('size') == 2 and ('code', 'EWLK022', {'c'}) in Q, Q
    print('selftest OK')
def main():
    if '--selftest' in sys.argv: return selftest()
    d = os.environ.get('EXPORT_DIR', 'cat_export/out')
    P = json.load(gzip.open(os.path.join(d, 'products.json.gz'), 'rt')); M = json.load(gzip.open(os.path.join(d, 'membership.json.gz'), 'rt'))
    C = json.load(open(os.path.join(d, 'collections.json'))); Q = queries(P, M, int(os.environ.get('N', 25)), C); probs, blind = [], 0
    for lang in (os.environ.get('LANGS') or 'es').split(','):
        for kind, q, exp in Q:
            if lang != 'es' and kind == 'parte': continue
            got = fetch(q, lang)
            if got is None: blind += 1; continue
            p = judge(kind, q, exp, list(dict.fromkeys(got)))
            print(('BAD ' if p else 'OK  ') + f'[{lang}] {kind} «{q}»', flush=True)
            if p: probs.append(f'[{lang}] ' + p)
    print('\n'.join(probs) or 'sin problemas'); 
    if blind > len(Q) / 2: print('SCRIPT CIEGO'); return 2
    return 1 if probs else 0
if __name__ == '__main__': sys.exit(main())

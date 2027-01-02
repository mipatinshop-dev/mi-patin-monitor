#!/usr/bin/env python3
"""Categories / filters / listings from DATA (no site requests). Input = read-only export of ewheel-shopify branch
claude/project-thread-aen7li: cat_export/out/{products.json.gz,collections.json,membership.json.gz} (workflow cat-export.yml, 1 min).
  python3 -I cat_data.py <export_dir> [--json out.json]     |     python3 -I cat_data.py --selftest
Kinds A (exit 1): tag_not_member (product has the model tag but is not on the model page), smart_rule (smart collection members != its own rules), hub_tipo (hub != active/draft products with tag tipo:<hub> minus catalogo:solo-ebike),
  spec_junk (mp_spec filter value that is not a valid value: typo, sentence, wrong unit), spec_dup (two spellings of one value: «10x2.5» and «10x2,5»),
  no_tipo_sub (active product without exactly one tipo: tag or without sub: tag).
Kinds B (notes, listed, never fail): spec_gap (active product of a sub-type that has a filter but no value: it vanishes when the buyer filters),
  thin (model/brand collection with 0 active products), title_not_member (active title names the model, generation aliases folded, but the product is not on the page; was model_missing), old: model_missing (active title contains the collection's full name but the product is not a member)."""
import gzip, json, os, re, sys, collections
HUBS = ['ruedas', 'frenos', 'baterias-bms', 'cargadores', 'electronica', 'motor', 'suspension', 'mecanica', 'iluminacion', 'consumibles-herramientas', 'accesorios', 'cascos-chalecos']
VALID = {
    'diametro_mm': re.compile(r'^\d{2,3} mm$'),
    'anclaje': re.compile(r'^[56]H$'),
    'medida_neumatico': re.compile(r'^(\d{1,3}(,\d{1,2})?(/\d{1,3}(,\d{1,2})?)?x\d{1,3}(,\d{1,3})?(-\d{1,2}(,\d{1,2})?)?|\d{2,3}/\d{2,3}-\d{1,2}(,\d)?|\d{3}x\d{2,3})$'),
    'voltaje': re.compile(r'^\d{1,3}(,\d)? V$'),
    'talla': re.compile(r'^(XXS|XS|S|M|L|XL|XXL|Única)$'),
}
CONN = re.compile(r'^(DC \d(,\d)?(x\d(,\d)?)? mm|GTC 8 mm|GX1[26]|LP16|NIU|SM|XLR|XT\d{0,2}|Julet \d+|Bala|Tipo-T|JST|USB-?C?|Mini-?DIN|Anderson)$')
# sub-type -> mp_spec key the filter of that page is built on (a product of that sub without the value disappears from the filter)
SUB_KEY = {'disco': 'diametro_mm', 'neumatico': 'medida_neumatico', 'rueda-maciza': 'medida_neumatico', 'camara': 'medida_neumatico',
           'cargador-basico': 'voltaje', 'cargadores-premium': 'voltaje', 'cargadores-alta-potencia': 'voltaje', 'bateria': 'voltaje', 'bms': 'voltaje', 'cascos': 'talla'}
tg = lambda p, pre: [x[len(pre):] for x in p['tags'] if x.startswith(pre)]
# smart collections that deliberately leave out part of what their rule says (verified live 28.12: e-bikes are not «recambios»)
BY_DESIGN = {'recambios-bicicleta-electrica': lambda p: 'tipo:bicicletas' in p['tags']}
act = lambda p: p['status'] == 'ACTIVE'

def rule(r, p):
    c, rel, v = r['column'], r['relation'], r['condition']
    if c == 'TAG': x = v in p['tags']
    elif c == 'TYPE': x = p['productType'] == v
    elif c == 'TITLE':
        x = v.lower() in p['title'].lower()
        if rel == 'STARTS_WITH': return p['title'].lower().startswith(v.lower())
    else: return None
    return (not x) if rel.startswith('NOT') else x

def smart(P, C, M):
    out = []
    for c in C:
        rs = c.get('ruleSet')
        if not rs: continue
        exp, skip = set(), False
        for p in P:
            if c['handle'] in BY_DESIGN and BY_DESIGN[c['handle']](p): continue
            rr = [rule(r, p) for r in rs['rules']]
            if None in rr: skip = True; break
            if (any(rr) if rs['appliedDisjunctively'] else all(rr)): exp.add(p['handle'])
        got = set(M.get(c['handle'], []))
        if not skip and exp != got: out.append(('A', 'smart_rule', c['handle'], f'rule says {len(exp)}, collection has {len(got)}; missing e.g. {sorted(exp - got)[:2]}, extra e.g. {sorted(got - exp)[:2]}'))
    return out

def hubs(P, M):
    out = []
    for h in HUBS:
        want = {p['handle'] for p in P if h in tg(p, 'tipo:') and 'catalogo:solo-ebike' not in p['tags']}
        got = set(M.get(h, []))
        if want != got: out.append(('A', 'hub_tipo', h, f'tag tipo:{h} (no e-bike-only) = {len(want)}, collection = {len(got)}; missing e.g. {sorted(want - got)[:2]}, extra e.g. {sorted(got - want)[:2]}'))
    return out

CONN_TYPES = ('Puerto de carga', 'Batería', 'Cable de conexión batería')
_CF = [(re.compile(r'^DC\s*(\d)[.,](\d)\s*x\s*(\d)[.,](\d)\s*(mm)?$', re.I), lambda m: f'DC {m[1]},{m[2]}x{m[3]},{m[4]} mm'),
       (re.compile(r'^(DC|GTC)\s*(\d+)\s*mm.*$', re.I), lambda m: f'{m[1].upper()} {m[2]} mm'),
       (re.compile(r'^gx\s*(\d+)$', re.I), lambda m: f'GX{m[1]}')]
def conn_norm(x):
    x = re.sub(r'\s+', ' ', x).strip()
    for rx, fn in _CF:
        m = rx.match(x)
        if m: return fn(m)
    return x
def conn_src(P):
    """Kind A: eWheel's own connector (specs.connector) is known but the filter value mp_spec.conector is missing or lacks it: the product vanishes from the «Conector» filter (finding 102: CMM932 not under XT60, 15456 not under XT30).
    Only runs when the export carries p['specs'] (dict key -> value); only valid connector words count (CONN), only chargers and CONN_TYPES."""
    out = []
    for p in P:
        if not act(p) or 'specs' not in p or not (p['productType'].startswith('Cargador') or p['productType'] in CONN_TYPES): continue
        want = {conn_norm(x) for x in (p['specs'].get('connector') or '').split(',') if x.strip()}
        want = {x for x in want if CONN.match(x)}
        mv = p['mp_spec'].get('conector') or '[]'
        have = set(json.loads(mv) if mv.startswith('[') else [mv])
        if want - have: out.append(('A', 'conn_src', p['handle'], f'specs.connector has {sorted(want - have)} that mp_spec.conector lacks ({sorted(have)})'))
    return out

def specs(P):
    out, seen = [], collections.defaultdict(lambda: collections.defaultdict(set))
    for p in P:
        if not act(p): continue
        for k, v in p['mp_spec'].items():
            vals = json.loads(v) if k == 'conector' and v.startswith('[') else [v]
            for x in vals:
                ok = CONN.match(x) if k == 'conector' else (VALID[k].match(x) if k in VALID else True)
                if not ok: out.append(('A', 'spec_junk', p['handle'], f'{k} = «{x}»'))
                seen[k][re.sub(r'[ .,]', '', x.lower())].add(x)
    for k, d in seen.items():
        for norm, vs in d.items():
            if len(vs) > 1: out.append(('A', 'spec_dup', k, ' | '.join(sorted(vs))))
    for p in P:
        if not act(p): continue
        t, s = tg(p, 'tipo:'), tg(p, 'sub:')
        if len(t) != 1 or not s: out.append(('A', 'no_tipo_sub', p['handle'], f'tipo {t} sub {s[:2]}'))
        for sub in s[:1]:
            k = SUB_KEY.get(sub)
            if k and not p['mp_spec'].get(k): out.append(('B', 'spec_gap', p['handle'], f'sub {sub}: no {k} ({p["title"][:50]})'))
    return out

def norm(s): return ' ' + re.sub(r'[^a-z0-9]+', ' ', s.lower().replace('+', ' plus ')) + ' '

def models(P, C, M):
    out, A = [], [p for p in P if act(p)]; N = {p['handle']: norm(p['title']) for p in A}
    for c in C:
        h = c['handle']
        if c.get('ruleSet') or h in HUBS or h == 'frontpage' or h.startswith('old-'): continue
        mem = set(M.get(h, []))
        if not any(act(p) for p in P if p['handle'] in mem) and 'seo.hidden' not in c.get('mf', []): out.append(('B', 'thin', h, f'{c["title"]}: 0 active products'))
        t = norm(c['title'])
        if len(t.split()) >= 2:
            miss = [p for p in A if t in N[p['handle']] and p['handle'] not in mem]
            if miss: out.append(('B', 'model_missing', h, f'{len(miss)} active titles name «{c["title"]}» but are not members, e.g. {miss[0]["title"][:50]}'))
    return out

# ---- model pages = the products that carry the model tag or name the model in the title (tester 97/98/99/103, 28.12) ----
MODEL_HANDLE = {"Cecotec Bongo Serie S+": "cecotec-bongo-serie-s-plus", "Cecotec Bongo Serie A+": "cecotec-bongo-serie-a-plus", "Cecotec Bongo Serie A+ Connected": "cecotec-bongo-serie-a-plus-connected",
                "Vsett 9+": "vsett-9-plus", "Kaabo Mantis 10 Pro +": "kaabo-mantis-10-pro-plus"}   # = connector/mapping.py
def slug(s):
    import unicodedata
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()).strip('-')
def model_slug(m): return MODEL_HANDLE.get(m) or slug(m)
def fold(s):
    """title/model name -> comparable text: no accents, «+» = plus, «Mi4»=«Mi 4», no lone «mi», generation words -> g<n> (2nd generation, 2ª generación, Gen2, segunda generación)."""
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower().replace('+', ' plus ').replace('2a generacion', 'g2')
    s = re.sub(r'\bmi(\d)', r'mi \1', s)
    s = re.sub(r'\b(\d)(?:st|nd|rd|th)?\s*gen(?:eration|eracion)?\b|\bgen(?:eration|eracion)?\s*(\d)\b', lambda m: 'g' + (m[1] or m[2]), s)
    s = re.sub(r'\b(primera|segunda|tercera)\s+generacion\b', lambda m: 'g' + str(['primera', 'segunda', 'tercera'].index(m[1]) + 1), s)
    s = re.sub(r'\b(?:mi|version|de|del|para|original)\b', ' ', s)
    return ' ' + re.sub(r'[^a-z0-9]+', ' ', s).strip() + ' '
def model_members(P, C, M):
    out, A = [], [p for p in P if act(p) and 'catalogo:solo-ebike' not in p['tags'] or act(p) and 'tipo:bicicletas' not in p['tags']]
    bh = {p['handle']: p for p in P}; cols = {c['handle']: c for c in C}
    exp = collections.defaultdict(set)
    for p in P:
        for t in p['tags']:
            if t.startswith('modelo:'): exp[model_slug(t[7:])].add(p['handle'])
    for h, tagged in exp.items():
        if h not in cols: continue
        miss = tagged - set(M.get(h, []))
        if miss: out.append(('A', 'tag_not_member', h, f'{len(miss)} products carry the model tag but are not in the page, e.g. {sorted(miss)[:2]}'))
    TT = {c['handle']: c['title'] for c in C if not c.get('ruleSet') and c['handle'] not in HUBS and len(c['title'].split()) >= 2 and not any(k.startswith('mp_hub') for k in c.get('mf', []))}
    F = {p['handle']: fold(p['title']) for p in P if act(p)}
    for h, t in TT.items():
        ft = fold(t); w = ft.split()
        if len(w) < 2: continue
        mem = set(M.get(h, []))
        miss = [p for p in P if act(p) and p['handle'] not in mem and ft in F[p['handle']]]
        if miss: out.append(('B', 'title_not_member', h, f'{len(miss)} active titles name «{t}» but are not in the page, e.g. {miss[0]["title"][:50]}'))
    return out
def run(P, C, M): return smart(P, C, M) + hubs(P, M) + specs(P) + conn_src(P) + [r for r in models(P, C, M) if r[1] != 'model_missing'] + model_members(P, C, M)

def selftest():
    mk = lambda h, tags, st='ACTIVE', mp=None, title='x', typ='T': dict(handle=h, tags=tags, status=st, mp_spec=mp or {}, title=title, productType=typ)
    good = [mk('a', ['tipo:ruedas', 'sub:disco'], mp={'diametro_mm': '140 mm'}), mk('b', ['tipo:ruedas', 'sub:neumatico'], mp={'medida_neumatico': '10x2,5'})]
    C = [dict(handle='ruedas', title='Ruedas', mf=[], ruleSet=None), dict(handle='estilo', title='Estilo', mf=[], ruleSet=dict(appliedDisjunctively=False, rules=[dict(column='TAG', relation='EQUALS', condition='estilo')]))]
    M = {'ruedas': ['a', 'b'], 'estilo': []}
    assert not [r for r in run(good, C, M) if r[0] == 'A'], run(good, C, M)
    bad = good + [mk('c', ['tipo:ruedas', 'estilo', 'sub:neumatico'], mp={'medida_neumatico': '10x2.5'}), mk('d', ['tipo:ruedas'], mp={'diametro_mm': 'grande'})]
    # model page = tag or title: tag without membership is A, title without membership is B
    TP = [mk('t1', ['modelo:Viketory Zhepir', 'tipo:ruedas']), mk('t2', ['tipo:ruedas'], title='Rueda Xiaomi 4 Lite (2ª generación)')]
    CM = [dict(handle='viketory-zhepir', title='Viketory Zhepir', mf=[], ruleSet=None), dict(handle='xiaomi-mi-4-lite-2nd-generation', title='Xiaomi Mi 4 Lite (2nd Generation)', mf=[], ruleSet=None)]
    mm = model_members(TP, CM, {'viketory-zhepir': [], 'xiaomi-mi-4-lite-2nd-generation': []})
    assert {r[1] for r in mm} == {'tag_not_member', 'title_not_member'}, mm
    assert not model_members(TP, CM, {'viketory-zhepir': ['t1'], 'xiaomi-mi-4-lite-2nd-generation': ['t2']})
    kinds = {r[1] for r in run(bad, C, M)}
    for k in ('smart_rule', 'hub_tipo', 'spec_junk', 'spec_dup', 'no_tipo_sub'): assert k in kinds, (k, kinds)
    gap = good + [mk('e', ['tipo:ruedas', 'sub:disco'])]
    assert any(r[1] == 'spec_gap' for r in specs(gap)) and not any(r[0] == 'A' for r in specs(gap) if r[1] == 'spec_gap')
    cg = [dict(mk('x1', ['tipo:baterias-bms'], mp={'conector': '["JST", "XT30"]'}, typ='Batería'), specs={'connector': 'JST, XT30'}),
          dict(mk('x2', [], mp={}, typ='Llave'), specs={'connector': 'Waterproof'}), dict(mk('x3', [], mp={'conector': '["XT60"]'}, typ='Cable de conexión batería'), specs={'connector': 'XT60'})]
    assert not conn_src(cg), conn_src(cg)
    cb = [dict(mk('y1', [], mp={}, typ='Cable de conexión batería'), specs={'connector': 'XT60'}), dict(mk('y2', [], mp={'conector': '["XT30"]'}, typ='Batería'), specs={'connector': 'JST, XT30'})]
    assert len(conn_src(cb)) == 2 and all(r[0] == 'A' for r in conn_src(cb)), conn_src(cb)
    assert not conn_src([mk('z', [], typ='Batería')])   # export without specs: skipped
    print('selftest OK (bad fails on 5 kinds, good passes; conn_src bad/good)')

def main():
    a = sys.argv[1:]
    if '--selftest' in a: return selftest()
    d = a[0]
    P = json.load(gzip.open(os.path.join(d, 'products.json.gz'), 'rt')); C = json.load(open(os.path.join(d, 'collections.json'))); M = json.load(gzip.open(os.path.join(d, 'membership.json.gz'), 'rt'))
    R = run(P, C, M); cnt = collections.Counter((r[0], r[1]) for r in R)
    for r in sorted(R): print(*r, sep=' | ') if r[0] == 'A' or '--all' in a else None
    print('RESUMEN', dict(cnt), '| products', len(P), 'collections', len(C))
    if '--json' in a: json.dump(R, open(a[a.index('--json') + 1], 'w'), ensure_ascii=False, indent=1)
    sys.exit(1 if any(r[0] == 'A' for r in R) else 0)
if __name__ == '__main__': main()

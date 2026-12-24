#!/usr/bin/env python3
"""24.12 «text of another product» (ES only, catalogue data, no crawl): title/type/tags vs body intro.
check(p) -> [(cls,kind,msg)]. Kinds A: texto_otro_modelo (intro names a model number, title/tags another), texto_otra_pieza (intro's part noun is another part than title's),
texto_otro_codigo (title product code differs from the body's code of the same family), texto_otra_medida (single measure in title, other value of same unit in body intro).
Bad samples: audit/fotos-texto-1224/HALLAZGOS-FINAL.md T1,T2,T7,T8,T10. Selftest: --selftest ; load check on snapshot: --eval <snap>"""
import re, sys, json, html
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))   # works under python3 -I
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
MODEL = re.compile(r'\b(?:kqi\s?(\d)\s?(sport|pro|max|plus|lite)?|mi\s?(\d)\s?(pro|lite|max|go)?|ninebot\s+(?:max\s+)?g\s?(\d+)\w*)\b', re.I)
def models(s):
    out = set()
    for m in MODEL.finditer(s):
        if m.group(1): out.add(('kqi', m.group(1)))
        elif m.group(3): out.add(('mi', m.group(3)))
        else: out.add(('g', m.group(5)))
    return out
PARTS = {'mástil': 'mastil', 'horquilla': 'horquilla', 'neumático': 'neumatico', 'cámara': 'camara', 'llanta': 'llanta', 'pinza': 'pinza', 'disco': 'disco', 'cable': 'cable', 'manillar': 'manillar', 'guardabarros': 'guardabarros', 'caballete': 'caballete', 'cargador': 'cargador', 'batería': 'bateria', 'controladora': 'controladora', 'display': 'display', 'pantalla': 'display', 'amortiguador': 'amortiguador', 'rodamiento': 'rodamiento', 'pastillas': 'pastilla', 'pastilla': 'pastilla', 'freno': 'freno', 'motor': 'motor', 'tornillo': 'tornillo', 'puños': 'puno', 'luz': 'luz', 'casco': 'casco', 'candado': 'candado', 'funda': 'funda', 'bolsa': 'bolsa', 'timbre': 'timbre', 'carcasa': 'funda', 'cubierta': 'neumatico', 'rueda': 'rueda'}
def strip(s): return s.lower().translate(str.maketrans('áéíóúüñ', 'aeiouun'))
GRP = {'pinza': 'freno', 'disco': 'freno', 'pastilla': 'freno', 'bolsa': 'funda', 'cubierta': 'rueda', 'llanta': 'rueda', 'neumatico': 'rueda', 'camara': 'rueda'}
def pw(s):
    s = strip(s); return {GRP.get(v, v) for k, v in PARTS.items() if re.search(r'\b' + strip(k), s)}
CODE = re.compile(r'\b([A-Z]{1,4})[- ]?(\d{2,4})(?:[- ](\d{1,2}))?\b')
UNIT = re.compile(r'(\d+(?:[.,]\d+)?)\s?(mm|cm|m)\b(?![a-z²])', re.I)
def num(x): return float(x.replace(',', '.'))
def check(p):
    t, b, tags = p['title'] or '', p['body_html'] or '', p.get('tags') or []
    tx = txt(b); intro = tx[:260]; R = []
    mt = models(t + ' ' + ' '.join(g for g in tags if g.startswith('modelo:')))
    mi = models(intro)
    if mi and mt and not (mi & mt) and not re.search(r'compatible|v[aá]lid[oa] para|todos los', intro, re.I): R.append(('A', 'texto_otro_modelo', f'intro names {sorted(mi)}, title/tags {sorted(mt)}'))
    if mi and not mt and not models(tx[260:]) and not re.search(r'compatible', intro, re.I) and re.search(r'(?i)\b(?:kqi|mi|ninebot)', intro) and not re.search(r'(?i)\b(?:kqi|mi|ninebot)', t) and 'modelo:' not in ' '.join(tags): pass
    tw = pw(' '.join(t.split()[:2])); iw = pw(intro.split('.')[0][:60])
    first = pw(' '.join(intro.split()[:2]))
    if tw and first and not (first & tw) and len(tw) <= 2 and not (first & {'motor', 'luz'}): R.append(('A', 'texto_otra_pieza', f'title part {sorted(tw)}, text starts with {sorted(first)}'))
    ct = {(a, b2) for a, b2, c in CODE.findall(t)} if False else {a + d for a, d, c in CODE.findall(t)}
    cb = {a + d for a, d, c in CODE.findall(tx)}
    fam = {c[:len(c.rstrip('0123456789'))] for c in ct}
    for c in ct:
        pre = c.rstrip('0123456789')
        other = {x for x in cb if x.rstrip('0123456789') == pre and x != c}
        if other and c not in cb and len(pre) >= 2: R.append(('A', 'texto_otro_codigo', f'title {c}, body {sorted(other)[:2]}')); break
    um = {(u.lower()) for n, u in UNIT.findall(t)}
    tm = UNIT.findall(t)
    if len(tm) == 1:
        n0, u0 = tm[0]; bm = [(n, u) for n, u in UNIT.findall(intro) if u.lower() == u0.lower()]
        if bm and all(abs(num(n) - num(n0)) > 1e-9 for n, u in bm) and not re.search(r'compatible|di[aá]metro|hasta|m[aá]x', intro, re.I): R.append(('A', 'texto_otra_medida', f'title {n0}{u0}, text {bm[0][0]}{bm[0][1]}'))
    return R
def selftest():
    P = lambda t, b, tags=None: {'title': t, 'body_html': b, 'tags': tags or []}
    ks = lambda p: {k for c, k, m in check(p)}
    assert 'texto_otro_modelo' in ks(P('Horquilla original KQi1 pro', '<p>Horquilla delantera original para Niu KQi3 Max. Garantiza.</p>', ['modelo:Niu KQi1 Pro']))
    assert 'texto_otro_modelo' not in ks(P('Horquilla original KQi1 pro', '<p>Horquilla delantera original para Niu KQi1 Pro. Garantiza.</p>', ['modelo:Niu KQi1 Pro']))
    assert 'texto_otra_pieza' in ks(P('Neumático tubeless Offroad 12x4,5-6,5', '<p>Mástil diseñado para el modelo Niu KQi3 Sport en color blanco.</p>'))
    assert 'texto_otra_pieza' not in ks(P('Neumático tubeless Offroad 12x4,5-6,5', '<p>Neumático tubeless para terrenos exigentes.</p>'))
    assert 'texto_otra_medida' in ks(P('Caballete MODELO 4 190MM', '<p>Caballete plegable para patinete eléctrico de 170mm, hecho con materiales.</p>'))
    assert 'texto_otra_medida' not in ks(P('Caballete MODELO 4 190MM', '<p>Caballete plegable Modelo 4 de 190 mm para patinete.</p>'))
    assert 'texto_otro_codigo' in ks(P('Neumático 8,5x3,5 XC-608-01', '<p>Neumático para patinete. Código XC-609-02 y dibujo urbano.</p>'))
    assert 'texto_otro_codigo' not in ks(P('Neumático 8,5x3,5 XC-608-01', '<p>Neumático para patinete. Código XC-608-01.</p>'))
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest()
    if '--eval' in sys.argv:
        import collections
        P = json.load(open(sys.argv[sys.argv.index('--eval') + 1] + '/products-es.json')); c = collections.defaultdict(list)
        for p in P:
            for cl, k, m in check(p): c[k].append((p['id'], p['title'][:40], m[:80]))
        for k, v in c.items():
            print(k, len(v))
            for x in v[:8]: print('   ', *x)

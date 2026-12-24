#!/usr/bin/env python3
"""24.12 ES-card checks for classes found by the full read of 3 291 cards (audit/cards-1224/RESUMEN-1224.md, 97 classes) that a script can catch.
check(p) -> [(cls, kind, msg)] for one ES product dict (title, body_html, tags, product_type). Used by es_consistency.product();
evaluate: python3 es_cards.py --eval <snap> <hallazgos-opus-1224.json>  (precision/recall against the reader's findings).
Kinds: A tag_cortado (tag cut at a comma: «5 Phoenix»), compat_cortada (list cut «E-Volution 8,»), cuerpo_otro_vehiculo (smartphone/photo/robotics text),
plantilla_luz_otra_pieza (lighting template on a non-light part), seo_keywords (bullet = list of keywords), vineta_repetida (two bullets with the same text),
B modelo_titulo_sin_tag (model in title is in no model tag), posicion_no_indicada (title has no front/rear, body says one)."""
import json, re, sys, html, collections
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def lis(h): return [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', h or '', re.S)]
OTHER = re.compile(r'smartphone|tel[eé]fono m[oó]vil|m[oó]viles?\b|fotograf[ií]a|grabaci[oó]n de v[ií]deo|rob[oó]tica|sector automotriz|recepci[oó]n y emisi[oó]n de se[ñn]al', re.I)
LIGHT_TPL = re.compile(r'iluminaci[oó]n clara y estable|visibilidad del patinete|ayuda a ser visto|ser visto por otros', re.I)
LIGHT_TYPE = re.compile(r'luz|luces|faro|intermitente|catadi[oó]ptric|reflect|reflector|piloto|led|foco|claxon|botonera|iluminaci|visibilidad|chaleco|ropa', re.I)
POS_T = re.compile(r'delanter|trasero|trasera|frontal|izquierd|derech|\bL\b|\bR\b|\(L\)|\(R\)|delante|atrás|rear|front', re.I)
POS_PARTS = re.compile(r'guardabarros|pinza|disco de freno|llanta|rueda|neum[aá]tic|horquilla|intermitente|luz|faro|amortiguador|suspensi[oó]n|reflector|catadi[oó]ptrico|eje', re.I)
def mtok(s): return re.sub(r'[^a-z0-9]', '', (s or '').lower())
MODEL_IN_TITLE = re.compile(r'\b(?:Niu KQ\w+|KQi\s?\w+|Mi ?\d\w*(?: ?(?:Pro|Max|Lite|Go|Ultra|Plus))?|Zt3 ?pro|ZT3 ?Pro|Ninebot (?:Max )?G\d\w*|Max G\d\w*|F\d{2}\w*|M365|1S)\b', re.I)
def check(p):
    t, b, tags, ty = p['title'] or '', p['body_html'] or '', p.get('tags') or [], p.get('product_type') or ''
    bt = txt(b); L = lis(b); R = []
    for g in tags:
        if ':' not in g and re.match(r'^\d+ ', g) and g != 'ewheel': R.append(('A', 'tag_cortado', f'tag «{g}» (a model name was split at a comma)')); break
    if re.search(r'Volution 8,(?!\d)', bt) or re.search(r'\b\d,\s*$', bt): R.append(('A', 'compat_cortada', 'list cut at «8,»'))
    if OTHER.search(bt) and 'tipo:' in ' '.join(tags) and not OTHER.search(t) and not re.search(r'c[aá]mara|m[oó]vil|soporte de m[oó]vil|tel[eé]fono|gopro|holder', t + ty, re.I): R.append(('A', 'cuerpo_otro_vehiculo', OTHER.search(bt).group(0)))
    if LIGHT_TPL.search(bt) and not LIGHT_TYPE.search(t + ' ' + ty): R.append(('A', 'plantilla_luz_otra_pieza', LIGHT_TPL.search(bt).group(0)))
    for x in L:
        parts = [s.strip() for s in x.rstrip('.').split(',')]
        if len(parts) >= 4 and all(len(s.split()) <= 5 and s[:1].islower() for s in parts) and not re.search(r'\b(es|son|para|con)\b', x): R.append(('A', 'seo_keywords', x[:90])); break
    seen = collections.Counter(re.sub(r'\W+', ' ', x.lower()).strip() for x in L if len(x) > 25)
    d = [k for k, n in seen.items() if n > 1]
    if d: R.append(('A', 'vineta_repetida', d[0][:80]))
    mt = [g[7:] for g in tags if g.startswith('modelo:')]
    if mt:
        for m in MODEL_IN_TITLE.findall(t):
            k = mtok(m)
            if k and not any(k in mtok(x) or mtok(x) in k for x in mt): R.append(('B', 'modelo_titulo_sin_tag', f'«{m}» is in the title, not in the model tags {mt[:3]}')); break
    if POS_PARTS.search(t) and not POS_T.search(t):
        pb = set(re.findall(r'\b(delantero|delantera|trasero|trasera)\b', bt.lower()))
        if len({x[:5] for x in pb}) == 1: R.append(('B', 'posicion_no_indicada', f'title has no position, body says {sorted(pb)}'))
    return R
def selftest():
    def P(title, body, tags=None, ty='Pieza'): return {'title': title, 'body_html': body, 'tags': tags or ['tipo:mecanica'], 'product_type': ty}
    ks = lambda p: {k for c, k, m in check(p)}
    assert 'cuerpo_otro_vehiculo' in ks(P('Pantalla Xiaomi Mi5', '<p>restaurar la funcionalidad del smartphone.</p>')) and 'cuerpo_otro_vehiculo' not in ks(P('Pantalla Xiaomi Mi5', '<p>Si el patinete estaba vinculado a un número de teléfono, actívalo.</p>'))
    assert 'plantilla_luz_otra_pieza' in ks(P('Guardabarros trasero Ecoxtrem', '<p>Segura: aumenta la visibilidad del patinete eléctrico en condiciones de poca luz.</p>')) and 'plantilla_luz_otra_pieza' not in ks(P('Luz trasera Ecoxtrem', '<p>aumenta la visibilidad del patinete eléctrico.</p>', ty='Luces'))
    assert 'compat_cortada' in ks(P('Pastilla', '<p>Compatible con: Cecotec Outsider E-Volution 8, Hitway H5</p>')) and 'compat_cortada' not in ks(P('Pastilla', '<p>Compatible con: Cecotec Outsider E-Volution 8.5 Phoenix, Hitway H5</p>'))
    assert 'tag_cortado' in ks(P('Rueda', '<p>x</p>', ['ewheel', '5 Phoenix'])) and 'tag_cortado' not in ks(P('Rueda', '<p>x</p>', ['ewheel', 'modelo:Xiaomi 1S']))
    assert 'seo_keywords' in ks(P('Display', '<ul><li>display waterproof patinete eléctrico, display S866, accesorios patinete Smartgyro, display nuevo</li></ul>')) and 'seo_keywords' not in ks(P('Display', '<ul><li>Resistente: soporta lluvia, polvo y golpes en el uso diario del patinete.</li></ul>'))
    assert 'vineta_repetida' in ks(P('Disco', '<ul><li>Comprueba el modelo de tu patinete antes de comprar para asegurar compatibilidad.</li><li>Comprueba el modelo de tu patinete antes de comprar para asegurar compatibilidad.</li></ul>')) and 'vineta_repetida' not in ks(P('Disco', '<ul><li>Comprueba el modelo de tu patinete antes de comprar.</li><li>Resistente al uso diario y a la lluvia ligera.</li></ul>'))
    assert 'posicion_no_indicada' in ks(P('Kit guardabarros Xiaomi Mi4 Go', '<p>Kit con guardabarros trasero.</p>')) and 'posicion_no_indicada' not in ks(P('Kit guardabarros trasero Xiaomi', '<p>Kit con guardabarros trasero.</p>'))
    assert 'modelo_titulo_sin_tag' in ks(P('Botonera Ninebot ZT3 Pro', '<p>x</p>', ['modelo:Ninebot F3 Pro E'])) and 'modelo_titulo_sin_tag' not in ks(P('Botonera Ninebot ZT3 Pro', '<p>x</p>', ['modelo:Ninebot ZT3 Pro EU']))
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__' and '--selftest' in sys.argv: selftest(); sys.exit(0)
if __name__ == '__main__' and '--eval' in sys.argv:
    snap, hf = sys.argv[sys.argv.index('--eval') + 1:][:2]
    P = json.load(open(f'{snap}/products-es.json')); H = json.load(open(hf)); byc = collections.defaultdict(set)
    for h in H: byc[h['clase']].add(h['id'])
    anyc = {h['id'] for h in H}
    out = collections.defaultdict(list)
    for p in P:
        for c, k, m in check(p): out[k].append(p['id'])
    REL = {'tag_cortado': ['numero_cortado', 'falta_tag_modelo'], 'compat_cortada': ['numero_cortado'], 'cuerpo_otro_vehiculo': ['cuerpo_otro_vehiculo', 'plantilla_otra_pieza'], 'plantilla_luz_otra_pieza': ['plantilla_otra_pieza'], 'seo_keywords': ['texto_seo_residual', 'vineta_keywords_seo'], 'vineta_repetida': ['vineta_duplicada'], 'modelo_titulo_sin_tag': ['modelo_titulo_vs_tags', 'falta_tag_modelo'], 'posicion_no_indicada': ['posicion_no_indicada']}
    for k, ids in sorted(out.items()):
        rel = set().union(*[byc[c] for c in REL.get(k, [])]) if REL.get(k) else set()
        print(f'{k}: {len(ids)} alarms, in related Opus classes {len(set(ids) & rel)}, in any Opus class {len(set(ids) & anyc)}, related Opus total {len(rel)}')

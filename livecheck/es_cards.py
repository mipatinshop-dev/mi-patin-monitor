#!/usr/bin/env python3
"""24.12 ES-card checks for classes found by the full read of 3 291 cards (audit/cards-1224/RESUMEN-1224.md, 97 classes) that a script can catch.
check(p) -> [(cls, kind, msg)] for one ES product dict (title, body_html, tags, product_type). Used by es_consistency.product();
evaluate: python3 es_cards.py --eval <snap> <hallazgos-opus-1224.json>  (precision/recall against the reader's findings).
Kinds: A tag_cortado (tag cut at a comma: «5 Phoenix»), compat_cortada (list cut «E-Volution 8,»), cuerpo_otro_vehiculo (smartphone/photo/robotics text),
plantilla_luz_otra_pieza (lighting template on a non-light part), seo_keywords (bullet = list of keywords), vineta_repetida (two bullets with the same text),
B modelo_titulo_sin_tag (model in title is in no model tag), posicion_no_indicada (title has no front/rear, body says one)."""
import json, re, sys, html, collections
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))   # works under python3 -I
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def lis(h): return [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', h or '', re.S)]
OTHER = re.compile(r'smartphone|tel[eé]fono m[oó]vil|m[oó]viles?\b|fotograf[ií]a|grabaci[oó]n de v[ií]deo|rob[oó]tica|sector automotriz|recepci[oó]n y emisi[oó]n de se[ñn]al', re.I)
LIGHT_TPL = re.compile(r'iluminaci[oó]n clara y estable|visibilidad del patinete|ayuda a ser visto|ser visto por otros', re.I)
LIGHT_TYPE = re.compile(r'luz|luces|faro|intermitente|catadi[oó]ptric|reflect|reflector|piloto|led|foco|claxon|botonera|iluminaci|visibilidad|chaleco|ropa', re.I)
POS_T = re.compile(r'delanter|trasero|trasera|frontal|izquierd|derech|\bL\b|\bR\b|\(L\)|\(R\)|delante|atrás|rear|front', re.I)
POS_PARTS = re.compile(r'guardabarros|pinza|disco de freno|llanta|rueda|neum[aá]tic|horquilla|intermitente|luz|faro|amortiguador|suspensi[oó]n|reflector|catadi[oó]ptrico|eje', re.I)
def mtok(s): return re.sub(r'[^a-z0-9]', '', (s or '').lower())
MODEL_IN_TITLE = re.compile(r'\b(?:Niu KQ\w+|KQi\s?\w+|Mi ?\d\w*(?: ?(?:Pro|Max|Lite|Go|Ultra|Plus))?|Zt3 ?pro|ZT3 ?Pro|Ninebot (?:Max )?G\d\w*|Max G\d\w*|F\d{2}\w*|M365|1S)\b', re.I)

# 24.12 Opus found 774 cards with generic template bullets («Etiqueta: frase») on a part they do not fit. Each template -> words that must be in the first 4 words of the title.
_DISP = r'display|pantalla|panel|cuadro|lcd|kit electr'
_LIGHT = r'luz|luces|led|faro|piloto|intermitente|reflect|catadi|foco|botonera|kit de luces'
_TYRE = r'neum|rueda|cubierta|llanta'
_CAB = r'cable|cubre|funda|manguera|acelerador|alargador|extensi'
TEMPLATES = [
    ('Funcional: permite controlar', _DISP), ('Intuitivo: manejo sencillo', _DISP), ('Claro: muestra de forma', _DISP),
    ('Confiable: asegura una comunicaci', r'cable|cargador|acelerador|alargador|extensi|adaptador|conector'),
    ('Eficiente: iluminaci', _LIGHT), ('Segura: aumenta la visibilidad', _LIGHT + '|chaleco'), ('Cómodo: ayuda a absorber', _TYRE), ('Seguro: mejora la adherencia', _TYRE),
    ('Flexible: longitud y dise', _CAB), ('Protector: ayuda a reducir salpicaduras', r'guardabarros|aleta|soporte'),
]
def plantilla_otra_pieza(title, body_txt):
    w = title.lower().replace('-', ' ').split(); L = []
    for pref, rx in TEMPLATES:
        head = ' '.join(w[:2] if rx == _DISP else w[:4])
        if pref.lower() in body_txt.lower() and not re.search(rx, head): L.append(pref)
    return L

# 24.12 typos seen in ES cards (Opus titulo_mal_escrito/texto_roto, verified by the corrector): word -> correct. Whole word, case-insensitive.
TYPOS = {'kurin': 'kukirin', 'ousider': 'outsider', 'disipaión': 'disipación', 'exclusivamentes': 'exclusivamente', 'frenno': 'freno', 'téton': 'tetón', 'izquiera': 'izquierda', 'instrucciónes': 'instrucciones', 'mastil': 'mástil', 'delandero': 'delantero', 'caballate': 'caballete', 'xioami': 'xiaomi', 'xiami': 'xiaomi', 'amperage': 'amperaje', 'materiais': 'materiales', 'thuner': 'thunder', 'guardabrros': 'guardabarros', 'guadabarros': 'guardabarros', 'reflactante': 'reflectante', 'lanta': 'llanta', 'clable': 'cable', 'dimensions': 'dimensiones', 'dsiplay': 'display', 'bicletas': 'bicicletas', 'cityeye': 'cityneye', 'vicktory': 'viketory', 'cubrieta': 'cubierta', 'telescopica': 'telescópica', 'extraibles': 'extraíbles', 'suspension': 'suspensión', 'eléctronica': 'electrónica', 'alínéala': 'alinéala'}
# one spelling of model names across the catalogue (eWheel majority, 24.12 p1/norm_models.py): variant -> canonical
_MODELOS = [(re.compile(r'(?<![\w])G30LEII(?![\w])'), 'G30LE II'), (re.compile(r'(?<![\w])E-?rider ?360(?![\w])', re.I), 'eRIDER360'),
            (re.compile(r'(?<![\w])EWGA[ ]002(?![\w])'), 'EWGA-002'), (re.compile(r'(?<![\w])mi ?3 ?lite(?![\w])', re.I), 'Mi 3 Lite')]
def _noacc(x): return x.translate(str.maketrans('áéíóúñ', 'aeioun'))
_TYPO_RX = re.compile(r'(?<![\wáéíóúñ])(' + '|'.join(map(re.escape, TYPOS)) + r')(?![\wáéíóúñ])', re.I)
_BROKEN = [  # texto_roto: mechanical breaks
    (re.compile(r'[a-zñáéíóú]{3,}[.;][A-ZÁÉÍÓÚ][a-záéíóú]+'), 'no space after full stop'),
    (re.compile(r',[a-záéíóúñ]{3,}'), 'no space after comma'),
    (re.compile(r'\b(?:para|con|del|los|las|por|sin)[A-Z][a-z]{3,}'), 'two words glued'),
    (re.compile(r'(?i)seg[uú]n (?:indica|se indica|su nombre)[^.]{0,30}(?:t[ií]tulo|descripci[oó]n|nombre)|no se indica una lista de modelos|no es una pieza de patinete'), 'writer note left in text'),
    (re.compile(r'(?i)\b(?:para|de|con|y|el|la|los|las|un|una|del|al|en)\s+(?:para|de|con|y|el|la|los|las|un|una|del|al|en)\s+(?:para|de|con|y|el|la)\b'), 'doubled little words'),
]
_BIKE = re.compile(r'bicicletas? de (?:monta[ñn]a|carretera)|ciclistas|motoristas|otros veh[ií]culos|veh[ií]culos de dos ruedas|reparaci[oó]n de m[oó]viles|frenos de bicicleta', re.I)
def check(p):
    t, b, tags, ty = p['title'] or '', p['body_html'] or '', p.get('tags') or [], p.get('product_type') or ''
    bt = txt(b); L = lis(b); R = []
    for g in tags:
        if ':' not in g and re.match(r'^\d+ ', g) and g != 'ewheel': R.append(('A', 'tag_cortado', f'tag «{g}» (a model name was split at a comma)')); break
    if _BIKE.search(bt) and not re.search(r'bici|ebike|bike|mtb|ciclis|moto', t + ' ' + ty + ' ' + ' '.join(tags), re.I): R.append(('A', 'cuerpo_otro_vehiculo', _BIKE.search(bt).group(0)))
    if re.search(r'Volution 8,(?!\d)', bt) or re.search(r'\b\d,\s*$', bt): R.append(('A', 'compat_cortada', 'list cut at «8,»'))
    if OTHER.search(bt) and 'tipo:' in ' '.join(tags) and not OTHER.search(t) and not re.search(r'c[aá]mara|m[oó]vil|soporte de m[oó]vil|tel[eé]fono|gopro|holder', t + ty, re.I): R.append(('A', 'cuerpo_otro_vehiculo', OTHER.search(bt).group(0)))
    if LIGHT_TPL.search(bt) and not LIGHT_TYPE.search(t + ' ' + ty): R.append(('A', 'plantilla_luz_otra_pieza', LIGHT_TPL.search(bt).group(0)))
    mm = next((m for m in _TYPO_RX.finditer(t + ' ' + bt) if not (m.group(1).isupper() and _noacc(m.group(1).lower()) == _noacc(TYPOS[m.group(1).lower()]))), None)   # an ALL-CAPS name without accent is style, not a typo
    if mm: R.append(('A', 'titulo_mal_escrito', f'«{mm.group(1)}» -> «{TYPOS[mm.group(1).lower()]}»'))
    for rx_, canon in _MODELOS:
        mv = next((m for m in rx_.finditer(t + ' ' + bt) if m.group(0) != canon), None)
        if mv: R.append(('B', 'modelo_escritura_variante', f'«{mv.group(0)}» -> «{canon}» (one spelling, eWheel majority)')); break
    for rx_, why in _BROKEN:
        mb = rx_.search(bt) or rx_.search(t)
        if mb: R.append(('A', 'texto_roto', f'{why}: «{mb.group(0)[:50]}»'))
    for pf in plantilla_otra_pieza(t, bt): R.append(('A', 'plantilla_otra_pieza', f'template «{pf}…» on «{t[:40]}»'))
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
    assert 'plantilla_otra_pieza' in ks(P('Cable bus Xiaomi Mi4 display', '<ul><li>Funcional: permite controlar los modos de conducción y supervisar el estado.</li></ul>')) and 'plantilla_otra_pieza' not in ks(P('Pantalla display Xiaomi Mi4', '<ul><li>Funcional: permite controlar los modos de conducción y supervisar el estado.</li></ul>'))
    assert 'plantilla_otra_pieza' in ks(P('Cámara de aire 14x2,5', '<ul><li>Cómodo: ayuda a absorber mejor las irregularidades del terreno.</li></ul>')) and 'plantilla_otra_pieza' not in ks(P('Neumático tubeless 10x2', '<ul><li>Cómodo: ayuda a absorber mejor las irregularidades del terreno.</li></ul>'))
    assert 'modelo_escritura_variante' in ks(P('Cargador Ninebot Max G30LEII', '<p>x</p>')) and 'modelo_escritura_variante' in ks(P('Cámara Xiaomi mi3 lite', '<p>x</p>')) and not ks(P('Cámara Ninebot Max G30LE II eRIDER360 Mi 3 Lite EWGA-002', '<p>x</p>')) & {'modelo_escritura_variante'}
    assert 'titulo_mal_escrito' not in ks(P('Raptor EVO SUSPENSIÓN', '<p>El SMG RAPTOR EVO SUSPENSION está diseñado</p>')) and 'titulo_mal_escrito' in ks(P('Raptor EVO suspension', '<p>x</p>'))
    assert 'titulo_mal_escrito' in ks(P('Soporte de guadabarros trasero', '<p>x</p>')) and 'titulo_mal_escrito' not in ks(P('Soporte de guardabarros trasero', '<p>x</p>'))
    assert 'texto_roto' in ks(P('Cable', '<p>Mejora la funcionalidad.Su diseño es sólido.</p>')) and 'texto_roto' in ks(P('Cable', '<p>Neumático plegable 20x4.0,diseñado para uso.</p>')) and 'texto_roto' in ks(P('Cable', '<ul><li>Compatible con, según indica el título del producto</li></ul>')) and 'texto_roto' not in ks(P('Cable', '<p>Mejora la funcionalidad. Su diseño es sólido, 1.5m, v2.0 y 3,5.</p>'))
    assert 'cuerpo_otro_vehiculo' in ks(P('Pinza de freno Xiaomi', '<p>Apto para bicicletas de montaña y otros vehículos de dos ruedas.</p>')) and 'cuerpo_otro_vehiculo' not in ks(P('Pinza de freno bicicleta MTB', '<p>Apto para bicicletas de montaña.</p>'))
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

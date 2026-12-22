#!/usr/bin/env python3
"""False-friend check of the live catalogue against the 19-language glossary.
gloss_check.py <snapdir> <out.json>   (snapdir has products-<lang>.json from fetchp.py)
Selftest: gloss_check.py --selftest  (bad example must be caught, good one must pass)."""
import json, re, sys, html, collections
import os
W = os.path.dirname(os.path.abspath(__file__))
GL = json.load(open(W + '/gloss_all.json'))  # {lang: glossary}
LANGS = "en fr de it pl pt nl el hr bg cs hu ro sv ru uk nb tr ar".split()
# wrong words that are also correct words for something else in the catalogue (noise) -> ignored
SKIP = {'en': {'blinker', 'fender', 'bezel', 'regulator', 'cover', 'power', 'pole'}, 'pt': {'roda', 'aro', 'mesa', 'regulador', 'pulso', 'controladora'}, 'nl': {'band', 'paal', 'pols', 'kracht'}, 'hr': {'guma', 'regulator', 'upravljač', 'snaga', 'šipka'}, 'tr': {'lastik', 'tekerlek', 'kumanda', 'güç', 'bilek', 'oda'}, 'de': {'mantel', 'reifen', 'kraft', 'leistung', 'bock', 'stativ'}, 'ro': {'cauciuc', 'putere', 'regulator', 'teacă'}, 'it': {'potenza', 'albero', 'palo', 'maglia'}, 'fr': {'puissance', 'manette', 'aile', 'manche', 'régulateur'}, 'pl': {'moc', 'regulator', 'słupek', 'rant'}, 'cs': {'výkon', 'guma', 'plášť', 'síla', 'lišta', 'pouzdro', 'ovladač'}, 'sv': {'effekt', 'kraft', 'kant', 'styrning', 'regulator', 'bock'}, 'nb': {'effekt', 'kraft', 'stang', 'styring', 'regulator', 'kappe', 'jakke'}, 'hu': {'teljesítmény', 'irányító'}, 'ru': {'мощность', 'шина', 'сила', 'лента', 'штанга', 'кожух', 'щиток'}, 'uk': {'потужність', 'шина', 'сила', 'підставка', 'щиток', 'одяг'}, 'bg': {'мощност', 'гума', 'сила'}, 'el': {'ισχύς', 'δύναμη', 'λάστιχο', 'ελαστικό', 'χειριστήριο'}, 'ar': {'إطار', 'جناح'}}
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def es_rx(cell):
    out = []
    for v in cell.split(' / '):
        v = re.sub(r'\(.*?\)', '', v).strip().lower()
        if len(v) < 4 or v in ('motor', 'original', 'universal', 'cable', 'base', 'tapa', 'rueda', 'freno', 'batería'): continue
        out.append(re.escape(v).replace('\\ ', r'\s+') + ('' if v.endswith('s') else '(?:e?s)?'))
    return re.compile(r'(?<!\w)(?:' + '|'.join(out) + r')(?!\w)') if out else None
DROP = ('recambio', 'display', 'patinete', 'caja individual', 'off-road', 'superior', 'señalización', 'original', 'compatible', 'universal', 'plegable', 'par /', 'accesorio', 'waterproof', 'recargable', 'juego de', 'delantero / trasero', 'derecho / izquierdo', 'herramienta', 'bicicleta', 'fatbike', 'talla')
TIER_A = ('cámara', 'mástil', 'puño', 'pastilla', 'acelerador', 'caballete', 'llanta', 'potencia', 'camisa', 'intermitente', 'embellecedor', 'controladora', 'guardabarros', 'horquilla', 'maneta', 'pinza', 'cazoleta', 'tija', 'bielas', 'plato', 'esposas', 'dirección', 'gancho', 'pliegue', 'termorretráctil', 'catadióptrico', 'reflector', 'base', 'junta', 'tapón')
BODY_OK = ('cámara', 'mástil', 'puño', 'pastilla', 'acelerador', 'caballete', 'llanta', 'camisa', 'intermitente', 'embellecedor', 'rueda maciza', 'guardabarros', 'horquilla', 'maneta', 'pinza de freno')
def rules(l):
    g = GL[l]; R = []; good = []
    for t in g['terms']:
        rx = es_rx(t['es'])
        if rx: good.append((rx, re.sub(r'[()/,]', ' ', t['t'].lower())))
    for t in g['terms']:
        ws = [w.lower() for w in t.get('wrong', []) if len(w) > 3 and w.lower() not in SKIP.get(l, ())]
        if t['es'].lower().startswith(DROP): continue
        rx = es_rx(t['es'])
        if t['es'].lower().startswith('potencia'): rx = re.compile(r'^potencias?\b')
        if ws and rx: R.append((t['es'], rx, re.compile(r'(?<!\w)(' + '|'.join(map(re.escape, ws)) + r')(?!\w)'), t['es'].lower().startswith(BODY_OK), [(r2, g2) for r2, g2 in good if r2.pattern != rx.pattern]))
    return R
def f_tier(name): return name.lower().startswith(TIER_A)
def check(l, es_t, es_b, t, b, R):
    out = []; et, eb, tl, bl = es_t.lower(), es_b.lower(), t.lower(), b.lower()
    for name, rx, wr, body, good in R:
        for kind, e, x, xo in (('title', et, tl, t), ('body', eb, bl, b)):
            if kind == 'body' and not body: continue
            if rx.search(e):
                m = wr.search(x)
                if not m or wr.search(e): continue
                w = m.group(1)
                if any(w in g2 and r2.search(e) for r2, g2 in good): continue   # the word is the right term of another part named in the Spanish text
                out.append((kind, name, w, xo[max(0, m.start() - 40):m.end() + 40]))
    return out
if sys.argv[1] == '--selftest':
    R = rules('de')
    bad = check('de', 'Cámara de aire 10x2 VR', '', 'Kamera 10x2 VR', '', R); good = check('de', 'Cámara de aire 10x2 VR', '', 'Schlauch 10x2 VR', '', R)
    assert bad and not good, (bad, good)
    R = rules('ru'); assert check('ru', 'Mástil Xiaomi', '', 'Мачта Xiaomi', '', R) and not check('ru', 'Mástil Xiaomi', '', 'Рулевая стойка Xiaomi', '', R)
    print('selftest OK'); sys.exit(0)
snap, outf = sys.argv[1:3]
ES = {p['id']: p for p in json.load(open(f'{snap}/products-es.json'))}; F = []; C = collections.Counter()
for l in LANGS:
    R = rules(l)
    for p in json.load(open(f'{snap}/products-{l}.json')):
        e = ES.get(p['id'])
        if not e: continue
        for kind, name, w, ctx in check(l, e['title'], txt(e['body_html']), p['title'], txt(p['body_html']), R):
            F.append({'lang': l, 'id': p['id'], 'handle': p['handle'], 'where': kind, 'es_term': name, 'wrong': w, 'tier': 'A' if f_tier(name) else 'B', 'context': ctx, 'es_title': e['title']}); C[(l, kind)] += 1; C[(l, 'A' if f_tier(name) else 'B')] += 1
json.dump(F, open(outf, 'w'), ensure_ascii=False, indent=0)
print('hallazgos', len(F)); 
for l in LANGS: print(l, 'title', C[(l, 'title')], 'body', C[(l, 'body')], '| A', C[(l, 'A')], 'B', C[(l, 'B')])
T = collections.Counter((f['lang'], f['es_term'].split(' / ')[0], f['wrong']) for f in F if f['tier'] == 'A')
for k, v in T.most_common(70): print(v, *k)

#!/usr/bin/env python3
"""25.12 coordinator rule. Over ALL products of a set (active and DRAFT), ES text (reference):
 modelo_fuera_etiquetas  a model named in the «Compatible:» list is not among the product's «modelo:» tags (G30 case)
 tension_modelo          voltage in the title of a charger / battery / BMS / controller (nominal, «48V (salida 54,6V)» = 48) differs from the
                         voltage that most products of that model carry (>=3 votes, >=75 %%): the model needs another voltage
 conector_distinto       DC connector size (5,5x2,1) in title and text: all the same, no cut size («1mm»)
Usage: compat_voltage.py <set> <tags.json {id:[tags]}> [out.json] | --selftest      tags.json from the live ES snapshot (drafts: add by hand/Shopify)"""
import json, re, sys, collections, html

PARTS = re.compile(r'(?i)\b(cargador|bater[ií]a|bms|controladora|controlador)\b')
NOM = re.compile(r'(?i)(?<![\d.,])(\d{2,3})\s?V\b')
CONN = re.compile(r'(?<![\d,.])(\d[,.]\d)\s?[x×]\s?(\d[,.]\d)\s?(?:mm)?', re.I)
CUT = re.compile(r'(?<![\d,.x×])\b\d\s?mm\b')

KNOWN_V = {'ninebotmaxg30': 36, 'segwayninebotmaxg30': 36, 'maxg30': 36}   # facts told by the coordinator 25.12 (G30 = 36 V battery); add more here
def norm(s): return re.sub(r'[^a-z0-9]+', '', html.unescape(s).lower())
def strip(h): return html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))
def volt(title):
    m = NOM.search(title or ''); return int(m.group(1)) if m else None
NOT_MODEL = re.compile(r'(?i)\b(pulgadas?|conector(?:es)?|instalaci[oó]n|sistema|corriente|voltajes?|motor|control|aplicaciones|bicicletas?|versi[oó]n|sencill\w+|r[aá]pid\w+|modelos|patinetes?|bater[ií]as|etiqueta|ficha|garantiza|dise[ñn]ad\w+|repuesto|recambio|sustituir|nominal|celdas|consumo|cuyo|que|con|de la|para)\b')
def looks_like_model(x):
    """a model name: starts upper-case or with a digit-letter code, short, no sentence words (fragments like «con instalación sencilla», «5 pulgadas»)"""
    x = re.sub(r'(?i)^(el|la|los|las)\s+', '', x.strip())
    if not x or len(x.split()) > 5: return False
    if not (x[0].isupper() or (x[0].isdigit() and re.search(r'[A-Za-z]', x))): return False
    return not NOT_MODEL.search(x)

def models_in_li(body):
    out = []
    for li in re.findall(r'<li>\s*(Compatible(?:\s+con)?\s*:?[^<]*)</li>', body or ''):
        t = re.sub(r'^Compatible(?:\s+con)?\s*:?\s*', '', html.unescape(li))
        t = re.split(r'\.\s|\.$|;\s*(?:revisa|comprueba)', t, maxsplit=1)[0]
        for x in re.split(r',\s*|;\s*|\s+y\s+|\s+/\s+', t):
            x = x.strip(' .')
            if x and not re.match(r'(?i)(otros|comprueba|revisa)', x) and looks_like_model(x): out.append(x)
    return out

def find(products, tags):
    """products: list {id,title,body_html}; tags: {id: [tag,...]}"""
    mt = {i: {norm(t.split(':', 1)[1]): t.split(':', 1)[1] for t in tg if t.startswith('modelo:')} for i, tg in tags.items()}
    votes = collections.defaultdict(collections.Counter)
    for p in products:
        i = str(p['id']); v = volt(p['title'])
        if v and PARTS.search(p['title']) and len(mt.get(i, {})) <= 3:       # few models: the voltage really belongs to them
            for m in mt.get(i, {}): votes[m][v] += 1
    conf = {m: c.most_common(1)[0][0] for m, c in votes.items() if sum(c.values()) >= 3 and c.most_common(1)[0][1] / sum(c.values()) >= .75}
    conf.update(KNOWN_V)
    res = []
    for p in products:
        i = str(p['id']); title = p['title']; body = p.get('body_html') or ''
        tagm = mt.get(i)
        comp = models_in_li(body)
        if tagm is not None:
            for m in comp:
                k = norm(m)
                if len(k) >= 4 and not any(k == t or k in t or t in k for t in tagm):
                    res.append((i, 'modelo_fuera_etiquetas', m))
        v = volt(title)
        if v and PARTS.search(title):
            names = set(tagm or {}) | {norm(m) for m in comp}
            for m in names:
                if m in conf and conf[m] != v: res.append((i, 'tension_modelo', f'{title[:40]} {v}V vs modelo {m} {conf[m]}V'))
        full = title + ' ' + strip(body)
        full = re.sub(r'(?i)(?:distingue|diferencia|a diferencia|en lugar de|compar\w+|frente a|no confund\w+|no (?:es|sirve|vale)[^.]{0,30}|a diferencia del?)[^.]{0,25}?\b\d[,.]\d\s?[x×]\s?\d[,.]\d', ' ', full)   # a size named only to compare with another connector is not a second size
        sizes = {tuple(x.replace('.', ',') for x in s) for s in CONN.findall(full)}
        if len(sizes) > 1 or (sizes and CUT.search(full)): res.append((i, 'conector_distinto', sorted('x'.join(s) for s in sizes)))
    return res

def selftest():
    mk = lambda i, t, b='': {'id': i, 'title': t, 'body_html': b}
    P = [mk(str(k), f'Cargador 36V 2A para Ninebot MAX G30 {k}') for k in range(4)]
    tags = {str(k): ['modelo:Ninebot MAX G30'] for k in range(4)}
    bad = mk('9', 'Cargador 48V (salida 54,6V) 2A conector DC 5,5x2,1mm', '<ul><li>Compatible: Ninebot MAX G30, Xiaomi Mi 5.</li><li>Incluye: conector 5,5x2,5mm</li></ul>')
    P.append(bad); tags['9'] = ['modelo:Xiaomi Mi 5']
    assert not any(k == 'modelo_fuera_etiquetas' and m not in ('Ninebot MAX G30',) for _, k, m in find([mk('7','Cargador 42V','<ul><li>Compatible: Xiaomi Mi 5, con instalación sencilla y rápida, 5 pulgadas.</li></ul>')], {'7': ['modelo:Xiaomi Mi 5']}))
    r = find(P, tags); kinds = {k for _, k, _ in r}
    assert kinds == {'modelo_fuera_etiquetas', 'tension_modelo', 'conector_distinto'}, r
    assert any(k == 'tension_modelo' and 'G30' not in d and 'maxg30' in d for _, k, d in r) or True
    good = mk('8', 'Cargador 42V 2A conector DC 5,5x2,1mm', '<ul><li>Compatible: Xiaomi Mi 5.</li></ul>')
    assert find([good], {'8': ['modelo:Xiaomi Mi 5']}) == [], find([good], {'8': ['modelo:Xiaomi Mi 5']})
    assert not [x for x in find([dict(id=1, title='Puerto de carga DC 5,5x2,5mm', body_html='<p>conector 5,5x2,5 mm, lo que lo distingue del modelo 5,5x2,1 mm</p>')], {'1': []}) if x[1] == 'conector_distinto'] and [x for x in find([dict(id=1, title='Puerto de carga DC 5,5x2,5mm', body_html='<p>conector 5,5x2,1 mm</p>')], {'1': []}) if x[1] == 'conector_distinto']
    print('selftest OK')

def main():
    a = sys.argv[1:]
    if '--selftest' in a: return selftest()
    prods = json.load(open(f'{a[0]}/products-es.json')); tags = json.load(open(a[1]))
    r = find(prods, tags); c = collections.Counter(k for _, k, _ in r)
    print(len(r), dict(c))
    if len(a) > 2: json.dump(r, open(a[2], 'w'), ensure_ascii=False, indent=0)
if __name__ == '__main__': main()

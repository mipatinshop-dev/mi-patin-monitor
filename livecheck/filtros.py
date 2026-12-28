#!/usr/bin/env python3
"""Los filtros de las categorías filtran de verdad (gratis, solo lectura, sin navegador).

Para cada categoría pide la página con cada filtro puesto y comprueba lo que vería el comprador:
  - disponibilidad: «en existencia» + «agotado» = total; con «en existencia» ninguna tarjeta dice Agotado, y al revés;
  - tipo de producto: cada valor da resultados, la suma de todos los valores = total;
  - precio: «hasta X» solo muestra precios ≤ X, «desde X» solo ≥ X, y las dos mitades suman el total;
  - el número de tarjetas de la primera página cuadra con el contador.
uso:  [PREVIEW_THEME_ID=<id>] [COLECCIONES=a,b] [LANGS=es,de] python3 filtros.py [OUTDIR]     (~15 peticiones por categoría, 1 cada 1,5 s)
      python3 filtros.py --selftest
código: 0 bien, 1 problemas, 2 a ciegas.
"""
import html, os, re, subprocess, sys, time, urllib.parse

BASE = (os.environ.get('STORE') or 'https://tienda.mi-patin.es').rstrip('/')
PV = (os.environ.get('PREVIEW_THEME_ID') or '').strip()
JAR = '/tmp/filtros_cookies_%d.txt' % os.getpid()   # 23.12: ?preview_theme_id answers 302 + cookie; without -L and a jar the script was blind
SPEC_MAX = int(os.environ.get('SPEC_MAX') or 12)   # metafield values tried per filter and category
def cols_from_export(d, kind):
    """COLECCIONES=@hubs|@smart|@estilo (needs EXPORT_DIR = cat_export/out): hubs (12), smart collections with >0 products, estilo-*. 28.12: before, only 4 categories were ever checked."""
    import json
    C = json.load(open(os.path.join(d, 'collections.json')))
    if kind == '@hubs': return [c['handle'] for c in C if any(k.startswith('mp_hub') for k in c['mf']) and c['n']]
    if kind == '@estilo': return [c['handle'] for c in C if c['handle'].startswith('estilo') and c['n']]
    if kind == '@smart': return [c['handle'] for c in C if c['ruleSet'] and c['n'] and c['handle'] not in ('all', 'envio-general-sin-vehiculos') and not c['handle'].startswith('envio-')]
    return []
_cs = os.environ.get('COLECCIONES') or 'cascos-chalecos,candados-alarmas,cargadores,frenos'
COLS = [c for p in _cs.split(',') for c in (cols_from_export(os.environ.get('EXPORT_DIR', 'cat_export/out'), p) if p.startswith('@') else [p]) if c]
LANGS = [c for c in (os.environ.get('LANGS') or 'es').split(',') if c]
UA = 'mp-livecheck/1.1'
PAGE = 24


def parse(page):
    """HTML de una categoría -> {count, cards:[(precio, agotado)], types:[valores], theme}"""
    m = re.search(r'data-results-count="(\d+)"', page)
    cards = []
    for c in re.split(r'<product-card[\s>]', page)[1:]:
        c = c.split('</product-card>')[0]
        t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style|template)[^>]*>.*?</\1>', ' ', c, flags=re.S)))
        p = re.search(r'(\d{1,3}(?:\.\d{3})*,\d\d)\s*€', t)
        cards.append((float(p.group(1).replace('.', '').replace(',', '.')) if p else None, bool(re.search(r'class="[^"]*(?:sold-out|agotado|is-out)', c) or re.search(r'\bAgotado\b|\bSold out\b|\bAusverkauft\b', t))))
    types = []
    for v in re.findall(r'<input[^>]*name="filter\.p\.product_type"[^>]*value="([^"]*)"', page):
        v = html.unescape(v)
        if v not in types:
            types.append(v)
    th = re.search(r'Shopify\.theme = \{[^}]*"id":(\d+)', page)
    spec = {}   # 28.12: metafield filters (mp_spec: medida de neumático, diámetro, voltaje, conector, talla ...) {param: [values]}
    for k, v in re.findall(r'<input[^>]*name="(filter\.p\.m\.[^"]+)"[^>]*value="([^"]*)"', page):
        v = html.unescape(v)
        if v not in spec.setdefault(k, []):
            spec[k].append(v)
    return {'count': int(m.group(1)) if m else None, 'cards': cards, 'types': types, 'theme': th.group(1) if th else '', 'spec': spec}


def judge(col, base, r):
    """base = página sin filtro; r = {'a1','a0','types':{valor: pág}, 'lte','gte','x'} (páginas ya parseadas). Devuelve problemas."""
    P = []
    add = lambda s: P.append(f'{col}: {s}')
    n = base['count']
    def grid(name, pg):
        if pg['count'] and len(pg['cards']) != min(pg['count'], PAGE):
            add(f'filtro {name}: el contador dice {pg["count"]} y la primera página muestra {len(pg["cards"])} tarjetas')
    grid('sin filtro', base)   # 28.12: the unfiltered page itself (Estilo: «6 artículos», 1-3 tarjetas)
    for param, vals in (r.get('spec') or {}).items():
        tot = 0
        for v, pg in vals.items():
            if not pg['count']:
                add(f'{param.split(".")[-1]} «{v}»: 0 resultados')
            else:
                tot += pg['count']
            grid(f'{param.split(".")[-1]} «{v}»', pg)
        if param.split('.')[-1] != 'conector' and tot > n * 1.0001 and len(vals) == len(base['spec'].get(param, [])):
            add(f'{param.split(".")[-1]}: la suma de valores ({tot}) supera el total {n}')
    a1, a0 = r.get('a1'), r.get('a0')
    if a1 and a0:
        if a1['count'] + a0['count'] != n:
            add(f'disponibilidad: en existencia {a1["count"]} + agotado {a0["count"]} ≠ total {n}')
        if not a1['count']:
            add('filtro «en existencia»: 0 resultados')
        bad = sum(1 for p, out in a1['cards'] if out)
        if bad:
            add(f'filtro «en existencia»: {bad} tarjetas dicen Agotado')
        bad = sum(1 for p, out in a0['cards'] if not out)
        if bad:
            add(f'filtro «agotado»: {bad} tarjetas no dicen Agotado')
        grid('«en existencia»', a1); grid('«agotado»', a0)
    ts = r.get('types') or {}
    if ts:
        for v, pg in ts.items():
            if not pg['count']:
                add(f'tipo «{v}»: 0 resultados')
            grid(f'tipo «{v}»', pg)
        if len(ts) == len(base['types']) and sum(pg['count'] or 0 for pg in ts.values()) != n:
            add(f'tipo de producto: la suma de los valores ({sum(pg["count"] or 0 for pg in ts.values())}) ≠ total {n}')
    lte, gte, x = r.get('lte'), r.get('gte'), r.get('x')
    if lte and gte:
        bad = [p for p, _ in lte['cards'] if p is not None and p > x + 0.001]
        if bad:
            add(f'precio hasta {x} €: aparecen precios mayores ({bad[:3]})')
        bad = [p for p, _ in gte['cards'] if p is not None and p < x - 0.001]
        if bad:
            add(f'precio desde {x} €: aparecen precios menores ({bad[:3]})')
        if lte['count'] + gte['count'] != n:
            add(f'precio: hasta {x} € ({lte["count"]}) + desde {x},01 € ({gte["count"]}) ≠ total {n}')
        grid(f'precio hasta {x}', lte); grid(f'precio desde {x}', gte)
    return P


def selftest():
    pg = lambda count, cards, types=(): {'count': count, 'cards': cards, 'types': list(types), 'theme': '1'}
    ok = [(19.95, False)] * 8
    base = pg(10, ok + [(49.0, True)] * 2, ['A', 'B'])
    good = {'a1': pg(8, ok), 'a0': pg(2, [(49.0, True)] * 2), 'types': {'A': pg(6, ok[:6]), 'B': pg(4, ok[:4])}, 'lte': pg(8, ok), 'gte': pg(2, [(49.0, True)] * 2), 'x': 30}
    T = [(good, False),
         ({**good, 'a1': pg(8, ok[:7] + [(19.95, True)])}, True),            # agotado dentro de «en existencia»
         ({**good, 'a0': pg(2, [(49.0, False)] * 2)}, True),                 # en stock dentro de «agotado»
         ({**good, 'a1': pg(7, ok[:7])}, True),                              # no suma el total
         ({**good, 'types': {'A': pg(6, ok[:6]), 'B': pg(0, [])}}, True),    # un valor sin resultados
         ({**good, 'types': {'A': pg(6, ok[:6]), 'B': pg(3, ok[:3])}}, True),  # la suma no cuadra
         ({**good, 'lte': pg(8, ok[:7] + [(35.0, False)])}, True),           # precio mayor que el límite
         ({**good, 'gte': pg(2, [(49.0, True), (12.0, True)])}, True),       # precio menor que el límite
         ({**good, 'lte': pg(9, ok + [(29.0, False)])}, True),               # mitades no suman
         ({**good, 'a1': pg(8, ok[:5])}, True),                              # contador ≠ tarjetas
         ]
    bad = 0
    for r, want in T:
        got = bool(judge('c', base, r))
        if got != want:
            bad += 1; print('FALLO', want, judge('c', base, r))
    # 28.12 cases: unfiltered grid shorter than counter (Estilo), spec filter value with 0 results or cards != count
    shortbase = pg(6, ok[:2], ['A', 'B']); shortbase['spec'] = {}
    if not judge('c', shortbase, {**good, 'types': {}, 'a1': pg(5, ok[:5]), 'a0': pg(1, [(49.0, True)]), 'lte': pg(6, ok[:6]), 'gte': pg(0, [])}):
        bad += 1; print('FALLO: base grid not checked')
    sb = {**base, 'spec': {'filter.p.m.mp_spec.voltaje': ['36 V', '48 V']}}
    gs = {**good, 'spec': {'filter.p.m.mp_spec.voltaje': {'36 V': pg(6, ok[:6]), '48 V': pg(4, ok[:4])}}}
    if judge('c', sb, gs): bad += 1; print('FALLO good spec', judge('c', sb, gs))
    for sp in ({'36 V': pg(6, ok[:6]), '48 V': pg(0, [])}, {'36 V': pg(6, ok[:6]), '48 V': pg(4, ok[:2])}, {'36 V': pg(9, ok[:9]), '48 V': pg(4, ok[:4])}):
        if not judge('c', sb, {**good, 'spec': {'filter.p.m.mp_spec.voltaje': sp}}): bad += 1; print('FALLO bad spec not caught')
    sample = '<x data-results-count="2"><product-card class="a"><span class="price">1.019,95 €</span> En stock</product-card><product-card a><span>Agotado</span> 9,95 €</product-card><input type="checkbox" name="filter.p.product_type" value="Cascos &amp; m&aacute;s">'
    p = parse(sample)
    if p['spec'] != {}: bad += 1; print('FALLO parse spec', p)
    ps = parse('<x data-results-count="1"><product-card a>9,95 €</product-card><input name="filter.p.m.mp_spec.voltaje" value="36 V"><input name="filter.p.m.mp_spec.voltaje" value="36 V">')
    if ps['spec'] != {'filter.p.m.mp_spec.voltaje': ['36 V']}: bad += 1; print('FALLO parse spec2', ps)
    if p['count'] != 2 or p['cards'] != [(1019.95, False), (9.95, True)] or p['types'] != ['Cascos & más']:
        bad += 1; print('FALLO parse', p)
    print(f'filtros selftest: {len(T) + 5} casos, {bad} fallos')
    return 1 if bad else 0


def get(path, params):
    q = urllib.parse.urlencode(params + ([('preview_theme_id', PV)] if PV else []), quote_via=urllib.parse.quote)
    url = BASE + path + ('?' + q if q else '')
    for k in range(3):
        r = subprocess.run(['curl', '-s', '-g', '-L', '-b', JAR, '-c', JAR, '-m', '40', '-A', UA, '-w', '\n%{http_code}', url], capture_output=True, text=True)
        time.sleep(1.5)
        body, _, code = r.stdout.rpartition('\n')
        if code == '200' and 'data-results-count' in body:
            return parse(body)
        time.sleep(20 * (k + 1))
    return None


def main():
    out_dir = next((a for a in sys.argv[1:] if not a.startswith('-')), 'livecheck-out')
    probs, notes, done, blind = [], [], 0, 0
    for lang in LANGS:
        pre = '' if lang == 'es' else '/' + lang
        for col in COLS:
            path, name = f'{pre}/collections/{col}', f'[{lang}] {col}'
            base = get(path, [])
            if not base or not base['count'] or (PV and base['theme'] != PV):
                blind += 1; notes.append(f'NO VERIFICADO {name}: la categoría no cargó o no es la copia {PV}'); continue
            r = {'a1': get(path, [('filter.v.availability', '1')]), 'a0': get(path, [('filter.v.availability', '0')]), 'types': {}}
            for v in base['types'][:14]:
                r['types'][v] = get(path, [('filter.p.product_type', v)])
            prices = sorted(p for p, _ in (r['a1'] or base)['cards'] if p)
            x = int(prices[len(prices) // 2]) if prices else 30
            r['x'] = x
            r['spec'] = {k: {v: get(path, [(k, v)]) for v in vs[:SPEC_MAX]} for k, vs in base['spec'].items()}
            r['lte'] = get(path, [('filter.v.price.lte', str(x))]); r['gte'] = get(path, [('filter.v.price.gte', f'{x}.01')])
            if any(v is None for v in (r['a1'], r['a0'], r['lte'], r['gte'])) or any(v is None for v in r['types'].values()) or any(v is None for d in r['spec'].values() for v in d.values()):
                blind += 1; notes.append(f'NO VERIFICADO {name}: alguna página con filtro no cargó'); continue
            done += 1
            p = judge(name, base, r)
            probs += p
            print(('BAD ' if p else 'OK  ') + f'{name}: total {base["count"]}, en existencia {r["a1"]["count"]}, agotado {r["a0"]["count"]}, {len(r["types"])} tipos, precio {x} € → {r["lte"]["count"]}/{r["gte"]["count"]}', flush=True)
    rep = [f'# Filtros de categorías {time.strftime("%Y-%m-%d %H:%M", time.gmtime())} UTC — {done} categorías', f'## Problemas ({len(probs)})'] + ['- ' + p for p in probs] + ['## Notas'] + ['- ' + n for n in notes]
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'filtros.md'), 'w').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))
    if not done or blind > done:
        print('SCRIPT CIEGO: las categorías no cargaron'); return 2
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(selftest() if '--selftest' in sys.argv else main())

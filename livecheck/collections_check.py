#!/usr/bin/env python3
"""23.12 check: collections (categories, hubs, filters) in 20 languages vs Spanish. Input: dir with collections-<lang>.json.
Usage: python3 collections_check.py <snapdir> [out.json] | --selftest
Kinds (A, must be 0): empty (0 products but published), count_lang (product count differs from ES), title_missing, title_spanish (Spanish words in a translated title),
 title_dup (two collections of one language with the same title), desc_missing (ES has a description, language has none), missing_collection."""
import json, re, sys, os, collections
LANGS = "en pt fr de it nl el hr bg pl cs hu ro sv ru uk".split()
SP = re.compile(r'\b(para|con|sin|del|los|las|repuestos|frenos|ruedas|cargadores|cascos|candados|accesorios|patinetes|baterías|manillar|neumáticos|recambios)\b', re.I)
OKSP = {'pt': {'para', 'com', 'sin', 'frenos'}, 'it': {'con'}, 'ro': set(), 'fr': set()}
# 27.12: model collections («VMAX R40 raserati») keep the ES name in all languages; only these ES titles are translated on purpose
TRANSLATED_TITLES = ["Accesorios: cascos, candados, bolsas, infladores", "Baterías y BMS", "Bicicletas eléctricas", "Bolsas y transporte", "Candados y alarmas", "Cargadores", "Cascos y chalecos reflectantes", "Consumibles y herramientas", "Electrónica: controladoras, displays, aceleradores", "Estilo: amarillo", "Estilo: azul", "Estilo: blanco", "Estilo: multicolor", "Estilo: naranja", "Estilo: personaliza tu patinete", "Estilo: plata", "Estilo: rojo", "Estilo: verde", "Estilo: violeta", "Frenos", "Guardabarros y molduras", "Horquillas y suspensión", "Iluminación", "Infladores", "Manillar y conducción", "Mecánica: mástil, plegado, tornillería, guardabarros", "Motores y sensores Hall", "Ninebot F25I y F40I", "Ninebot Max G2 E versión 2025", "Novedades", "Patinetes eléctricos", "Página de inicio", "Recambios para bicicleta eléctrica", "Ruedas, neumáticos y cámaras", "Todos los productos", "Xiaomi Mi 4 - Versión FR", "Xiaomi Mi4 Lite Gen2 (versión Italiana/alemana)", "Xiaomi Mi4 pro Gen1 (versión italiana)", "Xiaomi Mi4 pro Gen2 (versión italiana/alemana)"]
def check(es, c, l):
    R = []
    if es['title'] not in TRANSLATED_TITLES and (c['title'] or '').strip().casefold() != es['title'].strip().casefold(): R.append(('model_translated', f'«{es["title"]}» -> «{c["title"]}»'))
    if not (c['title'] or '').strip(): R.append(('title_missing', 'empty title'))
    m = SP.findall(c['title'] or '')
    m = [x for x in m if x.lower() not in OKSP.get(l, set())] if l in OKSP else m
    if m and l not in ('pt',) or (l == 'pt' and any(x.lower() in ('frenos', 'ruedas', 'cargadores', 'cascos', 'candados', 'patinetes', 'repuestos', 'recambios', 'baterías', 'manillar', 'neumáticos', 'los', 'las', 'del') for x in m)): R.append(('title_spanish', c['title'][:70]))
    if es['products_count'] != c['products_count']: R.append(('count_lang', f'ES {es["products_count"]}, {l} {c["products_count"]}'))
    if (es.get('description') or '').strip() and not (c.get('description') or '').strip(): R.append(('desc_missing', 'description empty'))
    return R
def run(snap):
    E = {c['id']: c for c in json.load(open(f'{snap}/collections-es.json'))}; out = collections.defaultdict(list)
    for c in E.values():
        if int(c['products_count']) == 0: out['es'].append(dict(kind='empty', id=c['id'], handle=c['handle'], msg='0 products'))
    for l in LANGS:
        f = f'{snap}/collections-{l}.json'
        if not os.path.exists(f): out[l].append(dict(kind='missing_collection', id=0, handle='', msg='file missing')); continue
        C = {c['id']: c for c in json.load(open(f))}; seen = collections.defaultdict(list)
        for i, e in E.items():
            if i not in C: out[l].append(dict(kind='missing_collection', id=i, handle=e['handle'], msg='absent')); continue
            for k, m in check(e, C[i], l): out[l].append(dict(kind=k, id=i, handle=e['handle'], msg=m))
            seen[(C[i]['title'] or '').strip().lower()].append(e['handle'])
        for t, h in seen.items():
            if t and len(h) > 1: out[l].append(dict(kind='title_dup', id=0, handle=h[0], msg=f'«{t[:50]}» ' + ' '.join(h)[:90]))
    return out
def selftest():
    es = dict(id='1', handle='frenos', title='Frenos', products_count='10', description='<p>x</p>')
    good = dict(es, title='Brakes'); assert not check(es, good, 'en')
    for k, ch in [('count_lang', dict(products_count='9')), ('title_missing', dict(title='')), ('title_spanish', dict(title='Frenos para patinete')), ('desc_missing', dict(description=''))]:
        assert k in {x[0] for x in check(es, dict(good, **ch), 'en')}, k
    m = dict(es, title='VMAX R40 raserati'); assert not check(m, dict(m), 'de') and 'model_translated' in {x[0] for x in check(m, dict(m, title='VMAX R40 Rasierer'), 'de')}
    import tempfile; d = tempfile.mkdtemp()
    json.dump([dict(es, products_count='0'), dict(es, id='2', handle='b', title='Frenos2')], open(d + '/collections-es.json', 'w'))
    for l in LANGS: json.dump([dict(es, title='Same', products_count='0'), dict(es, id='2', handle='b', title='Same', products_count='10')], open(f'{d}/collections-{l}.json', 'w'))
    r = run(d); assert any(x['kind'] == 'empty' for x in r['es']) and any(x['kind'] == 'title_dup' for x in r['en'])
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a: selftest(); sys.exit(0)
    r = run(a[0])
    if len(a) > 1: json.dump(r, open(a[1], 'w'), ensure_ascii=False)
    tot = collections.Counter()
    for l, v in r.items(): c = collections.Counter(x['kind'] for x in v); tot.update(c); print(l, sum(c.values()), dict(c))
    print('TOTAL', sum(tot.values()), dict(tot)); sys.exit(1 if tot else 0)

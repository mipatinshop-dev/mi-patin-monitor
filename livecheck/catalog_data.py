#!/usr/bin/env python3
"""23.12 check: DATA of every product in 20 languages equal to the Spanish product (price, stock, SKU, variants, photos).
Input: dir with products-<lang>.json. Usage: python3 catalog_data.py <snapdir> [out.json] | --selftest
Kinds (all A, must be 0): price_bad (<=0/empty), price_lang (price differs from ES: one price for all countries), compare_bad (compare_at <= price),
 avail_lang (availability differs from ES), sku_lang / sku_missing / sku_dup, variants_lang (count/option values differ), variant_es (Spanish colour word in a
 translated variant name), images_none, images_lang (photo set differs from ES), vendor_lang, missing_product."""
import json, re, sys, os, collections
LANGS = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
ESCOL = re.compile(r'\b(negro|negra|blanco|blanca|rojo|roja|azul|verde|gris|amarillo|naranja|rosa|plateado|dorado|morado|marrón|transparente)\b', re.I)
def sig(p): return [(v['id'], v.get('sku') or '', v['price'], v.get('compare_at_price'), bool(v['available'])) for v in p['variants']]
def check(es, lp, l):
    R = []
    for v in lp['variants']:
        try: pr = float(v['price'])
        except Exception: pr = 0
        if pr <= 0: R.append(('price_bad', f'variant {v["id"]} price {v["price"]!r}'))
        c = v.get('compare_at_price')
        if c and float(c) <= pr: R.append(('compare_bad', f'compare_at {c} <= price {v["price"]}'))
    if l == 'es':
        if not lp['images']: R.append(('images_none', 'no photo'))
        skus = [v.get('sku') for v in lp['variants']]
        if any(not s for s in skus): R.append(('sku_missing', 'variant without SKU'))
        return R
    ev = {v['id']: v for v in es['variants']}; lv = {v['id']: v for v in lp['variants']}
    if set(ev) != set(lv): R.append(('variants_lang', f'ES {len(ev)} variants, {l} {len(lv)}'))
    for i in ev.keys() & lv.keys():
        a, b = ev[i], lv[i]
        if a['price'] != b['price']: R.append(('price_lang', f'variant {i}: ES {a["price"]}, {l} {b["price"]}'))
        if bool(a['available']) != bool(b['available']): R.append(('avail_lang', f'variant {i}: ES {a["available"]}, {l} {b["available"]}'))
        if (a.get('sku') or '') != (b.get('sku') or ''): R.append(('sku_lang', f'variant {i}: ES {a.get("sku")}, {l} {b.get("sku")}'))
        for k in ('option1', 'option2', 'option3'):
            if b.get(k) and a.get(k) == b.get(k) and ESCOL.search(b[k]) and l not in ('pt', 'it', 'ro') : R.append(('variant_es', f'{k} «{b[k]}» stays Spanish'))
    if [i['src'].split('?')[0] for i in es['images']] != [i['src'].split('?')[0] for i in lp['images']]: R.append(('images_lang', f'ES {len(es["images"])} photos, {l} {len(lp["images"])}'))
    if es['vendor'] != lp['vendor']: R.append(('vendor_lang', f'{es["vendor"]} / {lp["vendor"]}'))
    return R
def run(snap):
    ES = {p['id']: p for p in json.load(open(f'{snap}/products-es.json'))}; out = collections.defaultdict(list)
    sk = collections.defaultdict(list)
    for p in ES.values():
        for v in p['variants']:
            if v.get('sku'): sk[v['sku']].append(p['handle'])
    for s, h in sk.items():
        if len(set(h)) > 1: out['es'].append(dict(kind='sku_dup', id=0, handle=h[0], msg=f'{s}: ' + ' '.join(sorted(set(h)))[:100]))
    for l in LANGS:
        f = f'{snap}/products-{l}.json'
        if not os.path.exists(f): out[l].append(dict(kind='missing_product', id=0, handle='', msg='file missing')); continue
        P = {p['id']: p for p in json.load(open(f))}
        for i, e in ES.items():
            if i not in P: out[l].append(dict(kind='missing_product', id=i, handle=e['handle'], msg='absent in ' + l)); continue
            for k, m in check(e, P[i], l): out[l].append(dict(kind=k, id=i, handle=e['handle'], msg=m))
    return out
def selftest():
    v = dict(id=1, sku='A1', price='10.00', compare_at_price=None, available=True, option1='Black')
    es = dict(id=9, handle='h', vendor='X', images=[dict(src='http://a/1.jpg?v=1')], variants=[v])
    good = dict(es)
    assert not check(es, good, 'de') and not check(es, es, 'es')
    def bad(k, **ch):
        vv = dict(v); vv.update(ch.pop('v', {})); p = dict(es, variants=[vv]); p.update(ch)
        assert k in {x[0] for x in check(es, p, 'de')}, k
    bad('price_lang', v=dict(price='11.00')); bad('price_bad', v=dict(price='0.00')); bad('avail_lang', v=dict(available=False)); bad('sku_lang', v=dict(sku='B'))
    bad('images_lang', images=[]); bad('vendor_lang', vendor='Y'); bad('compare_bad', v=dict(compare_at_price='9.00')); bad('variants_lang', variants=[v, dict(v, id=2)])
    e2 = dict(es, variants=[dict(v, option1='Negro')]); assert 'variant_es' in {x[0] for x in check(e2, e2, 'de')}
    assert 'images_none' in {x[0] for x in check(dict(es, images=[]), dict(es, images=[]), 'es')}
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a: selftest(); sys.exit(0)
    r = run(a[0])
    if len(a) > 1: json.dump(r, open(a[1], 'w'), ensure_ascii=False)
    tot = collections.Counter()
    for l, v in r.items(): c = collections.Counter(x['kind'] for x in v); tot.update(c); print(l, sum(c.values()), dict(c))
    print('TOTAL', sum(tot.values()), dict(tot)); sys.exit(1 if tot else 0)

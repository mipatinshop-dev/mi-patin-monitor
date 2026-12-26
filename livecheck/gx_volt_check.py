#!/usr/bin/env python3
"""Gate step gx_volt (finding 84): the GX16 connector kit block («¿No sabes qué conector tiene tu cargador?»)
may appear on a product page ONLY for chargers of 36, 48 or 60 V, and its data-v must be that voltage.
Chargers of other voltages (21/24, 52, 72 V, e-bike, no voltage) must not show it.
usage: gx_volt_check.py THEME_ID [MAX_PAGES]      |   gx_volt_check.py --selftest
"""
import sys, re, json, time, urllib.request, http.cookiejar
BASE = 'https://tienda.mi-patin.es'
OK_V = {'36', '48', '60'}

def volt_from_handle(h):
    """same substring rules as theme snippet mp-volt"""
    t = h.replace('-', ',')
    if 'argador' not in t: return ''
    for toks, v in ((('72v', '83v'), '72'), (('60v', '66,4v', '67,2v'), '60'), (('52v', '58,8v', '58,1v'), '52'),
                    (('54v', '63v'), '54'), (('48v', '54,6v', '53,6v', '53,2v', '53,5v'), '48'),
                    (('36v', '42v', '41v', '41,7v', '41,96v'), '36'), (('24,2v', '25,2v', '21v', '24v'), '24')):
        if any(k in t for k in toks): return v
    return ''

def judge(handle, html):
    """returns list of problems for one product page"""
    has = 'data-mp-gx' in html
    m = re.search(r'data-mp-gx data-v="([^"]*)"', html)
    dv = m.group(1) if m else None
    v = volt_from_handle(handle)
    p = []
    if has and v not in OK_V: p.append(f'{handle}: bloque GX16 en cargador de {v or "sin"} V')
    if has and dv not in OK_V: p.append(f'{handle}: data-v={dv!r} fuera de 36/48/60')
    if has and v in OK_V and dv != v: p.append(f'{handle}: data-v={dv!r} != {v}')
    return p

def selftest():
    bad = '<div class="mp-gx" data-mp-gx data-v="24">x</div>'
    good = '<div class="mp-gx" data-mp-gx data-v="36">x</div>'
    none = '<div>no block</div>'
    b = judge('cargador-6s-salida-24-2v-xiaomi-mi4-go-original', bad)
    g = judge('cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi', good)
    n = judge('cargador-viketory-todos-los-modelos', none)
    b2 = judge('cargador-viketory-todos-los-modelos', bad.replace('24', ''))
    assert b and not g and not n and b2, (b, g, n, b2)
    print('selftest OK')

def main():
    theme = sys.argv[1]; maxp = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [('User-Agent', 'mp-gate/1.0')]
    def get(u):
        for i in range(3):
            try: return op.open(u, timeout=60).read().decode('utf8', 'replace')
            except Exception as e:
                time.sleep(20 * (i + 1)); last = e
        raise last
    q = f'?preview_theme_id={theme}'
    get(BASE + '/' + q)
    handles, page = [], 1
    while True:
        d = json.loads(get(f'{BASE}/collections/cargadores/products.json?limit=250&page={page}'))['products']
        if not d: break
        handles += [x['handle'] for x in d if 'tipo:cargadores' in x.get('tags', [])]
        page += 1
        if len(d) < 250: break
    handles = handles[:maxp]; probs = []; shown = 0
    for h in handles:
        html = get(f'{BASE}/products/{h}{q}')
        if 'data-mp-gx' in html: shown += 1
        probs += judge(h, html); time.sleep(1.5)
    print(f'gx_volt: {len(handles)} cargadores, {shown} con bloque GX16')
    for x in probs: print('  ' + x)
    print(f'PROBLEMAS: {len(probs)}'); sys.exit(1 if probs else 0)

if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else main()

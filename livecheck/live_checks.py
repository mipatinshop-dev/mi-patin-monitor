#!/usr/bin/env python3
"""Live checks of the shop (few plain requests, 3 s pause; heavy runs go through crawl_lock.py wrap). Findings of the tester project:
 phone    ES-1  contact form phone field refuses «+34 644 04 08 88», «644 04 08 88», «+34644040888» (HTML pattern)
 desde    p2-19 «Desde …€» price on the home / hub tiles comes from a SOLD-OUT product (must be the minimum price of AVAILABLE products)
 hub      ES-4  hub where most products are «Agotado» (share of unavailable products)
 meta     ES-3  «Más de N …» in meta description larger than the number of products in stock
Usage: python3 live_checks.py --selftest | python3 live_checks.py --live [es,en,...]   (home meta in each language, contact form, hubs)"""
import re, sys, json, time, subprocess, html
FORMATS = ['+34 644 04 08 88', '644 04 08 88', '+34644040888', '644040888', '+34 644040888', '0034 644 04 08 88']
def phone_issues(page):
    """every <input type=tel / name*=phone|telefono> with a pattern attribute must accept all common formats"""
    out = []
    for m in re.finditer(r'<input\b[^>]*>', page, re.I):
        tag = m.group(0)
        if not re.search(r'type=["\']tel["\']|name=["\'][^"\']*(phone|tel)', tag, re.I): continue
        pat = re.search(r'\bpattern=["\']([^"\']*)["\']', tag)
        if not pat: continue
        rx = html.unescape(pat.group(1))
        try: r = re.compile(rx)
        except re.error: continue
        bad = [f for f in FORMATS if not re.fullmatch(rx, f)]
        if bad: out.append(f'phone pattern «{rx}» refuses {bad}')
    return out
def prices(t):
    res = []
    for m in re.finditer(r'(\d{1,3}(?:[.\s\u00a0]\d{3})*(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)\s*(?:€|EUR)|€\s*(\d{1,3}(?:[.,\s]\d{3})*(?:[.,]\d{1,2})?)', t):
        s = m.group(1) or m.group(2); s = s.replace('\u00a0', '').replace(' ', '')
        if re.fullmatch(r'\d{1,3}(\.\d{3})+(,\d+)?', s): s = s.replace('.', '').replace(',', '.')
        elif re.fullmatch(r'\d{1,3}(,\d{3})+(\.\d+)?', s): s = s.replace(',', '')
        else: s = s.replace(',', '.')
        res.append(float(s))
    return res
DESDE = re.compile(r'(?:Desde|From|Ab|À partir de|A partire da|Vanaf|Od|Începând de la|От|Від|Από|من|Fra|Från|Alkaen|Od)\s*[:\-]?\s*', re.I)
def desde_issues(home, min_avail):
    """home html, min_avail {collection handle: min price of available products}"""
    out = []
    for m in re.finditer(r'<a\b[^>]*href=["\'][^"\']*/collections/([a-z0-9\-]+)[^"\']*["\'][^>]*>(.*?)</a>', home, re.S | re.I):
        h, inner = m.group(1), re.sub(r'<[^>]+>', ' ', m.group(2))
        if h not in min_avail: continue
        d = DESDE.search(inner)
        if not d: continue
        p = prices(inner[d.end():d.end() + 40])
        if p and abs(p[0] - min_avail[h]) > 0.01: out.append(f'«Desde {p[0]}» on tile {h}, cheapest AVAILABLE product is {min_avail[h]}')
    return out
def hub_issues(handle, products, max_share=0.5, min_n=4):
    n = len(products); na = sum(1 for p in products if any(v['available'] for v in p['variants']))
    return [f'hub {handle}: {n - na} of {n} products sold out'] if n >= min_n and (n - na) / n > max_share else []
def meta_issues(page, in_stock):
    m = re.search(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)', page, re.I) or re.search(r'content=["\']([^"\']*)["\'][^>]*name=["\']description', page, re.I)
    if not m: return ['no meta description']
    out = []
    for x in re.findall(r'(\d{1,3}(?:[.,\s\u00a0]\d{3})+|\d{4,})', html.unescape(m.group(1))):
        n = int(re.sub(r'\D', '', x))
        if n > in_stock: out.append(f'meta says {n}, in stock {in_stock}')
    return out
def selftest():
    good = '<input type="tel" name="contact[phone]" pattern="[0-9+\\s]*">'; bad = '<input type="tel" name="contact[phone]" pattern="[0-9\\-]*">'
    assert not phone_issues(good) and phone_issues(bad) and not phone_issues('<input type="tel" name="x">')
    assert prices('Desde 1.679 €') == [1679.0] and prices('Desde 1.745,00 €') == [1745.0] and prices('€6') == [6.0] and prices('11,95 €') == [11.95]
    home = '<a href="/collections/fat"><span>Fatbike</span> Desde 1.679 €</a><a href="/collections/mtb">MTB Desde 1.499 €</a>'
    assert desde_issues(home, {'fat': 1745.0, 'mtb': 1499.0}) and not desde_issues(home, {'fat': 1679.0, 'mtb': 1499.0}) and len(desde_issues(home, {'fat': 1745.0, 'mtb': 1450.0})) == 2
    mk = lambda a: dict(variants=[dict(available=a)])
    assert hub_issues('p', [mk(False)] * 4 + [mk(True)]) and not hub_issues('p', [mk(True)] * 3 + [mk(False)]) and not hub_issues('p', [mk(False)] * 2)
    pg = '<meta name="description" content="Más de 3.000 recambios en stock">'
    assert meta_issues(pg, 2925) and not meta_issues(pg, 3100) and not meta_issues('<meta name="description" content="Casi 3.000 recambios">', 3100)
    print('selftest OK (bad samples fail, good pass)')
def get(u):
    for k in range(3):
        r = subprocess.run(['curl', '-s', '-L', '-A', 'mp-livecheck/1.1', '-w', '\n%{http_code}', u], capture_output=True, text=True); body, code = r.stdout.rsplit('\n', 1); time.sleep(3)
        if code == '200': return body
        time.sleep(30 * (k + 1))
    raise SystemExit('stop: ' + u)
if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest(); sys.exit(0)
    langs = (sys.argv[sys.argv.index('--live') + 1].split(',') if len(sys.argv) > sys.argv.index('--live') + 1 else ['es']) if '--live' in sys.argv else ['es']
    B = 'https://tienda.mi-patin.es'; probs = []
    for l in langs:
        pre = '' if l == 'es' else '/' + l
        home = get(B + pre + '/'); contact = get(B + pre + '/pages/contact')
        probs += [f'{l} contact: {x}' for x in phone_issues(contact)]
        in_stock = int(sys.argv[sys.argv.index('--stock') + 1]) if '--stock' in sys.argv else 0
        if in_stock: probs += [f'{l} home: {x}' for x in meta_issues(home, in_stock)]
        hubs = sorted(set(re.findall(r'/collections/([a-z0-9\-]+)', home)))[:12]; mins = {}
        for h in hubs:
            prods = json.loads(get(f'{B}{pre}/collections/{h}/products.json?limit=250'))['products']
            av = [float(v['price']) for p in prods for v in p['variants'] if v['available']]
            if av: mins[h] = min(av)
            probs += [f'{l} {x}' for x in hub_issues(h, prods)]
        probs += [f'{l} home: {x}' for x in desde_issues(home, mins)]
    print('\n'.join(probs) if probs else 'live_checks: 0 problems'); sys.exit(1 if probs else 0)

#!/usr/bin/env python3
"""at_merchant_check: Merchant fixes 22.12. usage: python3 at_merchant_check.py <theme id|live> [langs]   (selftest: --selftest)
Fails if: PDP/cart lack the return-cost line (6 EUR, back transport at buyer's cost) or show it untranslated in non-ES;
Product JSON-LD scooter: transitTime not 2-3 days in ES or returnPolicy without restockingFee; /pages/envios Canarias and
Ceuta/Melilla rows without «temporalmente no disponible» note (translated); Liquid error.
"""
import json, os, re, subprocess, sys, tempfile, time
UA = 'mp-gate/1.0'; BASE = 'https://tienda.mi-patin.es'
ES_RET = 'Devolución en 14 días: el transporte de vuelta es por tu cuenta'
ES_NOTE = 'temporalmente no disponible'
LANGS = 'es en de fr it pt nl el hr bg pl cs hu ro sv ru uk nb tr ar'.split()
PAGES = {'patinete': 'products/patinete-niu-kqi-300p-es-bk', 'casco': 'products/qido-urban-negro'}

def ld_offers(h):
    res = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try: j = json.loads(m.group(1))
        except Exception: continue
        def walk(x):
            if isinstance(x, dict):
                if x.get('@type') == 'Offer': res.append(x)
                for v in x.values(): walk(v)
            elif isinstance(x, list):
                for v in x: walk(v)
        walk(j)
    return res

def check_pdp(kind, lang, h):
    out = []
    if 'Liquid error' in h: out.append(f'{kind}/{lang}: Liquid error')
    if 'mp-ship__ret' not in h: out.append(f'{kind}/{lang}: falta línea de devolución (6 €)')
    if lang != 'es' and ES_RET in h: out.append(f'{kind}/{lang}: línea de devolución sin traducir')
    offs = [o for o in ld_offers(h) if 'shippingDetails' in o]
    if not offs: out.append(f'{kind}/{lang}: JSON-LD sin shippingDetails')
    for o in offs:
        rp = o.get('hasMerchantReturnPolicy', {})
        if (rp.get('restockingFee') or {}).get('value') != 6: out.append(f'{kind}/{lang}: returnPolicy sin restockingFee 6')
        tt = o['shippingDetails']['deliveryTime']['transitTime']
        if kind == 'patinete' and (tt['minValue'], tt['maxValue']) != (2, 3) and lang == 'es':
            out.append(f"{kind}/{lang}: tránsito patinete {tt['minValue']}-{tt['maxValue']} (debe ser 2-3)")
    return out

def check_envios(lang, h):
    out = []
    n = len(re.findall(r'<em>\([^)]+\)</em></td>', h))
    if n != 2: out.append(f'envios/{lang}: {n} filas marcadas (deben ser 2: Canarias, Ceuta y Melilla)')
    if lang != 'es' and ES_NOTE in h: out.append(f'envios/{lang}: nota sin traducir')
    return out

def selftest():
    good = ('<script type="application/ld+json">{"offers":{"@type":"Offer","hasMerchantReturnPolicy":{"restockingFee":{"value":6}},'
            '"shippingDetails":{"deliveryTime":{"transitTime":{"minValue":2,"maxValue":3}}}}}</script><p class="mp-ship__ret">x</p>')
    assert check_pdp('patinete', 'en', good) == [], check_pdp('patinete', 'en', good)
    assert check_pdp('patinete', 'en', good.replace('mp-ship__ret', 'z')), 'missing line must fail'
    assert check_pdp('patinete', 'es', good.replace('"minValue":2', '"minValue":1')), 'wrong transit must fail'
    assert check_pdp('patinete', 'en', good.replace('"value":6', '"value":0')), 'no fee must fail'
    assert check_pdp('patinete', 'en', good + ES_RET), 'untranslated must fail'
    assert check_envios('de', '<td>A <em>(x)</em></td><td>B <em>(x)</em></td>') == []
    assert check_envios('de', '<td>A <em>(x)</em></td>'), 'one row must fail'
    print('selftest OK')

def main():
    if '--selftest' in sys.argv: return selftest()
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    pv = ''
    if args and args[0].isdigit(): pv = args.pop(0)
    elif args and args[0] == 'live': args.pop(0)
    langs = args or LANGS
    jar = tempfile.mktemp()
    if pv: subprocess.run(['curl', '-sg', '-c', jar, '-b', jar, '-A', UA, '-L', '-o', '/dev/null', f'{BASE}/?preview_theme_id={pv}'])
    def get(url):
        for t in range(3):
            h = subprocess.run(['curl', '-sg', '-b', jar, '-c', jar, '-A', UA, '-L', url], capture_output=True, text=True).stdout
            if 'Shopify.theme' in h: return h
            time.sleep(15)
        return None
    probs = []
    for l in langs:
        pre = BASE if l == 'es' else f'{BASE}/{l}'
        for kind, path in PAGES.items():
            h = get(f'{pre}/{path}')
            probs += [f'{kind}/{l}: SCRIPT CIEGO'] if h is None else check_pdp(kind, l, h)
            time.sleep(1.2)
        h = get(f'{pre}/pages/envios')
        probs += [f'envios/{l}: SCRIPT CIEGO'] if h is None else check_envios(l, h)
    print('## Problemas'); [print('- ' + p) for p in probs]; print(f'problems {len(probs)}')
    sys.exit(1 if probs else 0)
main()

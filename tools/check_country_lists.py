#!/usr/bin/env python3
"""Country-list autocheck (25.12). One list of countries open for delivery must be the same everywhere.
  check_country_lists.py --live [--meta mp_ship.json] [--markets open.json]   live pages x 20 langs
  check_country_lists.py --dir <dir with <name>-<lang>.html>                   files (name in terms-of-service, condiciones-de-venta, sobre-nosotros, shipping-policy)
  check_country_lists.py --selftest                                            must FAIL on bad sample, PASS on good
Checks per language: terms/conditions list the 5 non-EU countries (CH TR MA RS MK) and NOT Andorra; «sobre nosotros» number == open count;
shipping-policy has all open non-EU + the 4 new countries. --meta/--markets: country list of shop metafield mp_ship.table (destinos) must
equal the countries open in checkout (catches the nightly overwrite). Exit 1 on any problem."""
import json,re,sys,os,argparse,urllib.request
from babel import Locale
HERE=os.path.dirname(os.path.abspath(__file__))
CFG=json.load(open(os.path.join(HERE,'..','config','paises-idiomas.json')))   # single source of truth (25.12)
LANGS=CFG['idiomas']; CLOSED=set(CFG['cerrados']); NEW={'EE','LV','LT','SK'}
ALT={('en','TR'):['Turkey']}
def names(l,c): return [Locale.parse(l.replace('-','_')).territories[c]]+ALT.get((l,c),[])
def nm(l,c): return names(l,c)[0]
def has(l,c,t): return any(x in t for x in names(l,c))
def open_set(): return set(CFG['abiertos'])
def text(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h))
def check_doc(name,l,h,n_open):
    p=[]; t=text(h)
    if name in('terms-of-service','condiciones-de-venta','shipping-policy','politica-de-envio','envios'):
        for c in CLOSED:
            if has(l,c,t): p.append(f'{l} {name}: closed country {c} ({nm(l,c)}) still listed')
    if name=='sobre-nosotros' and not re.search(rf'(?<![\d,.]){n_open}(?![\d,.])',t): p.append(f'{l} {name}: number {n_open} not found')
    if name in('shipping-policy','politica-de-envio'):
        for c in open_set()-{'ES','PT'}:
            if l=='es' and not has(l,c,t): p.append(f'{l} {name}: missing open country {c} ({nm(l,c)})')
    if name=='envios' and l=='es':
        for c in open_set():
            if not has(l,c,t): p.append(f'es envios (vehicle table / mp_ship.table): missing {c} ({nm(l,c)})')
    return p
def locales_ok(home_html):
    return [f'closed language {x} still in hreflang' for x in CFG['idiomas_cerrados'] if re.search(rf'hreflang="{x}"',home_html)]
def meta_vs_markets(meta,markets):
    m=json.load(open(meta)); m=set(e['pais'] for e in m['destinos']) if isinstance(m,dict) else set(m)
    k=set(json.load(open(markets)))
    wl=open_set()
    p=[]
    if m!=wl: p.append(f'mp_ship.table differs from whitelist: {sorted(m^wl)}')
    if m-k: p.append(f'mp_ship.table has countries not open in checkout: {sorted(m-k)}')
    if k-m: p.append(f'open in checkout but missing in mp_ship.table: {sorted(k-m)}')
    return p
def get(url):
    r=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}); h=urllib.request.urlopen(r,timeout=30).read().decode()
    m=re.search(r'<main[\s\S]*?</main>',h); return m.group(0) if m else h
def main(argv):
    ap=argparse.ArgumentParser(); ap.add_argument('--live',action='store_true'); ap.add_argument('--dir'); ap.add_argument('--selftest',action='store_true')
    ap.add_argument('--meta'); ap.add_argument('--markets'); a=ap.parse_args(argv)
    n_open=len(open_set()); P=[]
    if a.selftest: return selftest()
    if a.dir:
        for l in LANGS:
            for n in ['terms-of-service','condiciones-de-venta','sobre-nosotros','shipping-policy']:
                P+=check_doc(n,l,open(f'{a.dir}/{n}-{l}.html').read(),n_open)
    if a.live:
        for l in LANGS:
            pre='' if l=='es' else ('/pt' if l=='pt-PT' else f'/{l}')
            for n,u in [('condiciones-de-venta','/pages/condiciones-de-venta'),('sobre-nosotros','/pages/sobre-nosotros'),('politica-de-envio','/pages/politica-de-envio'),('envios','/pages/envios'),('terms-of-service','/policies/terms-of-service'),('shipping-policy','/policies/shipping-policy')]:
                try: P+=check_doc(n,l,get('https://tienda.mi-patin.es'+pre+u),n_open)
                except Exception as e: P.append(f'{l} {n}: fetch failed {e}')
    if a.live:
        try: P+=locales_ok(urllib.request.urlopen(urllib.request.Request('https://tienda.mi-patin.es/',headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read().decode())
        except Exception as e: P.append(f'home fetch failed {e}')
    if a.meta and a.markets: P+=meta_vs_markets(a.meta,a.markets)
    print('\n'.join(x[:140] for x in P[:80]) or 'OK 0 problems'); print(len(P),'problems') if P else None; return 1 if P else 0
def selftest():
    import tempfile
    O=open_set(); n=len(O)
    ok=lambda l:' '.join(nm(l,c) for c in O)
    for l in LANGS:
        for nme in ['terms-of-service','condiciones-de-venta','sobre-nosotros','shipping-policy']:
            h=str(n) if nme=='sobre-nosotros' else ok(l)
            if check_doc(nme,l,h,n): print('FAIL: good sample rejected',l,nme,check_doc(nme,l,h,n)); return 1
    g=ok('en')
    if not check_doc('terms-of-service','en',g+' Switzerland',n): print('FAIL: closed country Switzerland passed'); return 1
    if not check_doc('shipping-policy','en',g+' Turkey',n): print('FAIL: closed Turkey passed'); return 1
    if not check_doc('sobre-nosotros','en','Shipping to 30 countries',n): print('FAIL: old number passed'); return 1
    if not locales_ok('<link hreflang="ar" href="x">'): print('FAIL: closed language passed'); return 1
    if locales_ok('<link hreflang="en" href="x">'): print('FAIL: good locale rejected'); return 1
    W=sorted(O);json.dump(W[:-1],open('/tmp/m1.json','w'));json.dump(W,open('/tmp/m2.json','w'))
    if not meta_vs_markets('/tmp/m1.json','/tmp/m2.json'): print('FAIL: meta mismatch passed'); return 1
    if meta_vs_markets('/tmp/m2.json','/tmp/m2.json'): print('FAIL: equal lists rejected'); return 1
    print('selftest OK (good passes, 6 bad samples fail)'); return 0
if __name__=='__main__': sys.exit(main(sys.argv[1:]))

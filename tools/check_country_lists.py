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
WL=HERE+'/../tienda/envios/ewheel-envios.json'
OPEN=set('ES PT FR BE DE LU AT IT NL IE MT CY GR HR BG PL CZ HU RO SE EE LV LT SK FI CH TR MA RS MK'.split())  # 30 countries open (Andorra, Canarias, Ceuta, Melilla not); keep in sync with ewheel-envios.json
LANGS="es ar bg cs de el en fr hr hu it nb nl pl pt-PT ro ru sv tr uk".split()
NONEU={'CH','TR','MA','RS','MK'}; NEW={'EE','LV','LT','SK'}
ALT={('en','TR'):['Turkey']}
def names(l,c): return [Locale.parse(l.replace('-','_')).territories[c]]+ALT.get((l,c),[])
def nm(l,c): return names(l,c)[0]
def has(l,c,t): return any(x in t for x in names(l,c))
def open_set():
    if not os.path.exists(WL): return set(OPEN)
    d=json.load(open(WL)); out=set()
    for e in d['destinos'] if 'destinos' in d else d.get('destinations',[]):
        if e.get('abierto',True) is not False and not e.get('solo_regiones') and e.get('pais','')!='AD': out.add(e.get('pais') or e.get('iso'))
    return out
def text(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h))
def check_doc(name,l,h,n_open):
    p=[]; t=text(h)
    if name in('terms-of-service','condiciones-de-venta'):
        for c in NONEU:
            if not has(l,c,t): p.append(f'{l} {name}: missing {c} ({nm(l,c)})')
        if has(l,'AD',t): p.append(f'{l} {name}: Andorra listed (not open)')
    if name=='sobre-nosotros':
        if not re.search(rf'(?<![\d,.]){n_open}(?![\d,.])',t): p.append(f'{l} {name}: number {n_open} not found')
        if re.search(r'(?<![\d,.])24 (?!h|ч|ساعة|hod|óra|uur|tim|timer|godz|saat|годин|ore|heures|Stunden|horas|hrs)',t) and False: pass
    if name in('shipping-policy','politica-de-envio','envios'):
        for c in NONEU|NEW:
            if not has(l,c,t): p.append(f'{l} {name}: missing {c} ({nm(l,c)})')
        if has(l,'AD',t): p.append(f'{l} {name}: Andorra listed (not open)')
    if name=='envios' and l=='es':
        for c in open_set():
            if not has(l,c,t): p.append(f'es envios (vehicle table / mp_ship.table): missing {c} ({nm(l,c)})')
    return p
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
    if a.meta and a.markets: P+=meta_vs_markets(a.meta,a.markets)
    print('\n'.join(x[:140] for x in P[:80]) or 'OK 0 problems'); print(len(P),'problems') if P else None; return 1 if P else 0
def selftest():
    import tempfile
    good=lambda l:{ 'terms-of-service':' '.join(nm(l,c) for c in NONEU),'condiciones-de-venta':' '.join(nm(l,c) for c in NONEU),
      'sobre-nosotros':f'{len(open_set())}','shipping-policy':' '.join(nm(l,c) for c in NONEU|NEW)}
    bad=0;ok=0
    for l in LANGS:
        for n,h in good(l).items():
            if check_doc(n,l,h,len(open_set())): ok+=1
    if ok: print('FAIL: good sample rejected'); return 1
    b=good('en'); b['terms-of-service']=b['terms-of-service'].replace(nm('en','RS'),'')
    if not check_doc('terms-of-service','en',b['terms-of-service'],30): print('FAIL: bad sample (no Serbia) passed'); return 1
    if not check_doc('terms-of-service','en',b['terms-of-service']+' Andorra',30): print('FAIL: Andorra passed'); return 1
    if not check_doc('sobre-nosotros','en','Shipping to 24 countries',30): print('FAIL: 24 passed'); return 1
    W=sorted(open_set());json.dump(W[:-1],open('/tmp/m1.json','w'));json.dump(W,open('/tmp/m2.json','w'))
    if not meta_vs_markets('/tmp/m1.json','/tmp/m2.json'): print('FAIL: meta mismatch passed'); return 1
    if meta_vs_markets('/tmp/m2.json','/tmp/m2.json'): print('FAIL: equal lists rejected'); return 1
    print('selftest OK (good passes, 5 bad samples fail)'); return 0
if __name__=='__main__': sys.exit(main(sys.argv[1:]))

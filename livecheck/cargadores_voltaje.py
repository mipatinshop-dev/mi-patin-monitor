#!/usr/bin/env python3
"""Charger output voltage vs the models it is listed for (tags + 'Compatible:' text).
Rule: a model listed for chargers of different nominal voltage classes (36/48/52/60/72 V) -> the minority class is suspect.
usage: cargadores_voltaje.py products.json [--selftest]   exit 1 if a suspect charger is ACTIVE (hidden = tag mp-oculto is skipped)."""
import json,re,sys,collections
def nominal(o):
    o=float(o.replace(',','.')); tbl=[(25.2,24),(29.4,24),(42,36),(54.6,48),(58.8,52),(63,54),(67.2,60),(84,72)]
    b=min(tbl,key=lambda t:abs(t[0]-o)); return b[1] if abs(b[0]-o)<=2.6 else None
def nom_title(t):
    m=re.search(r'salida\s*([\d.,]+)\s*v',t,re.I) or re.search(r'(?<![\d.,])([\d.,]+)\s*v\b',t,re.I)
    return nominal(m.group(1)) if m else None
N=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
def check(P):
    ch=[a for a in P if 'tipo:cargadores' in a['tags'] and 'mp-oculto' not in a['tags']]
    models={}
    for a in ch:
        for t in a['tags']:
            if t.startswith('modelo:'): models[N(t[7:])]=t[7:]
    by=collections.defaultdict(lambda: collections.defaultdict(set)); nom={}
    for a in ch:
        v=nom_title(a['title']); sku=a['variants'][0]['sku']
        if not v: continue
        nom[sku]=v
        txt=N(re.sub('<[^>]+>',' ',a['body_html']))
        ms={models[N(t[7:])] for t in a['tags'] if t.startswith('modelo:')}|{m for k,m in models.items() if len(k)>5 and k in txt}
        for m in ms: by[m][v].add(sku)
    bad=collections.Counter()
    for m,d in by.items():
        if len(d)>1:
            c={k:len(v) for k,v in d.items()}; maj=max(c,key=c.get)
            if list(c.values()).count(c[maj])>1: continue   # tie: undecided
            for k,v in d.items():
                if k!=maj:
                    for s in v: bad[s]+=1
    return bad
def selftest():
    mk=lambda sku,t,m,body='': dict(tags=['tipo:cargadores','modelo:'+m],title=t,body_html=body,variants=[dict(sku=sku)])
    P=[mk('A','Cargador 36v (salida 42v)','Xiaomi M365'),mk('B','Cargador 36v (salida 42v) b','Xiaomi M365'),mk('C','Cargador 48v (salida 54,6v)','Xiaomi M365')]
    assert list(check(P))==['C']
    P[2]['tags'].append('mp-oculto'); assert not check(P)
    P=[mk('A','Cargador 36v (salida 42v)','Xiaomi M365'),mk('C','Cargador 48v (salida 54,6v)','Xiaomi M365')]; assert not check(P)
    print('selftest ok')
if __name__=='__main__':
    if '--selftest' in sys.argv: selftest(); sys.exit(0)
    bad=check(json.load(open(sys.argv[1]))); print('SUSPECT chargers:',dict(bad)); sys.exit(1 if bad else 0)

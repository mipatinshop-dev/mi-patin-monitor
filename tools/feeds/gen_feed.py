#!/usr/bin/env python3
"""Feed de catálogo (Pinterest/Meta) desde el products.json público de la tienda. Solo datos públicos.
uso: gen_feed.py [--out feeds/pinterest-es.tsv] [--selftest]
Protección: producto sin precio/imagen/stock o ausente => no sale; si el nº de productos cae >20 % respecto al feed actual => se conserva el feed anterior y rc=1 (alerta)."""
import sys,os,re,csv,json,html,time,io,urllib.request
COLLS=[('cascos-chalecos',10),('candados-alarmas',8),('bolsas-transporte',6),('iluminacion',8),('infladores',4),('accesorios',8)]
BAD=re.compile(r'gorra|sombrero|gorro|pañuelo|bandana|visera|\bcap\b|\bhat\b|refriger|victory|uh |pack|\b\d{2,}\s*(pcs|uds|piezas)\b',re.I)
COLS=['id','title','description','link','image_link','availability','price','brand','condition','product_type']
H={'User-Agent':'mp-feed/1.0'}
def fetch(u):
    for i in range(3):
        try:return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read())
        except Exception as e:
            err=e;time.sleep(5*(i+1))
    raise err
def rows_from(colls_data):
    out=[];seen=set();dup=set()
    for coll,n,d in colls_data:
        c=0
        for p in d.get('products',[]):
            try:
                v=p['variants'][0];price=float(v['price'])
            except Exception:continue
            if not v.get('available') or price<=0 or not p.get('images') or p['handle'] in seen or BAD.search(p['title']):continue
            k=' '.join(p['title'].lower().split()[:3])
            if k in dup and not p['title'].lower().startswith('candado'):continue
            seen.add(p['handle']);dup.add(k)
            desc=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',p.get('body_html') or ''))).strip()[:500] or p['title']
            out.append(dict(id=v.get('sku') or p['handle'],title=re.sub(r'\s*\[Original\]|\boriginal\s+','',p['title'],flags=re.I).strip()[:150],description=desc,link=f"https://tienda.mi-patin.es/products/{p['handle']}?utm_source=pinterest&utm_medium=catalog",image_link=p['images'][0]['src'],availability='in stock',price=f"{price:.2f} EUR",brand=p.get('vendor',''),condition='new',product_type=coll))
            c+=1
            if c>=n:break
    return out
def guard(old_n,new_n):return old_n==0 or new_n>=0.8*old_n
def write(rows,path):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=COLS,delimiter='\t');w.writeheader();w.writerows(rows)
def count(path):
    try:return max(0,sum(1 for _ in open(path,encoding='utf-8'))-1)
    except Exception:return 0
def selftest():
    mk=lambda h,t,price='10.00',av=True,img=True:{'handle':h,'title':t,'body_html':'<p>x</p>','vendor':'V','images':[{'src':'u'}] if img else [],'variants':[{'sku':h,'price':price,'available':av}]}
    good={'products':[mk('a','Casco A uno'),mk('b','Candado B dos')]}
    bad={'products':[mk('c','Casco C','0',True),mk('d','Casco D','5',False),mk('e','Casco E','5',True,False),mk('f','Gorra F','5'),mk('g','Casco G','abc')]}
    assert len(rows_from([('x',10,good)]))==2
    g2={'products':[mk('z','Gancho rojo original X')]};assert 'original' not in rows_from([('x',10,g2)])[0]['title'].lower()
    assert rows_from([('x',10,bad)])==[],'bad sample must give no rows'
    assert guard(10,8) and not guard(10,7) and guard(0,0)
    print('selftest OK')
if __name__=='__main__':
    if '--selftest' in sys.argv:selftest();sys.exit(0)
    out=sys.argv[sys.argv.index('--out')+1] if '--out' in sys.argv else 'feeds/pinterest-es.tsv'
    data=[]
    for coll,n in COLLS:
        data.append((coll,n,fetch(f'https://tienda.mi-patin.es/collections/{coll}/products.json?limit=60')));time.sleep(1.5)
    rows=rows_from(data);old=count(out)
    if not guard(old,len(rows)):print(f'ALERTA: feed baja de {old} a {len(rows)} (>20 %), se conserva el anterior');sys.exit(1)
    write(rows,out);print('feed',out,len(rows),'productos (antes',old,')')

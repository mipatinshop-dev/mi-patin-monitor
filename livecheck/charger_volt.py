"""charger_volt.py <setdir> [out.json] — cargador activo: tension de salida (titulo/cuerpo «salida X V» o tension del titulo) frente a tension nominal de bateria
de cada modelo de «Compatible:» / «Compatible con» / tags modelo:. Tension nominal por modelo = voto de productos (bateria/BMS/cargador/controladora/motor)
con UNA tension nominal en el titulo y ese modelo en su lista. Salida: lista de (id, modelo, V salida, V esperada, votos). --selftest"""
import json,re,sys,collections
OUT={'42':36,'41':36,'41.2':36,'54.6':48,'58.8':52,'67.2':60,'84':72,'100.8':84,'25.2':24,'29.4':24}
NOM=(24,36,48,52,60,72,84)
def norm(m): return re.sub(r'[^a-z0-9]','',m.lower())
def txt(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h or ''))
def models(p):
    t=txt(p['body_html']); ms=set()
    for m in re.finditer(r'Compatible(?:\s+con)?:?\s*([^.]*?)(?:\.|Comprueba|$)',t):
        for x in re.split(r'[;,]| y ',m.group(1)):
            x=x.strip()
            if 2<len(x)<40: ms.add(x)
    for tg in p['tags']:
        if tg.startswith('modelo:'): ms.add(tg[7:])
    return ms
def nomv(p):
    v=[int(x) for x in re.findall(r'(?<![\d.,])(\d{2})\s?V\b',p['title']) if int(x) in NOM]
    return v[0] if len(set(v))==1 else None
def outv(p):
    m=re.search(r'salida\s*(?:de\s*)?([\d,\.]+)\s?V',p['title']+' '+txt(p['body_html']),re.I)
    if m: return m.group(1).replace(',','.')
    for x in re.findall(r'(\d{2,3}(?:[,.]\d)?)\s?V\b',p['title']):
        x=x.replace(',','.')
        if x in OUT: return x
    return None
def run(P):
    vote=collections.defaultdict(collections.Counter)
    for p in P:
        t=p.get('product_type') or ''
        if re.search(r'Bater|BMS|Controlad|Motor',t) or t.startswith('Cargador'):
            v=nomv(p)
            if v:
                for m in models(p): vote[norm(m)][v]+=1
    res=[]
    for p in P:
        if not (p.get('product_type') or '').startswith('Cargador'): continue
        o=outv(p)
        if not o: continue
        exp=OUT.get(o.rstrip('0').rstrip('.') if '.' in o else o)
        if not exp: continue
        for m in models(p):
            c=vote.get(norm(m))
            if c and sum(c.values())>=2:
                top,n=c.most_common(1)[0]
                if top!=exp and n>=2: res.append({'id':str(p['id']),'title':p['title'][:70],'model':m,'out_V':o,'charger_for_battery_V':exp,'model_battery_V':top,'votes':dict(c)})
    return res
if __name__=='__main__':
    if '--selftest' in sys.argv:
        mk=lambda i,t,ty,b,tags=[]:{'id':i,'title':t,'product_type':ty,'body_html':b,'tags':tags}
        P=[mk(1,'Bateria 36V 10Ah Xiaomi M365','Batería','<p>Compatible: Xiaomi M365.</p>'),mk(2,'Bateria 36V 7Ah M365','Batería','<p>Compatible: Xiaomi M365.</p>'),
           mk(3,'Cargador 54,6V 2A','Cargadores Premium','<p>Compatible: Xiaomi M365. Comprueba</p>'),mk(4,'Cargador 42V 2A','Cargador básico','<p>Compatible: Xiaomi M365.</p>')]
        r=run(P); assert [x['id'] for x in r]==['3'],r; print('selftest ok'); sys.exit()
    P=json.load(open(sys.argv[1]+'/products-es.json')); r=run(P)
    json.dump(r,open(sys.argv[2],'w'),ensure_ascii=False,indent=1) if len(sys.argv)>2 else None
    for x in r: print(x['id'],x['title'],'| modelo',x['model'],'| salida',x['out_V'],'V (batería',x['charger_for_battery_V'],'V) | votos modelo',x['votes'])
    print(len(r),'hallazgos')

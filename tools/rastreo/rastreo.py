#!/usr/bin/env python3
"""Paced crawl of every sitemap URL of tienda.mi-patin.es in 20 languages, resumable between runs (state dir).
Public pages only, no secrets. usage: rastreo.py STATE_DIR probe N | maps | run SECONDS
State: map-<lang>.txt (urls), estado.json (index done per language, counters, 'activo'), problemas.jsonl (only pages with issues).
Cloudflare challenge / 429 are NOT counted as clean results: the page is retried later, run stops after 8 in a row."""
import re,sys,time,json,os,subprocess,urllib.request,urllib.error
UA='mp-livecheck/1.1'; B='https://tienda.mi-patin.es'
LANGS='es en de fr it pt nl pl ru uk cs hu ro bg el hr sv'.split()
PACE=float(os.environ.get('PACE','1.2'))
class NoRed(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
op=urllib.request.build_opener(NoRed)
def get(u):
    """-> (status, body, location, kind) kind: ok | blocked | error"""
    try:
        r=op.open(urllib.request.Request(B+u if u.startswith('/') else u,headers={'User-Agent':UA}),timeout=30)
        b=r.read().decode('utf8','replace'); return r.status,b,None,'ok'
    except urllib.error.HTTPError as e:
        b=e.read().decode('utf8','replace') if e.fp else ''
        if e.code in (301,302,308): return e.code,'',e.headers.get('location'),'ok'
        if e.code==429 or e.headers.get('cf-mitigated')=='challenge' or 'Just a moment' in b: return e.code,b,None,'blocked'
        return e.code,b,None,'ok'
    except Exception: return 0,'',None,'error'
def analyse(l,s,b,loc):
    iss=[]
    if s in (301,302,308): iss.append('redirect->'+str(loc))
    elif s!=200: iss.append(f'status {s}')
    else:
        if len(re.findall(r'<h1[\s>]',b))!=1: iss.append('h1!=1')
        if 'Liquid error' in b or 'Liquid syntax' in b: iss.append('liquid error')
        if not re.search(r'<link\s+rel="canonical"\s+href="https://tienda',b): iss.append('no canonical')
        m=re.search(r'<html[^>]*lang="([^"]+)"',b)
        if not m or m.group(1)[:2]!=l: iss.append(f'lang={m and m.group(1)}')
        if re.search(r'<img[^>]+src=""',b): iss.append('empty img')
        if 'translation missing' in b: iss.append('translation missing')
    return iss
def load(d):
    p=os.path.join(d,'estado.json')
    return json.load(open(p)) if os.path.exists(p) else {'idx':{},'n':0,'problemas':0,'bloqueos':0,'activo':False}
def save(d,st): json.dump(st,open(os.path.join(d,'estado.json'),'w'),indent=1)
def maps(d):
    def g(u): return subprocess.run(['curl','-s','-m','40','-A',UA,u],capture_output=True,text=True).stdout
    idx=g(B+'/sitemap.xml')
    subs=[s.replace('&amp;','&') for s in re.findall(r'<loc>([^<]*sitemap_(?:products|pages|collections|blogs|articles)[^<]*)',idx)]
    print(len(subs),'sub-sitemaps',flush=True)
    for l in LANGS:
        mine=[s for s in subs if (s.replace(B,'').startswith('/'+l+'/') if l!='es' else re.match(r'/sitemap_',s.replace(B,'')))]
        urls=[]
        for s in mine: urls+=[u.replace('&amp;','&') for u in re.findall(r'<loc>([^<]*)',g(s))]; time.sleep(1.5)
        urls=[u.replace(B,'') for u in urls if u.startswith(B)]
        open(os.path.join(d,f'map-{l}.txt'),'w').write('\n'.join(dict.fromkeys(urls))+'\n'); print(l,len(urls),flush=True)
def probe(d,n):
    urls=[x.strip() for x in open(os.path.join(d,'map-es.txt')) if x.strip()]
    step=max(1,len(urls)//n); ok=bl=bad=0
    for u in urls[::step][:n]:
        s,b,loc,k=get(u)
        if k=='blocked': bl+=1
        elif s==200 and '<h1' in b and 'canonical' in b: ok+=1
        else: bad+=1; print('NO',u,s,k)
        time.sleep(PACE)
    print(f'PROBE real_pages={ok} blocked={bl} other={bad}'); return ok,bl,bad
def run(d,secs):
    st=load(d); end=time.time()+secs; blocked_row=0
    for l in LANGS:
        urls=[x.strip() for x in open(os.path.join(d,f'map-{l}.txt')) if x.strip()]
        i=st['idx'].get(l,0)
        while i<len(urls):
            if time.time()>end: save(d,st); return 'pausa'
            s,b,loc,k=get(urls[i])
            if k=='blocked':
                st['bloqueos']+=1; blocked_row+=1; save(d,st)
                if blocked_row>=8: return 'bloqueado'
                time.sleep(90); continue
            blocked_row=0
            if k=='error': time.sleep(5); k2=get(urls[i]); s,b,loc,k=k2
            iss=analyse(l,s,b,loc) if k=='ok' else ['sin respuesta']
            if iss:
                st['problemas']+=1
                with open(os.path.join(d,'problemas.jsonl'),'a') as f: f.write(json.dumps({'l':l,'u':urls[i],'s':s,'iss':iss})+'\n')
            i+=1; st['idx'][l]=i; st['n']+=1
            if st['n']%50==0: save(d,st)
            time.sleep(PACE)
        st['idx'][l]=len(urls)
    save(d,st); return 'terminado'
if __name__=='__main__':
    d=sys.argv[1]; os.makedirs(d,exist_ok=True); m=sys.argv[2]
    if m=='maps':
        maps(d); st=load(d); st['idx']={}; st['n']=0; st['hecho_antes']=st.get('hecho_antes',0)+0; save(d,st)
    elif m=='probe': ok,bl,bad=probe(d,int(sys.argv[3])); sys.exit(0 if bl==0 and ok>=int(sys.argv[3])*0.9 else 1)
    elif m=='run': print(run(d,int(sys.argv[3])))

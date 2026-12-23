#!/usr/bin/env python3
"""Pre-request live gate for Merchant misrepresentation review (22-23.12). 20 langs: company data, JSON-LD return/shipping, no 'legal' next to '3 years' warranty."""
import re,json,time,subprocess,html,sys
B='https://tienda.mi-patin.es'
ALL=['','en','fr','de','it','pt','nl','pl','cs','hu','ro','bg','el','hr','sv','nb','tr','ru','uk','ar']
LANGS=[x for x in (sys.argv[1].split(',') if len(sys.argv)>1 else ALL)]
LEGAL=r'legal|légale|gesetzlich|legale|wettelijk|ustawow|zákonn|törvényes|законн|νόμιμ|νομικ|zakonsk|lagstadgad|lagliga|lovfest|yasal|قانون'
GARW=r'jótáll|jotáll|garanz|garanț|garanţ|garant|warrant|gewährleist|jamstv|jamstw|záruk|garanci|гарант|εγγύη|εγγυη|garanti|ضمان|jotáll|gwarancj|gwarant|zaruk|jamstvo'
PAGES=['/products/patinete-niu-kqi2-pro-es-gy','/products/cargador-48v-salida-54-6v-2a-conector-gx16','/','/collections/cargadores']
def get(u):
    for i in range(3):
        r=subprocess.run(['curl','-sL','-m','45','-A','Mozilla/5.0','-w','\n%{http_code}',u],capture_output=True,text=True).stdout
        b,_,c=r.rpartition('\n')
        if c=='200': return 200,b
        time.sleep(40)
    return int(c or 0),b
def text(b):
    b=re.sub(r'<script.*?</script>|<style.*?</style>','',b,flags=re.S)
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',b)))
bad=[]
for l in LANGS:
    p='/'+l if l else ''
    time.sleep(3); c,h=get(B+p+'/')
    if c!=200: bad.append((l,'home',c)); continue
    t=text(h)
    for x in ['Econix Mobility SL','B70705504','Torrevieja','644 04 08 88','mipatin.shop@gmail.com']:
        if x not in t: bad.append((l,'footer missing',x))
    for pg in PAGES[:2]:
        time.sleep(3); c,pd=get(B+p+pg)
        if c!=200: bad.append((l,pg,c)); continue
        lds=[json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',pd,re.S) if '"Offer"' in x]
        if not lds: bad.append((l,pg,'no LD')); continue
        o=lds[0]['offers']; o=o[0] if isinstance(o,list) else o
        r=o.get('hasMerchantReturnPolicy',{})
        if not(r.get('merchantReturnDays')==14 and 'restockingFee' in r): bad.append((l,pg,'LD return'))
        if not o.get('shippingDetails'): bad.append((l,pg,'LD shipping'))
    # meta descriptions (head) : legal word within 80 chars of a guarantee word + 3
    for pg_html in (pd,h):
        for mm in re.findall(r'<meta[^>]+(?:name="description"|property="og:description")[^>]*content="([^"]*)"',pg_html)+re.findall(r'<meta[^>]+content="([^"]*)"[^>]+(?:name="description"|property="og:description")',pg_html):
            md=html.unescape(mm)
            if re.search(r'(?:3|drei|trois|tres|tre|tri|три|trzy|tři|három|trei|τρία|üç|ثلاث)',md,re.I) and re.search(LEGAL,md,re.I) and re.search(r'garant|warrant|gewährleist|jamstv|jamstw|záruk|garanci|гарант|εγγύη|garanti|ضمان|jotáll|gwarancj|gwarant',md,re.I): bad.append((l,'meta legal',md[:140]))
    # warranty: any 3-year phrase near legal word, on PDP + home
    for pg_html in (pd,h):
        tt=text(pg_html)
        for m in re.finditer(r'.{0,60}(?:3|три|τρία|trzy|tři|három|trei|tri|tre|drei|trois|tres|três|drie|üç|ثلاث).{0,25}(?:año|year|an|jahr|ann|ano|jaar|lat|rok|let|év|ani|год|ро|ετ|godin|år|yıl|سنو|jahren|jahre).{0,70}',tt,re.I):
            if re.search(LEGAL,m.group(0),re.I) and re.search(GARW,m.group(0),re.I): bad.append((l,'warranty legal',m.group(0)[:120]))
    print(l or 'es','checked',flush=True)
print('PROBLEMS:',len(bad))
for b in bad: print(b)
sys.exit(1 if bad else 0)

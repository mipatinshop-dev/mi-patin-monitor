#!/usr/bin/env python3
"""Footer-pages gate: every /pages/* link in the footer of each language home must not say 'legal' guarantee next to '3 years'.
usage: gate_pages.py selftest | gate_pages.py [langs,comma] [quick: home footer + the footer guarantee page only]  (UA mp-livecheck/1.1, 5 s pause, 40-120 s cooldown on 403/429)"""
import re,sys,time,subprocess,html
B='https://tienda.mi-patin.es'
ALL=['','en','fr','de','it','pt','nl','pl','cs','hu','ro','bg','el','hr','sv','nb','tr','ru','uk','ar']
LEGAL=r'jogszabály|kötelező|legal|légal|gesetzlich|legale|wettelijk|ustawow|zákonn|zakonn|törvényes|törvény|законн|законов|закон|νόμιμ|νομικ|zakonsk|lagstadgad|lagliga|lovfest|yasal|قانون|legaal|lagbunden'
GARW=r'garanz|garanț|garanţ|garant|garancj|warrant|gewährleist|szavatoss|jótáll|jotáll|jamstv|jamstw|záruk|zaruk|garanci|гарант|гаранц|εγγύη|εγγυη|garanti|ضمان|gwarancj|gwarant|rękojm'
NUM=r'(?:(?<!\w)(?:(?<![\d.,])3(?![\d.,])|drei|trois|tres|tre|tri|три|trzy|tři|három|trei|τρία|üç|ثلاث)(?!\w)|dreij\w*|3-?jähr\w*|trzylet\w*|tříletá|tříletý|tříletou|hároméves|három\s?éves|trogodišnj\w*|treårig\w*|driejarig\w*|driejaar\w*|trienal\w*|triennal\w*|trien\w*|üç\s?yıllık|трёхлетн\w*|трехлетн\w*|трирічн\w*|тригодишн\w*|τριετ\w*|τριών ετών|3-?letn\w*|3-?ann\w*|trianual\w*)'
ALLOW=r'yasal uyarı|yasal bilgilendirme|yasal uyari|νομική ειδοποίηση|νομικές πληροφορίες|νομικά στοιχεία|إشعار قانوني|معلومات قانونية|aviso legal|información legal|informaci[oó]n legal|mentions légales|mentions legales|legal notice|legal information|note legali|informazioni legali|informazione legale|rechtliche hinweise|rechtliches|gesetzliche[n]? rechte|informații legale|informacje prawne|právní informace|jogi nyilatkozat|jogi információk|правова інформація|правовая информация|правна информация|νομικ[άα] (?:στοιχεία|πληροφορίες|ειδοποίηση)|pravne informacije|juridisk information|juridisk informasjon|juridische informatie|yasal bildirim|informação legal|informacao legal|aviso jurídico|tribunales|trybunał|juzgados|المعلومات القانونية|إشعار قانوني'
def violations(t):
    t=re.sub(ALLOW,' ',t,flags=re.I)
    out=[]
    for m in re.finditer(r'.{0,70}'+NUM+r'.{0,12}.{0,70}',t,re.I):
        s=m.group(0)
        if re.search(GARW,s,re.I) and re.search(LEGAL,s,re.I): out.append(s)
    return out
def menu_labels(fh):
    out=[]
    for m in re.finditer(r'<a[^>]*>(.*?)</a>',fh,re.S):
        lab=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',m.group(1)))).strip()
        if lab and re.search(GARW,lab,re.I) and re.search(LEGAL,lab,re.I): out.append(lab)
    return out
def text(b):
    b=re.sub(r'<script.*?</script>|<style.*?</style>','',b,flags=re.S)
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',b)))
def get(u):
    for w in (0,45,120):
        time.sleep(w)
        r=subprocess.run(['curl','-sL','-m','45','-A','mp-livecheck/1.1','-w','\n%{http_code}',u],capture_output=True,text=True).stdout
        b,_,c=r.rpartition('\n')
        if c=='200': return 200,b
    return int(c or 0),b
if sys.argv[1:]==['selftest']:
    bad=['3 év törvényes jótállás','Törvényes jótállás 3 év','3 év jogszabályi jótállás','3 év kötelező jótállás','3 év jogszabályi szavatosság','3 anni di garanzia legale','3 ani garanție legală','Dreijährige gesetzliche Garantie','trzyletnia gwarancja ustawowa','dreijährige Garantie ist gesetzlich','tříletá zákonná záruka','három éves törvényes szavatosság','trogodišnje zakonsko jamstvo','treårig lagstadgad garanti','de driejarige wettelijke garantie','трёхлетняя законная гарантия','трирічна законна гарантія','тригодишна законова гаранция','τριετής νόμιμη εγγύηση','üç yıllık yasal garanti','garantie légale de trois ans','3 év törvényes szavatosság minden termékre.','3 години законова гаранция за всички продукти.','3 Jahre gesetzliche Gewährleistung','3 años de garantía legal','Alle producten hebben 3 jaar wettelijke garantie','3 års lagstadgad garanti']
    good=['Yasal uyarı Garanti 3 yıl','Garanti 3 yıl Yasal bilgilendirme','Νομική ειδοποίηση Εγγύηση 3 χρόνια','Εγγύηση 3 χρόνια Νομικές πληροφορίες','3 év jótállás','Aviso legal Garantía 3 años','Información legal 3 años de garantía','Mentions légales Garantie 3 ans','3 ans de garantie. Mentions légales','Legal notice 3-year warranty','3 Jahre Garantie. Gesetzliche Rechte bleiben unberührt','Rechtliche Hinweise Garantie 3 Jahre','3 anni di garanzia. Note legali','3 anni di garanzia','3 ani garanție','Dreijährige Garantie','trzyletnia gwarancja','tříletá záruka','garantie de trois ans','3 év garancia minden termékre.','3 години гаранция за всички продукти.','3 Jahre Garantie','Aviso legal 3 días laborables','Informazioni legali 3 prodotti']
    assert menu_labels('<a href="/pages/garantia">Garantía legal</a>') and menu_labels('<a>Законная гарантия</a>') and menu_labels('<a>Gesetzliche Garantie</a>')
    assert not menu_labels('<a>Garantía</a><a>Aviso legal</a><a>Garantie</a>')
    assert not violations('Alicante tribunales de Alicante 3 prodotti') and not violations('Ayuda Garantía legal Preguntas tribunales')
    assert all(violations(x) for x in bad),[x for x in bad if not violations(x)]
    assert not any(violations(x) for x in good),[x for x in good if violations(x)]
    print('selftest OK'); sys.exit(0)
QUICK='quick' in sys.argv
args=[a for a in sys.argv[1:] if a!='quick']
langs=args[0].split(',') if args else ALL
bad=[];n=0
for l in langs:
    p='/'+l if l else ''
    time.sleep(5); c,h=get(B+p+'/')
    if c!=200: bad.append((l,'home',c)); continue
    f=re.search(r'<footer.*?</footer>',h,re.S); fh=f.group(0) if f else h
    for lab in menu_labels(fh): bad.append((l,'footer menu label',lab))
    links=sorted(set(re.findall(r'href="(%s/(?:pages|policies)/[^"#?]+)"'%re.escape(p),fh)))
    links=[x for x in links if '/apps/' not in x]
    if QUICK:
        gl=[m.group(1) for m in re.finditer(r'<a[^>]+href="(%s/pages/[^"#?]+)"[^>]*>(.*?)</a>'%re.escape(p),fh,re.S) if re.search(GARW,html.unescape(re.sub(r'<[^>]+>',' ',m.group(2))),re.I)]
        links=sorted(set(gl))[:1]
    for u in links:
        time.sleep(5); c,b=get(B+u); n+=1
        if c!=200: bad.append((l,u,c)); continue
        for v in violations(text(b)): bad.append((l,u,v[:130]))
    print(l or 'es','pages',len(links),flush=True)
print('PAGES CHECKED',n,'PROBLEMS',len(bad))
for b in bad: print(b)
sys.exit(1 if bad else 0)

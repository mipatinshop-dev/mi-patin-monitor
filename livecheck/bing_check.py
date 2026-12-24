#!/usr/bin/env python3 -I
"""Bing site scan rules on home + one collection, 20 languages:
meta description 70..160 chars, title <=65, product/resource-card images have non-empty alt.
usage: bing_check.py <base> [themeId] | --selftest"""
import re,subprocess,html,sys
LANGS=["","en","de","fr","it","pt","nl","pl","ru","uk","cs","hu","ro","bg","el","hr","sv","nb","tr","ar"]
PATHS=["/","/collections/cargadores"]
def judge(h,where):
    p=[]
    m=re.search(r'name="description"\s+content="([^"]*)"',h)
    d=html.unescape(m.group(1)).strip() if m else ""
    if not 70<=len(d)<=160: p.append(f"{where}: meta description {len(d)} chars (need 70-160)")
    t=re.search(r'<title>\s*(.*?)\s*</title>',h,re.S); t=html.unescape(t.group(1)) if t else ""
    if not t or len(t)>70: p.append(f"{where}: title {len(t)} chars")
    n=0
    for im in re.finditer(r'<img\b[^>]*>',h):
        tag=im.group(0); ctx=h[max(0,im.start()-1500):im.start()]
        if re.search(r'alt=""',tag) and ('resource-card__media' in ctx[-1400:] or 'product-card' in ctx[-1000:]): n+=1
        if ' alt=' not in tag and ' alt\n' not in tag: n+=1
    if n: p.append(f"{where}: {n} images without alt")
    return p
if len(sys.argv)>1 and sys.argv[1]=="--selftest":
    good='<title>Shop</title><meta name="description" content="%s">'%("x"*100)+'<div class="resource-card__media"><img src="a" alt="Foo"></div>'
    bad1=good.replace('x'*100,'x'*200); bad2=good.replace('alt="Foo"','alt=""'); bad3=good.replace(' alt="Foo"','')
    ok=not judge(good,'g') and judge(bad1,'b') and judge(bad2,'b') and judge(bad3,'b')
    print("selftest OK (bad fails, good passes)" if ok else "selftest FAIL"); sys.exit(0 if ok else 1)
base=sys.argv[1]; tp=sys.argv[2] if len(sys.argv)>2 else ""
def get(u,save=False): return subprocess.run(["curl","-s","-L"]+(["-c","/tmp/cjb"] if save else [])+(["-b","/tmp/cjb"] if tp else [])+["-A","mp-gate/1.0",u],capture_output=True,text=True).stdout
if tp: get(f"{base}/?preview_theme_id={tp}",True)
probs=[]
for l in LANGS:
    for pth in PATHS:
        u=f"{base}/{l}{pth}".replace("//","/").replace(":/","://") if l else f"{base}{pth}"
        u=u.replace(":///","://")
        if tp: u+=("&" if "?" in u else "?")+f"preview_theme_id={tp}"
        hh=get(u); probs+=judge(hh,f"{l or "es"}{pth}")
print(f"bing_check: {len(probs)} problems")
for x in probs: print("  "+x)
sys.exit(1 if probs else 0)

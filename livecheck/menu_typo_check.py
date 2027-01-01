#!/usr/bin/env python3
"""Menu/model lists must not show known typos and must not have empty items (29.12: «Cecotec Bongo Seria A+»).
Usage: menu_typo_check.py <base> <themeId|''>   |   --selftest"""
import sys, re, time, urllib.request, http.cookiejar
TYPOS = ['Seria A+']   # compared case-insensitively, attributes included (data-name="cecotec bongo seria a+" broke search 1.01)
BAD_LINKS = ['/sub-conector', '/collections/accesorios/sub-soporte-movil']   # nav entries with <3 products / wrong parent (hidden or fixed 1.01)   # add every typo found in menu/model names here (correct form is not listed)
def judge(html):
    out = []
    text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.S)
    low = text.lower()
    for t in TYPOS:
        if t.lower() in low: out.append(f"typo «{t}» visible (text or attribute)")
    for l in BAD_LINKS:
        if l in text: out.append(f"link {l} must not be in the page")
    n = len(re.findall(r'<span class="menu-list__link-title">\s*</span>', text))
    if n: out.append(f"{n} empty menu item title(s)")
    n = len(re.findall(r'class="mp-fd__model"[^>]*><span>\s*</span>', text))
    if n: out.append(f"{n} empty model name(s) in the finder")
    return out
if sys.argv[1] == '--selftest':
    bad = judge('<li>Cecotec Bongo Seria A+</li>') and judge('<span class="menu-list__link-title"> </span>')
    bad = bad and judge('<li data-name="cecotec bongo seria a+">') and judge('<a href="/collections/consumibles-herramientas/sub-conector">')
    good = judge('<li>Cecotec Bongo Serie A+</li><span class="menu-list__link-title">Ayuda</span><script>"Seria A+"</script>')
    ok = bool(bad) and not good; print('selftest OK (bad fails, good passes)' if ok else 'selftest FAILED'); sys.exit(0 if ok else 1)
base, th = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else '')
cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj)); op.addheaders = [('User-Agent', 'mp-gate/1.0')]
q = ('?preview_theme_id=' + th) if th else ''
def get(u):
    for i in range(3):
        try: return op.open(u, timeout=40).read().decode('utf8', 'replace')
        except Exception: time.sleep(4)
    return ''
if th: get(f'{base}/{q}'); time.sleep(2)
probs = []; n = 0
for lang in ('', '/en', '/de', '/fr', '/it', '/pt', '/nl', '/pl', '/ru', '/uk', '/cs', '/hu', '/ro', '/bg', '/el', '/hr', '/sv'):
    for path in ('/', '/collections/patinetes-electricos', '/pages/marcas'):
        html = get(f'{base}{lang}{path}{q}')
        if not html: probs.append(f"  {lang}{path}: not loaded (blind)"); continue
        n += 1; probs += [f"  {lang}{path}: {m}" for m in judge(html)]
print(f'menu_typo: {len(probs)} problems ({n} pages checked)'); print('\n'.join(probs)); sys.exit(1 if probs else 0)

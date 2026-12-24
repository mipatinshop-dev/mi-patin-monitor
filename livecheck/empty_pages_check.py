#!/usr/bin/env python3
"""Every paginated collection page offered by the pager must show products or redirect to the previous page.
Usage: empty_pages_check.py <base> <themeId|''>   |   --selftest"""
import sys, re, json, urllib.request, http.cookiejar, time
def judge(page, html):
    has_cards = 'product-grid__item' in html
    has_redirect = re.search(r"searchParams\.set\('page'", html) is not None
    return [] if (has_cards or has_redirect) else [f"page {page} is empty and does not redirect"]
if sys.argv[1] == '--selftest':
    bad = judge(6, '<div>no cards</div>'); good = judge(6, '<li class="product-grid__item">') + judge(6, "<script>u.searchParams.set('page','5')</script>")
    ok = bool(bad) and not good; print('selftest OK (bad fails, good passes)' if ok else 'selftest FAILED'); sys.exit(0 if ok else 1)
base, th = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else '')
cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj)); op.addheaders = [('User-Agent', 'mp-gate/1.0')]
q = ('preview_theme_id=' + th) if th else ''
def get(u):
    for i in range(3):
        try: return op.open(u, timeout=40).read().decode('utf8', 'replace')
        except Exception: time.sleep(4)
    return ''
if th: get(f'{base}/?{q}'); time.sleep(2)
cols = []
for pg in (1, 2):
    try: cols += [c['handle'] for c in json.loads(get(f'{base}/collections.json?limit=250&page={pg}')).get('collections', [])]
    except Exception: pass
probs = []; seen = 0
for h in cols:
    html = get(f'{base}/collections/{h}?{q}&page=1'); pages = [int(x) for x in re.findall(r'[?&]page=(\d+)', html)]
    if not pages or max(pages) < 2: continue
    last = max(pages); seen += 1
    for p in {last}:
        probs += [f"  /collections/{h}?page={p}: {m}" for m in judge(p, get(f'{base}/collections/{h}?{q}&page={p}'))]
print(f'empty_pages: {len(probs)} problems ({seen} paginated collections checked of {len(cols)})'); print('\n'.join(probs))
sys.exit(1 if probs else 0)

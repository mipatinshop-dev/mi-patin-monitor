#!/usr/bin/env python3
"""Blog cover alt (26.12): on every non-ES language the alt of an article's cover image must equal the page H1
(the Spanish alt of the file must not leak). ES keeps its own alt.
Usage: alt_cover_check.py <preview_theme_id|''> [per_lang=3]   |   --selftest
25.12 lesson: the fix was first made in blocks/_blog-post-featured-image, which templates/article.json does not use
(it renders blocks/image.liquid), and no gate step looked at the cover alt."""
import sys, re, html, time, urllib.request, http.cookiejar
BASE = "https://tienda.mi-patin.es"
LANGS = ["en", "de", "fr", "it", "pt", "nl", "pl", "ru", "uk", "cs", "hu", "ro", "bg", "el", "hr", "sv", "nb", "tr", "ar"]
UA = "mp-gate/1.0"

def norm(s): return re.sub(r"\s+", " ", html.unescape(s).replace("\xa0", " ")).strip()

def judge(page):
    """-> list of problems for one article page of a non-ES language"""
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    h1 = norm(re.sub(r"<[^>]+>", "", h1.group(1))) if h1 else None
    alts = []
    for m in re.finditer(r"<img\b[^>]*cdn/shop/articles/[^>]*>", page, re.S):
        a = re.search(r'alt="([^"]*)"', m.group(0))
        if a: alts.append(norm(a.group(1)))
    if not alts: return []          # article without cover: nothing to judge
    if h1 not in alts: return [f"alt de portada «{alts[0][:60]}» != h1 «{str(h1)[:60]}»"]
    return []

def selftest():
    good = '<h1>Titel A</h1><img src="//x/cdn/shop/articles/a.jpg" alt="Titel A">'
    bad = '<h1>Titel A</h1><img src="//x/cdn/shop/articles/a.jpg" alt="Título A en español">'
    none = '<h1>Titel A</h1><img src="//x/cdn/shop/files/a.jpg" alt="x">'
    ok = judge(bad) and not judge(good) and not judge(none)
    print("selftest OK (bad fails, good passes)" if ok else "selftest FAILED"); return 0 if ok else 1

def opener(pv):
    cj = http.cookiejar.CookieJar(); o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    o.addheaders = [("User-Agent", UA)]
    if pv:
        try: o.open(f"{BASE}/?preview_theme_id={pv}", timeout=40).read()
        except Exception: pass
    return o

def get(o, url, pv):
    sep = "&" if "?" in url else "?"
    for i in range(3):
        try:
            r = o.open(url + (f"{sep}preview_theme_id={pv}" if pv else ""), timeout=60).read().decode("utf8", "replace")
            if len(r) > 20000: return r
        except Exception: pass
        time.sleep(6)
    return ""

def main():
    if sys.argv[1:2] == ["--selftest"]: return selftest()
    pv = (sys.argv[1] if len(sys.argv) > 1 else "").strip(); n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    o = opener(pv); probs = []; seen = 0
    for l in LANGS:
        idx = get(o, f"{BASE}/{l}/blogs/blog", pv)
        links = list(dict.fromkeys(re.findall(rf'href="(/{l}/blogs/blog/[^"?#]+)"', idx)))[:40]
        done = 0
        for u in links:
            if done >= n: break
            pg = get(o, BASE + u, pv)
            if not pg: continue
            if "cdn/shop/articles/" not in pg: continue     # no cover on this article
            done += 1; seen += 1
            for p in judge(pg): probs.append(f"[{l}] {u}: {p}")
            time.sleep(1.5)
        if done == 0: probs.append(f"[{l}] BLIND: no article with cover found/loaded")
    print(f"alt_cover: {len(probs)} problems ({seen} articles)")
    for p in probs: print("  " + p)
    return 1 if probs else 0

if __name__ == "__main__": sys.exit(main())

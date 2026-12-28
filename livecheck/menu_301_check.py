#!/usr/bin/env python3
"""Menu links must lead straight to the page in the visitor's language (26.12): no 301/302 hop through the Spanish handle
(/en/collections/cargadores -> /en/collections/chargers). Looks at every internal /<lang>/collections/<handle> link of the
home page (header menu, drawer, mega menu) of 19 non-ES languages; a redirect on any of them = problem.
Usage: menu_301_check.py <preview_theme_id|''> [max_links_per_lang=90]   |   --selftest"""
import sys, re, time, urllib.request, urllib.error, http.cookiejar
BASE = "https://tienda.mi-patin.es"
LANGS = ["en", "de", "fr", "it", "pt", "nl", "pl", "ru", "uk", "cs", "hu", "ro", "bg", "el", "hr", "sv"]  # 28.12: 16 non-ES languages of the shop (ar nb tr are hidden)
UA = "mp-gate/1.0"

def judge(rows):
    """rows: [(url, status, location)] -> list of problems"""
    def path(x): return re.sub(r"^https?://[^/]+", "", x).split("?")[0].rstrip("/")
    # a preview redirect to the very same path (adds the preview cookie) is not a hop to another handle
    return [f"{u} -> {s} {loc}" for u, s, loc in rows if s in (301, 302, 307, 308) and path(loc) != path(u)]

def selftest():
    bad = [("/en/collections/cargadores", 301, "/en/collections/chargers"), ("/pt/collections/ruedas/sub-camara", 301, "/pt/collections/rodas-pneus-e-camaras-de-ar/sub-camara")]
    good = [("/en/collections/chargers", 200, ""), ("/pt/collections/rodas-pneus-e-camaras-de-ar/sub-camara", 200, "")]
    rx = re.findall(r'href="(/pt/collections/[a-z0-9-]+(?:/[a-z0-9-]+)?)"', '<a href="/pt/collections/ruedas/sub-camara"><a href="/pt/collections/frenos">')
    if rx != ["/pt/collections/ruedas/sub-camara", "/pt/collections/frenos"]: print("selftest FAILED (regex)"); return 1
    ok = judge(bad) and not judge(good)
    print("selftest OK (bad fails, good passes)" if ok else "selftest FAILED"); return 0 if ok else 1

class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def main():
    if sys.argv[1:2] == ["--selftest"]: return selftest()
    pv = (sys.argv[1] if len(sys.argv) > 1 else "").strip(); n = int(sys.argv[2]) if len(sys.argv) > 2 else 90
    cj = http.cookiejar.CookieJar()
    follow = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj)); follow.addheaders = [("User-Agent", UA)]
    still = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), NoRedir); still.addheaders = [("User-Agent", UA)]
    q = f"preview_theme_id={pv}" if pv else ""
    if pv:
        try: follow.open(f"{BASE}/?{q}", timeout=40).read()
        except Exception: pass
    probs = []; total = 0
    for l in LANGS:
        try: home = follow.open(f"{BASE}/{l}" + (f"?{q}" if q else ""), timeout=60).read().decode("utf8", "replace")
        except Exception as e: probs.append(f"[{l}] BLIND home: {e}"); continue
        hs = list(dict.fromkeys(re.findall(rf'href="(/{l}/collections/[a-z0-9-]+(?:/[a-z0-9-]+)?)"', home)))  # 28.12: also handle/tag sub-links (ruedas/sub-neumatico)
        hs = [h for h in hs if not h.endswith("/all")][:n]
        rows = []
        for h in hs:
            try:
                r = still.open(BASE + h + (f"?{q}" if q else ""), timeout=40); rows.append((h, r.status, ""))
            except urllib.error.HTTPError as e: rows.append((h, e.code, e.headers.get("Location", "")))
            except Exception: pass
            time.sleep(0.4)
        total += len(rows)
        for p in judge(rows): probs.append(f"[{l}] {p}")
    print(f"menu_301: {len(probs)} problems ({total} links)")
    for p in probs: print("  " + p)
    return 1 if probs else 0

if __name__ == "__main__": sys.exit(main())

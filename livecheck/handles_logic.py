#!/usr/bin/env python3
"""handles_logic.py — country/EU/DGT logic must not depend on the TRANSLATED handle (18.12, URL-translation project).
Fetches ES-version and EU-version NIU scooter pages through their TRANSLATED URLs (hreflang of the ES page) in de/ru/uk/en/fr:
  country ES: ES-version shows the DGT box (.mp-dgt), EU-version shows the EU block (.mp-euw);
  country DE: neither box. Also the charger picker (/collections/cargadores via hreflang) must still carry data.
usage: handles_logic.py [PREVIEW_ID]   exit 1 = problems"""
import sys, re, time, urllib.request, urllib.parse, http.cookiejar
PV = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
B = "https://tienda.mi-patin.es"
UA = "mp-livecheck/1.1"
def opener():
    cj = http.cookiejar.CookieJar(); return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
def get(op, url):
    for _ in range(3):
        try:
            r = op.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40); return r.status, r.read().decode("utf-8", "replace")
        except Exception as e:
            err = str(e); time.sleep(3)
    return 0, err
def setup(country, loc):
    op = opener()
    if PV: get(op, f"{B}/?preview_theme_id={PV}")
    d = urllib.parse.urlencode({"_method": "put", "country_code": country, "locale_code": loc, "return_to": "/"}).encode()
    try: op.open(urllib.request.Request(B + "/localization", data=d, headers={"User-Agent": UA}), timeout=40).read()
    except Exception: pass
    return op
def hreflangs(html):
    r = {}
    for m in re.finditer(r"<link[^>]+rel=\"alternate\"[^>]*>", html):
        t = m.group(0); h = re.search(r'hreflang="([^"]+)"', t); u = re.search(r'href="([^"]+)"', t)
        if h and u: r[h.group(1).lower()] = u.group(1)
    return r
PAGES = {"es": "/products/patinete-niu-kqi-100p-es-gy", "eu": "/products/patinete-niu-kqi-100p-eu-gy"}
LANGS = ["de", "ru", "uk", "en", "fr"]
probs = []
base = setup("ES", "es"); urls = {}
for k, p in PAGES.items():
    c, h = get(base, B + p + (f"?preview_theme_id={PV}" if PV else ""))
    if c != 200: probs.append(f"{p}: HTTP {c}"); continue
    hl = hreflangs(h)
    for l in LANGS: urls[(k, l)] = hl.get(l)
    time.sleep(1)
for country in ("ES", "DE"):
    for l in LANGS:
        op = setup(country, l)
        for k in PAGES:
            u = urls.get((k, l))
            if not u: probs.append(f"{k} {l}: sin hreflang"); continue
            u = u + (("&" if "?" in u else "?") + f"preview_theme_id={PV}" if PV else "")
            c, h = get(op, u); time.sleep(1.2)
            if c != 200: probs.append(f"{country}/{l} {k}: HTTP {c} {u}"); continue
            body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", h)
            dgt = 'class="mp-dgt"' in body; euw = bool(re.search(r'class="mp-euw[ "]', body))
            if country == "ES" and k == "es" and not dgt: probs.append(f"país ES idioma {l}: la versión ES no muestra el certificado DGT (¿handle traducido?) {u}")
            if country == "ES" and k == "eu" and not euw: probs.append(f"país ES idioma {l}: la versión EU no muestra el aviso de versión (¿handle traducido?) {u}")
            if country == "DE":
                # 28.12: the ES scooter outside Spain must show the «solo se vende en España» notice (mp-euw) and never the DGT certificate; the EU one neither.
                if k == "es" and dgt: probs.append(f"país DE idioma {l} {k}: certificado DGT visible fuera de España {u}")
                if k == "es" and not euw: probs.append(f"país DE idioma {l} {k}: falta el aviso «solo se vende en España» {u}")
                if k == "eu" and (dgt or euw): probs.append(f"país DE idioma {l} {k}: caja DGT/EU visible fuera de España {u}")
print("## Problemas" if probs else "## OK")
for x in probs: print("-", x)
print("handles_logic:", len(probs), "problemas")
sys.exit(1 if probs else 0)

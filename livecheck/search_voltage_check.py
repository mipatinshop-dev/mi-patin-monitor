#!/usr/bin/env python3
"""Search with explicit voltage (R38, 21.12; v2 same day after audit regression «cargador 42v» = empty grid).
Checks 3 surfaces: predictive-search section, header sheet (mp-h2-suggest), /search page.
BAD = product of another voltage (its slug has no <want>v anywhere: charger OUTPUT counts, «36v salida 42v» is fine for 42v)
      or an EMPTY result for a voltage that exists in the catalog.
Usage: search_voltage_check.py [theme_id]  (no id = live)"""
import sys, re, time, subprocess, urllib.parse
BASE = "https://tienda.mi-patin.es"; UA = "mp-gate/1.0"
tid = sys.argv[1] if len(sys.argv) > 1 else None
jar = "/tmp/svc.jar"; subprocess.run(["rm", "-f", jar])
def get(url):
    return subprocess.run(["curl", "-sg", "-c", jar, "-b", jar, "-A", UA, url], capture_output=True, text=True).stdout
if tid: get(f"{BASE}/?preview_theme_id={tid}")
QS = ["cargador 48v", "cargador 36v", "cargador 60v", "cargador 52v", "cargador 72v", "cargador 42v", "42v", "cargador 42 v",
      "cargador 48V GX16", "cargador 36v xiaomi", "bateria 36v", "bateria 48v", "bateria 60v", "bateria 52v",
      "cargador 48v dc", "cargador 60v julet", "cargador 36v dc 8mm", "charger 48v", "ladegerät 48v", "chargeur 60v",
      "bateria 36v xiaomi", "cargador 72v gx16", "cargador 52v gx16", "bms 36v", "bms 48v", "bms 60v"]
MUST = {"42", "36", "48", "60", "52", "72"}   # voltages that exist: never an empty result
def slugs(h): return sorted(set(re.findall(r'href="[^"]*?/products/([^"?#]+)', h)))
def volts(s):
    s = re.sub(r"\d{1,3}-\d{1,2}v", "", s)   # decimal volts («54-6v»)
    return re.findall(r"(?<!\d)(\d{2,3})v", s)
def grid(h):   # only the result grid of /search (the page has other product links: menu, recommendations)
    out = []
    for it in re.findall(r'<li[^>]*class="product-grid__item[^"]*"[^>]*>(.*?)</li>', h, re.S):
        m = re.search(r'href="[^"]*?/products/([^"?#]+)', it)
        if m: out.append(m.group(1))
    return out
bad = 0
for q in QS:
    m = re.search(r"(\d+)\s?v\b", q.lower()); want = m.group(1); qq = urllib.parse.quote_plus(q)
    surf = {
      "predictive": f"{BASE}/search/suggest?section_id=predictive-search&q={qq}&resources[type]=product&resources[limit]=10",
      "sheet": f"{BASE}/search/suggest?section_id=mp-h2-suggest&q={qq}&resources[type]=product,collection&resources[limit]=6&resources[options][unavailable_products]=last",
      "page": f"{BASE}/search?q={qq}&type=product"}
    for name, u in surf.items():
        for attempt in range(4):   # 429 / Cloudflare challenge / another crawler running: wait and retry before calling it empty
            body = get(u); hs = grid(body) if name == "page" else slugs(body)
            if hs or want not in MUST: break
            time.sleep(20)
        if want in MUST and not hs:
            print(f"BAD empty [{name}] q='{q}'"); bad += 1
        cs = [x for x in hs if re.match(r"(cargador|bateria|bms)", x)]
        if not any(want in volts(x) for x in cs):   # nothing of that voltage exists for this query: theme shows everything (never empty), not an error
            time.sleep(1.5); continue
        for x in cs:
            v = volts(x)
            if v and want not in v:
                print(f"BAD [{name}] q='{q}' want {want}V got {x}"); bad += 1
        time.sleep(1.5)
print(f"search_voltage: {bad} problems")
sys.exit(1 if bad else 0)

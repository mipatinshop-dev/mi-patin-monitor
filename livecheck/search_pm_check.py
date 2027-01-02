#!/usr/bin/env python3
"""1.01.2027 search class «model + part» (predictive search on the theme copy). Read only.
uso: search_pm_check.py <theme_id> | --selftest. Passes when, for a query with a known model: no part of ANOTHER model is shown
and a part of the own model (if any) comes first. 1 query / 3 s. BLIND (exit 2) when the preview theme is not applied."""
import json, sys, time, re, urllib.request, urllib.parse, http.cookiejar
QUERIES = ["bateria Dualtron Thunder", "bateria Ninebot Max G2", "bateria SmartGyro Rockway", "bateria Xiaomi 1S", "bateria Xiaomi Essential", "camara Cecotec Bongo Serie A", "camara Ninebot Max G2", "camara Xiaomi 1S", "camara Xiaomi Mi 3", "camara Zero 10X", "cargador Cecotec Bongo Serie A", "cargador Cecotec Bongo Serie S", "cargador Kukirin G3", "cargador Ninebot F40", "cargador Niu KQi3 Pro", "freno Cecotec Bongo Serie S", "freno Dualtron Mini", "freno Dualtron Thunder", "freno SmartGyro Rockway", "freno SmartGyro Speedway", "freno Xiaomi Mi 3", "freno Xiaomi Mi 4 Pro", "neumatico Cecotec Bongo Serie A", "neumatico Dualtron Mini", "neumatico Ninebot Max G30", "neumatico Vsett 9", "rueda Cecotec Bongo Serie S", "rueda Ninebot F40", "rueda Vsett 9", "rueda Xiaomi Mi 3"]
MODELS = {"Xiaomi Mi 3": ["xiaomi mi 3", "xiaomi m365", "xiaomi mi3"], "Xiaomi Pro 2": ["xiaomi pro 2"], "Xiaomi 1S": ["xiaomi 1s"], "Xiaomi Essential": ["xiaomi essential"], "Xiaomi Mi 4 Pro": ["xiaomi mi 4 pro"], "Ninebot Max G30": ["ninebot max g30"], "Ninebot Max G2": ["ninebot max g2"], "Ninebot F40": ["ninebot f40"], "Niu KQi3 Pro": ["niu kqi3"], "Cecotec Bongo Serie A": ["cecotec bongo serie a"], "Cecotec Bongo Serie S": ["cecotec bongo serie s"], "Kukirin G2 Pro": ["kukirin g2"], "Kukirin G3": ["kukirin g3"], "SmartGyro Rockway": ["smartgyro rockway"], "SmartGyro Speedway": ["smartgyro speedway"], "Dualtron Thunder": ["dualtron thunder"], "Dualtron Mini": ["dualtron mini"], "Zero 10X": ["zero 10x"], "Vsett 9": ["vsett 9"]}

def own(tags, q):
    ql = q.lower()
    for m, keys in MODELS.items():
        if m.lower() in ql:
            t = [x[7:].lower() for x in tags if x.startswith("modelo:")]
            if not t: return "U"
            return "O" if any(any(k in x or x in k for k in keys + [m.lower()]) for x in t) else "M"
    return "?"

def verdict(q, cls):
    p = []
    if "M" in cls: p.append(f"{q}: pieza de otro modelo visible ({''.join(cls)})")
    if "O" in cls and cls[0] != "O": p.append(f"{q}: la pieza propia no es la primera ({''.join(cls)})")
    return p

if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
    ok = verdict("x", ["M", "O"]) and verdict("x", ["U", "O"]) and not verdict("x", ["O", "U", "U"]) and not verdict("x", ["U", "U"])
    print("SELFTEST OK" if ok else "SELFTEST FAIL"); sys.exit(0 if ok else 1)

T = sys.argv[1]; U = "https://tienda.mi-patin.es"
cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", "Mozilla/5.0 (compatible; MiPatinTienda-monitor/1.0)")]
def get(u):
    for a in range(3):
        try: return op.open(u, timeout=40).read().decode("utf-8", "replace")
        except Exception as e: time.sleep(30 if "429" in str(e) else 5)
    return None
get(f"{U}/?preview_theme_id={T}"); time.sleep(2); h0 = get(f"{U}/?preview_theme_id={T}") or ""
if str(T) not in h0:
    print("BLIND: preview not applied"); sys.exit(2)
probs, fails, n = [], 0, 0
for q in QUERIES:
    h = get(f"{U}/search/suggest?q={urllib.parse.quote(q)}&section_id=predictive-search"); time.sleep(1.5)
    j = get(f"{U}/search/suggest.json?q={urllib.parse.quote(q)}&resources%5Btype%5D=product&resources%5Blimit%5D=10"); time.sleep(1.5)
    if h is None or j is None:
        fails += 1
        if fails >= 2: print("BLIND: 2 fallos seguidos"); sys.exit(2)
        continue
    fails = 0; n += 1
    tags = {p["handle"]: p.get("tags", []) for p in json.loads(j)["resources"]["results"]["products"]}
    hs = []
    for m in re.finditer(r'href="/products/([^"?]+)', h):
        if m.group(1) not in hs: hs.append(m.group(1))
    cls = [own(tags.get(x, []), q) if x in tags else "?" for x in hs]
    probs += verdict(q, cls)
for p in probs: print("PROBLEMA " + p)
print(f"search_pm: {len(probs)} problemas ({n} consultas)"); sys.exit(1 if probs else 0)

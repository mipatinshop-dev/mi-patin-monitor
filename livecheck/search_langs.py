#!/usr/bin/env python3
"""Search on all 20 languages (Alex 21.12: «поиски все работали»). Plain HTTP, ~1 req/3 s, ~4 min with LANGS subset, ~25 min full.
Checks per language:
  1. /search by voltage («48v gx16», «42v», «60v»): non-empty and NO product of another voltage (charger output counts: «36v salida 42v» is fine for 42v).
  2. /search «<type> <model>» (type words translated, from tipos-producto-20-idiomas.json): non-empty, first-page has the model.
  3. /search/suggest.json: 6 hits, except ar (Shopify answers 417 «Unsupported buyer locale»: theme falls back to Enter → /search; not an error).
Usage: search_langs.py [--selftest] ; LANGS=es,de limits; MODEL=1 adds check 2 (needs the json path in TIPOS)."""
import json, os, re, subprocess, sys, time, urllib.parse
B = "https://tienda.mi-patin.es"
TIPOS = os.environ.get("TIPOS", "/mnt/project-files/mi-patin/audit/indep2-textos-2026-12-21/tipos-producto-20-idiomas.json")
def volts(s):
    s = re.sub(r"\d{1,3}-\d{1,2}-?v", "", s)           # decimals «54-6v»
    return re.findall(r"(?<!\d)(\d{2,3})-?v(?![a-z])", s)
def grid(h):
    out = []
    for it in re.findall(r'<li[^>]*class="product-grid__item[^"]*"[^>]*>(.*?)</li>', h, re.S):
        m = re.search(r'/products/([^"?#]+)', it)
        if m: out.append(m.group(1))
    return out
def wrong_volts(slugs, want):
    return [s for s in slugs if volts(s) and want not in volts(s)]
if sys.argv[1:] == ["--selftest"]:
    assert volts("chargeur-36v-sortie-42-v-connecteur") == ["36", "42"]
    assert wrong_volts(["cargador-48v-gx16", "cargador-60v-julet"], "48") == ["cargador-60v-julet"]
    assert wrong_volts(["cargador-36v-salida-42v"], "42") == []
    assert wrong_volts(["cargador-48v-salida-54-6v"], "48") == []
    print("selftest ok"); sys.exit(0)
def get(u):
    for a in range(3):
        time.sleep(3)
        r = subprocess.run(["curl", "-sg", "-A", "mp-livecheck/1.1", "-m", "40", u], capture_output=True, text=True).stdout
        if r and "Just a moment" not in r: return r
        time.sleep(25)
    return ""
T = json.load(open(TIPOS)) if os.path.exists(TIPOS) else {}
L = os.environ.get("LANGS", "es,en,pt,fr,de,it,nl,pl,cs,hu,ro,sv,el,bg,hr,nb,tr,ru,uk,ar").split(",")
bad = []
for l in L:
    pre = "" if l == "es" else "/" + l
    for q, want in [("48v gx16", "48"), ("42v", "42"), ("60v", "60")]:
        sl = grid(get(f"{B}{pre}/search?q={urllib.parse.quote_plus(q)}&type=product"))
        w = wrong_volts(sl, want)
        if not sl or w: bad.append(f"{l} «{q}»: {'EMPTY' if not sl else w[:3]}")
    if os.environ.get("MODEL") and l in T or (os.environ.get("MODEL") and l == "es"):
        for t in ["Neumático", "Batería"]:
            word = t if l == "es" else list(T[l][t])[0]
            q = f"{word} ninebot g30"; sl = grid(get(f"{B}{pre}/search?q={urllib.parse.quote_plus(q)}&type=product"))
            if not any("g30" in s for s in sl): bad.append(f"{l} «{q}»: no G30 on first page ({len(sl)} results)")
    if l != "ar":
        try: n = len(json.loads(get(f"{B}{pre}/search/suggest.json?q=cargador+48v&resources[type]=product&resources[limit]=6"))["resources"]["results"]["products"])
        except Exception: n = -1
        if n < 1: bad.append(f"{l} suggest.json: {n}")
print("\n".join(bad) if bad else "search_langs: 0 problems"); print(f"search_langs: {len(bad)} problems"); sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Compatibilidad pieza ↔ modelo: la tienda nunca puede afirmar MÁS que ewheel.es (eWheel responde de garantía y devoluciones).
Solo páginas públicas de las dos tiendas, sin secretos. ~430 páginas de ewheel.es a ≤1 petición/s (≈30 min).

  A (ERROR)  pieza con etiqueta «modelo:X» en tienda.mi-patin.es que ewheel.es NO lista en la página del modelo X
  B (ERROR)  dos modelos distintos comparten una página de modelo (p. ej. «Serie S» y «Serie S+»)
  C (info)   piezas que ewheel.es lista para el modelo, vendemos, y no listamos (casi todo cargadores quitados por voltaje)

python3 compat.py OUT [--cache DIR] [--selftest]      exit 1 si hay A o B
"""
import json, os, re, sys, time, unicodedata, collections, urllib.request, urllib.parse, urllib.error

EW, MP = "https://ewheel.es", "https://tienda.mi-patin.es"
UA = {"User-Agent": "Mozilla/5.0 (compatible; MiPatinTienda-monitor/1.0)"}
# nombre en nuestra tienda -> títulos de página en ewheel.es además del propio (alias del conector: ewheel.MODEL_FIX, coma partida)
ALIAS = {"Dualtron Achilleus": ["Dualtron Achilles"], "Niu KQi1 Pro": ["Niu KQ1 pro"], "Xiaomi Mi 4 Pro Plus": ["Xiaomi Mi4 Pro Plus"],
         "Ninebot KickScooter MAX G2": ["Ninebot G2 Max"], "Cecotec Bongo Serie A+": ["Cecotec Bongo Seria A+"],
         "Cecotec Bongo D20": ["Cecotec Bongo Serie D20"], "Niu KQi300X": ["NIU KQi300"],
         "Neoscoot Neoride": ["Neoride Neoscoot", "Neoscoot"], "Ninebot Max G2 E versión 2025": ["Ninebot Max G2 E versón 2025"],
         "Cecotec Outsider E-Volution 8": ["Cecotec Outsider E-Volution 8,5 Phoenix"]}
NO_BRAND = ("VIKETORY", "ENGWE")   # ewheel.es titula estas páginas sin la marca («Arenox», «L20 Boost»)
# conector mapping.MODEL_HANDLE: modelos con «+» que tienen página propia
HANDLE = {"Cecotec Bongo Serie S+": "cecotec-bongo-serie-s-plus", "Cecotec Bongo Serie A+": "cecotec-bongo-serie-a-plus",
          "Cecotec Bongo Serie A+ Connected": "cecotec-bongo-serie-a-plus-connected"}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def norm(t): return re.sub(r"\s+", " ", (t or "").replace(".", ",").strip().lower())   # la etiqueta guarda «8.5», el título «8,5»
def base(sku): return sku.rsplit("-", 1)[0].upper() if sku else ""   # ewheel.es: «CMM087-IU» -> CMM087


class Stop(Exception): pass
_fails = 0
def get(url):
    """Texto de la página; None si 404. Dos fallos seguidos -> parar (regla del proyecto)."""
    global _fails
    url = urllib.parse.quote(url, safe=":/?&=%")
    for a in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")
            _fails = 0; return r
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(30 * (a + 1) if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    _fails += 1
    if _fails >= 2: raise Stop(url)
    return None
def paged(url, key):
    out, page = [], 1
    while True:
        b = get(f"{url}{'&' if '?' in url else '?'}limit=250&page={page}")
        if b is None: return out if page > 1 else None
        rows = json.loads(b)[key]; out += rows
        if len(rows) < 250: return out
        page += 1; time.sleep(1.1)


def our_models(products):
    """{modelo: {sku}} y {sku: producto} desde las etiquetas públicas."""
    tags, bysku = collections.defaultdict(set), {}
    for p in products:
        skus = [v["sku"].upper() for v in p["variants"] if v.get("sku")]
        for s in skus: bysku[s] = p
        for t in p.get("tags") or []:
            if t.startswith("modelo:"): tags[t[7:]].update(skus)
    return tags, bysku
def ew_pages(name, bytitle, byhandle):
    """Handles de ewheel.es que son la página del modelo `name` (título igual; alias; sin marca; mismo handle)."""
    titles = [name] + ALIAS.get(name, [])
    if name.split(" ")[0] in NO_BRAND: titles.append(name.split(" ", 1)[-1])
    hs = [c["handle"] for t in titles for c in bytitle.get(norm(t), [])]
    if not hs and slug(name) in byhandle: hs = [slug(name)]
    return list(dict.fromkeys(hs))
def collisions(names):
    seen = collections.defaultdict(dict)
    for n in names: seen[HANDLE.get(n) or slug(n)].setdefault(n.lower(), n)
    return {h: sorted(v.values()) for h, v in seen.items() if len(v) > 1}
def compare(tags, bysku, ew_of):
    """ew_of(name) -> set de SKU base en ewheel.es o None. -> (A, C, sin_pagina)"""
    A, C, nopage = {}, {}, []
    for n in sorted(tags):
        E = ew_of(n)
        if E is None: nopage.append(n); continue
        a = sorted(tags[n] - E); c = sorted(s for s in E - tags[n] if s in bysku)
        if a: A[n] = a
        if c: C[n] = c
    return A, C, nopage


BASELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline_A.json")


def new_pairs(A, baseline):
    """Pares «modelo|sku» de A que no estaban en la línea base aceptada (comparamos la lista, no el número)."""
    return sorted(f"{m}|{s}" for m, v in A.items() for s in v if f"{m}|{s}" not in set(baseline))


def selftest():
    prods = [{"title": "Neumático", "product_type": "Neumático", "variants": [{"sku": "T1"}], "tags": ["modelo:Cecotec Bongo Serie S+"]},
             {"title": "Cargador", "product_type": "Cargador básico", "variants": [{"sku": "C1"}], "tags": ["modelo:Cecotec Bongo Serie S", "modelo:VIKETORY Arenox"]},
             {"title": "Disco", "product_type": "Disco", "variants": [{"sku": "D1"}], "tags": []}]
    tags, bysku = our_models(prods)
    ew = {"Cecotec Bongo Serie S": {"C1"}, "Cecotec Bongo Serie S+": {"T1", "D1"}, "VIKETORY Arenox": {"C1"}}
    A, C, nop = compare(tags, bysku, ew.get)
    assert A == {} and C == {"Cecotec Bongo Serie S+": ["D1"]} and nop == [], (A, C, nop)
    ew["Cecotec Bongo Serie S"] = set()                      # malo: afirmamos algo que ewheel.es no lista
    assert compare(tags, bysku, ew.get)[0] == {"Cecotec Bongo Serie S": ["C1"]}
    assert collisions(tags) == {} and collisions(["Kaabo Mantis 10", "Kaabo Mantis 10+"]) != {}
    assert collisions(["Xiaomi M365", "xiaomi m365"]) == {}
    bt = {"arenox": [{"handle": "arenox"}], "zero 9": [{"handle": "zero-11"}], "cecotec outsider e-volution 8,5 phoenix": [{"handle": "ph"}]}
    assert ew_pages("VIKETORY Arenox", bt, {}) == ["arenox"] and ew_pages("Zero 9", bt, {"zero-9": 1}) == ["zero-11"]
    assert ew_pages("Cecotec Outsider E-Volution 8", bt, {}) == ["ph"] and ew_pages("Xiaomi M365", bt, {"xiaomi-m365": 1}) == ["xiaomi-m365"]
    assert base("CMM087-IU") == "CMM087" and base("8643-86-FU") == "8643-86"
    base0 = ["M1|S1", "M1|S2"]
    assert new_pairs({"M1": ["S1", "S2"]}, base0) == []                      # bueno: igual que la línea base
    assert new_pairs({"M1": ["S1"]}, base0) == []                            # bueno: un par resuelto
    assert new_pairs({"M1": ["S1", "S3"]}, base0) == ["M1|S3"]               # malo: un par cambiado por otro, mismo número
    assert new_pairs({"M2": ["S1"]}, base0) == ["M2|S1"]                     # malo: mismo sku, otro modelo
    print("selftest OK")


def main():
    if "--selftest" in sys.argv: return selftest()
    out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "compat-out"
    cache = sys.argv[sys.argv.index("--cache") + 1] if "--cache" in sys.argv else None
    os.makedirs(out, exist_ok=True)
    def cached(name, fn):
        f = cache and os.path.join(cache, name + ".json")
        if f and os.path.exists(f): return json.load(open(f))
        v = fn()
        if f and v is not None: os.makedirs(cache, exist_ok=True); json.dump(v, open(f, "w"))
        return v
    slim = lambda rows, keys: rows and [{k: r.get(k) for k in keys} | {"variants": [{"sku": v.get("sku")} for v in r.get("variants", [])]} for r in rows]
    products = cached("mp-products", lambda: slim(paged(MP + "/products.json", "products"), ("title", "product_type", "tags", "handle")))
    ewc = cached("ew-collections", lambda: [{"handle": c["handle"], "title": c["title"]} for c in paged(EW + "/collections.json", "collections")])
    tags, bysku = our_models(products)
    bytitle, byhandle = collections.defaultdict(list), {c["handle"]: c for c in ewc}
    for c in ewc: bytitle[norm(c["title"])].append(c)
    def ew_of(name):
        hs = ew_pages(name, bytitle, byhandle)
        if not hs: return None
        E = set()
        for h in hs:
            def fetch():
                time.sleep(1.1)
                rows = paged(f"{EW}/collections/{h}/products.json", "products")
                return rows and [[v.get("sku") for v in r["variants"]] for r in rows]
            for skus in cached("ew-" + h, fetch) or []: E.update(base(s) for s in skus if s)
        return E
    try:
        A, C, nopage = compare(tags, bysku, ew_of)
    except Stop as e:
        print("STOP: dos fallos seguidos de red:", e); sys.exit(2)
    B = collisions(tags)
    mph = {c["handle"] for c in cached("mp-collections", lambda: [{"handle": c["handle"]} for c in paged(MP + "/collections.json", "collections")])}
    for n, h in HANDLE.items():   # el modelo con «+» tiene que vivir en su página propia, no en la del modelo sin «+»
        if n in tags and h not in mph: B.setdefault(slug(n), sorted(x for x in tags if slug(x) == slug(n)))
    typ = collections.Counter(bysku[s]["product_type"] for v in C.values() for s in v)
    L = [f"# Compatibilidad tienda vs ewheel.es", "",
         f"Modelos comparados: {len(tags) - len(nopage)} de {len(tags)}; productos con modelo: {len({s for v in tags.values() for s in v})}", "",
         f"## A. Afirmamos y ewheel.es no: {sum(map(len, A.values()))} pares en {len(A)} modelos (debe ser 0)"]
    for n, v in sorted(A.items(), key=lambda x: -len(x[1])):
        L.append(f"- P1 {n}: " + ", ".join(f"{s} «{bysku[s]['title'][:45]}»" for s in v[:12]) + (f" … +{len(v) - 12}" if len(v) > 12 else ""))
    L += ["", f"## B. Modelos distintos en una misma página: {len(B)} (debe ser 0)"] + [f"- P1 /collections/{h}: {' + '.join(v)}" for h, v in B.items()]
    L += ["", f"## Sin página en ewheel.es: {len(nopage)}"] + [f"- {n} ({len(tags[n])} productos)" for n in nopage]
    L += ["", f"## C. ewheel.es lista y nosotros no (vendemos la pieza): {sum(map(len, C.values()))} pares en {len(C)} modelos (info)",
          "Por tipo: " + ", ".join(f"{t} {n}" for t, n in typ.most_common(15))]
    open(os.path.join(out, "compat.md"), "w").write("\n".join(L) + "\n")
    json.dump({"A": A, "B": B, "C": C, "sin_pagina": nopage}, open(os.path.join(out, "compat.json"), "w"), ensure_ascii=False, indent=0)
    print("\n".join(L[:6 + len(A) + len(B) + 4]))
    base_a = json.load(open(BASELINE)) if os.path.exists(BASELINE) else []
    new = new_pairs(A, base_a)
    gone = sorted(set(base_a) - {f"{m}|{s}" for m, v in A.items() for s in v})
    print(f"A: {sum(map(len, A.values()))} pares, nuevos frente a la línea base: {len(new)}, resueltos: {len(gone)}")
    for x in new: print("NUEVO", x)
    for x in gone: print("RESUELTO (quitar de baseline_A.json)", x)
    sys.exit(1 if new or B else 0)


if __name__ == "__main__":
    main()

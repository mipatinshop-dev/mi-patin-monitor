#!/usr/bin/env python3
"""FAMILIAS + FALSOS AMIGOS (18.12, Alex: «Мокай: ни цвета, ни размера», DE «Kamera» / «Staffelei»). Read-only, plain HTTP, ≤1 req/s.
1. Families: products whose titles differ only by size / colour («Casco MOKAI Urban - Azul - Talla L» / «… Talla M») must let the
   buyer switch between them on the product page: the mp-family tiles (blocks/mp-family) or a variant picker with >1 value.
   Every expected family without that = error (one line per family, example handle).
2. False friends of eWheel's machine translations: words from falsos_amigos.json in product titles / descriptions per
   language (de «Kamera» for an inner tube = «Schlauch», «Staffelei» for a kickstand = «Ständer», en «Easel»…). Error per word.
Usage: [PREVIEW_THEME_ID=<id>] [LANGS=es,de,en] [FAM_SAMPLE=40] python3 familias.py OUTDIR
   FAM_SAMPLE=0 = every family (full gate / nightly). Product data are not theme files: the copy shows the same data as live.
"""
import collections, http.cookiejar, json, os, random, re, sys, time, urllib.parse, urllib.request

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
PV = os.environ.get("PREVIEW_THEME_ID", "").strip()
UA = "Mozilla/5.0 (compatible; mp-livecheck/1.1)"
ALL = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
LANGS = [x for x in (os.environ.get("LANGS") or ",".join(ALL)).split(",") if x]
SAMPLE = int(os.environ.get("FAM_SAMPLE", "40"))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else "livecheck-out"


# The preview (?preview_theme_id=) answers 302 + a cookie; without a cookie jar the redirect lands on the MAIN theme
# and every product page looked «no es la copia» (21.12: 40 blind lines, also on retry).
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def get(path, tries=4):
    url = BASE + urllib.parse.quote(path, safe="/:?&=%.-_~")   # handles with º etc.: urllib refuses non-ASCII URLs (false «HTTP 0»)
    if PV and ".json" not in path:
        url += ("&" if "?" in url else "?") + "preview_theme_id=" + PV
    for i in range(tries):
        try:
            r = OPENER.open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-ES"}), timeout=40)
            b = r.read().decode("utf-8", "replace")
            time.sleep(1)
            return 200, b
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                time.sleep(20 * (i + 1)); continue
            return e.code, ""
        except Exception:
            time.sleep(5)
    return 0, ""


def catalog(lang):
    pre = "" if lang == "es" else "/" + lang
    ps, page = [], 1
    while page < 40:
        st, b = get(f"{pre}/products.json?limit=250&page={page}")
        if st != 200:
            return None if not ps else ps
        got = json.loads(b).get("products", [])
        if not got:
            break
        ps += got; page += 1
    return ps


SIZE = r"(?:talla\s*)?(?:XXS|XS|S|M|L|XL|XXL|XXXL|2XL|3XL|S/M|M/L|L/XL|XS/S|\d{2}-\d{2}\s*cm|\d{2}\s*cm)"
COLOR = (r"negro|negra|blanco|blanca|gris|azul|rojo|roja|verde|amarillo|amarilla|naranja|rosa|morado|morada|lila|violeta|"
         r"plata|plateado|dorado|marr[oó]n|beige|turquesa|fucsia|camuflaje|mate|brillo|multicolor|transparente|"
         r"azul marino|verde oliva|gris oscuro|gris claro|negro mate|blanco mate")
SEG_DROP = re.compile(rf"^(?:{SIZE}|(?:{COLOR})(?:\s*(?:/|y|-)\s*(?:{COLOR}))*|talla .*)$", re.I)


def base_of(title):
    t = re.sub(r"\s+", " ", title).strip()
    segs = [s.strip() for s in re.split(r"\s[-–|]\s|,\s", t)]
    keep = [s for s in segs if not SEG_DROP.match(s)]
    b = " - ".join(keep)
    b = re.sub(rf"\s+(?:talla\s+)?(?:{SIZE})$", "", b, flags=re.I)
    b = re.sub(rf"\s+(?:{COLOR})$", "", b, flags=re.I)
    return b.lower().strip()


def selftest():
    """Local fake shop: preview param -> 302 + cookie; page shows the preview theme only with the cookie."""
    import threading, http.server
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if "preview_theme_id=77" in self.path:
                self.send_response(302); self.send_header("Set-Cookie", "preview=77; Path=/"); self.send_header("Location", "/products/x"); self.end_headers(); return
            tid = 77 if "preview=77" in (self.headers.get("Cookie") or "") else 1
            b = ('Shopify.theme = {"name":"t","id":%d}' % tid).encode()
            self.send_response(200); self.end_headers(); self.wfile.write(b)
    srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    global BASE, PV, OPENER
    BASE = f"http://127.0.0.1:{srv.server_port}"; PV = "77"
    st, html = get("/products/x")
    good = '"id":77' in html.replace(" ", "")
    OPENER = urllib.request.build_opener()          # bad example: no cookie jar -> must be blind
    st, html2 = get("/products/x")
    bad = '"id":77' in html2.replace(" ", "")
    ok = good and not bad
    print("FAMILIAS SELFTEST", "OK (con cookie ve la copia; sin cookie no)" if ok else f"FALLO good={good} bad={bad}")
    sys.exit(0 if ok else 1)


def main():
    if os.environ.get("FAM_SELFTEST"):
        selftest()
    os.makedirs(OUT, exist_ok=True)
    errs, notes = [], []
    es = catalog("es")
    if not es or len(es) < 500:
        print(f"## Familias\n- SCRIPT CIEGO: catálogo es con {len(es or [])} productos"); sys.exit(1)
    groups = collections.defaultdict(list)
    for p in es:
        groups[(base_of(p["title"]), p.get("product_type") or "")].append(p)
    fams = {k: v for k, v in groups.items() if len(v) > 1 and len({x["title"] for x in v}) > 1 and k[0]}
    keys = sorted(fams)
    if SAMPLE and len(keys) > SAMPLE:
        keys = random.Random(int(time.time() // 86400)).sample(keys, SAMPLE)   # same sample the whole day
    missing = 0
    for k in keys:
        v = fams[k]
        p = v[0]
        st, html = get(f"/products/{p['handle']}")
        if st != 200:
            errs.append(f"familia «{v[0]['title']}»: /products/{p['handle']} HTTP {st}"); continue
        if PV and f'"id":{PV}' not in html.replace(" ", ""):
            errs.append(f"SCRIPT CIEGO: /products/{p['handle']} no es la copia {PV}"); continue
        tiles = len(re.findall(r'class="[^"]*mp-fam__(?:o|opt|tile|v)\b', html)) or html.count("mp-fam")
        picker = re.search(r"<variant-picker|variant-picker__|<fieldset[^>]*variant", html) and any(len(x.get("variants", [])) > 1 for x in [p])
        if not tiles and not picker:   # ask once more before blaming the page (a busy Shopify answered a stripped page once on 18.12)
            time.sleep(5); st, html = get(f"/products/{p['handle']}")
            tiles = html.count("mp-fam__tile")
        if not tiles and not picker:
            missing += 1
            errs.append(f"sin elegir talla/color: «{p['title']}» y {len(v) - 1} más del mismo modelo ({', '.join(x['handle'] for x in v[:3])}): la ficha no deja cambiar a las otras tallas/colores")
    notes.append(f"familias esperadas por títulos: {len(fams)}, revisadas {len(keys)}, sin selector {missing}")
    # 2. false friends per language
    ff = json.load(open(os.path.join(HERE, "falsos_amigos.json")))
    for lang in [l for l in ALL if ff.get(l)]:   # false friends: always every language that has a list (cheap)
        words = ff.get(lang) or []
        if not words:
            continue
        ps = es if lang == "es" else catalog(lang)
        if ps is None:
            errs.append(f"[{lang}] SCRIPT CIEGO: no pude leer /{lang}/products.json"); continue
        for w in words:
            rx = re.compile(w["re"], re.I if w.get("i", True) else 0)
            hits = [p for p in ps if rx.search(p["title"] + " " + re.sub("<[^>]+>", " ", p.get("body_html") or ""))
                    and not (w.get("unless") and re.search(w["unless"], p["title"] + " " + (p.get("body_html") or ""), re.I))]
            if hits:
                errs.append(f"[{lang}] traducción mala «{w['bad']}» → debe ser «{w['good']}»: {len(hits)} productos (p. ej. /{lang}/products/{hits[0]['handle']})")
    md = [f"## Familias y traducciones de productos ({len(errs)})"] + [f"- {e}" for e in errs] + [f"## Avisos familias ({len(notes)})"] + [f"- {n}" for n in notes]
    open(os.path.join(OUT, "familias.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()

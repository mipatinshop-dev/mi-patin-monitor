#!/usr/bin/env python3
"""FAMILIAS + FALSOS AMIGOS (18.12, Alex: «Мокай: ни цвета, ни размера», DE «Kamera» / «Staffelei»). Read-only, plain HTTP, ≤1 req/s.
1. Families: products whose titles differ only by size / colour («Casco MOKAI Urban - Azul - Talla L» / «… Talla M») must let the
   buyer switch between them on the product page: the mp-family tiles (blocks/mp-family) or a variant picker with >1 value.
   Every expected family without that = error (one line per family, example handle).
2. False friends of eWheel's machine translations: words from falsos_amigos.json in product titles / descriptions per
   language (de «Kamera» for an inner tube = «Schlauch», «Staffelei» for a kickstand = «Ständer», en «Easel»…). Error per word.
3. Texts of the colour/size tiles (21.12): on every family page of familias_muestras.json the legend must fit its values
   («Característica» over colours, «Amperios» over «10 AWG», «Salida 10A» next to «2A», «0, 5mm», two-part legend over one-part
   labels = errors) and, on the smallest set of pages that shows every word, each language must show the translation of
   familias_palabras.json (copy of connector/fam_words.json) — a Spanish word left in another language = error. FAM_TEXTOS=0 skips it.
   `python3 familias.py --selftest` = offline proof (bad samples fail, good ones pass).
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
    if os.environ.get("FAM_TEXTOS", "1") == "1":
        textos(errs, notes, LANGS)
    md = [f"## Familias y traducciones de productos ({len(errs)})"] + [f"- {e}" for e in errs] + [f"## Avisos familias ({len(notes)})"] + [f"- {n}" for n in notes]
    open(os.path.join(OUT, "familias.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))
    sys.exit(1 if errs else 0)


# ---------- 3. texts of the tiles: legend fits its values, every word translated (21.12, Alex: «чтобы больше не возвращались») ----------
TR = json.load(open(os.path.join(HERE, "familias_palabras.json")))          # {spanish: {locale: text}} = connector/fam_words.json
LOC = {"pt": "pt-PT"}                                                        # URL prefix -> locale key of the table
NAMES = {"Doodle", "Blue and Flame", "Julet 3105", "Waterproof", "Pin"}
SIDES, POS = {"Derecha", "Izquierda"}, {"Delantera", "Trasera", "Delantero", "Trasero"}
COLORS_ES = {"Negro", "Blanco", "Azul", "Gris", "Rojo", "Verde", "Amarillo", "Naranja", "Rosa", "Morado", "Lila", "Violeta", "Plata",
             "Dorado", "Marrón", "Beige", "Turquesa", "Granate", "Camuflaje", "Transparente", "Tricolor", "Multicolor", "Grafiti",
             "Crema", "Verde racing", "Verde jade", "Gris grafito", "Beige arena", "Azul canyon", "Gris basalto", "Verde militar"}
SIZES_ES = {"XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"}
LEGEND_OK = {   # legend -> test every value of its column must pass
    "Color": lambda v: all(a in COLORS_ES for a in v.split("/")),
    "Talla": lambda v: v.upper() in SIZES_ES,
    "Lado": lambda v: all(a in SIDES for a in v.split(", ")),
    "Posición": lambda v: all(a in SIDES or a in POS for a in v.split(", ")),
    "Amperios": lambda v: re.fullmatch(r"\d+(?:[.,]\d+)?\s?A", v) is not None,
    "Voltaje": lambda v: re.fullmatch(r"\d+(?:[.,]\d+)?\s?V", v) is not None,
    "Voltaje nominal": lambda v: re.fullmatch(r"\d+(?:[.,]\d+)?\s?V", v) is not None,
    "Salida": lambda v: re.fullmatch(r"\d+(?:[.,]\d+)?\s?V", v) is not None,
    "Calibre": lambda v: re.fullmatch(r"\d+\s?AWG", v) is not None,
    "Válvula": lambda v: re.match(r"(?:VR|VC|PVR)\b", v) is not None,
}
KNOWN_TXT = set()   # «handle: finding» lines accepted on purpose (empty = nothing is accepted)


def needs(word):
    """Ordinary language (must be translated) vs numbers, units, codes, names. Same rule as connector/fam_words.py."""
    w = word.strip()
    if not w or w in NAMES:
        return False
    for t in w.split():
        if t in NAMES:
            continue
        t = re.sub(r"(?<=\d)x(?=\d)", "", t)
        t = re.sub(r"(?<=[\d°])(?:mm|cm|uds|m)$", "", t)
        if t in ("mm", "cm", "uds", "Ah"):
            continue
        if re.search(r"[a-záéíóúñü]{2,}", t):
            return True
    return False


def _txt(h):
    import html as H
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", h))).strip()


def tiles_of(html):
    """-> (legend parts [str], current value str, labels [str]) of the mp-fam block, or None when the page has no tiles."""
    m = re.search(r'class="mp-fam__legend">(.*?)</p>', html, re.S)
    if not m:
        return None
    leg = m.group(1)
    cur = re.search(r"<strong>(.*?)</strong>", leg, re.S)
    name = _txt(leg[:cur.start()] if cur else leg).rstrip(":").strip()
    labels = [_txt(x) for x in re.findall(r'class="mp-fam__lbl">(.*?)</span>', html, re.S)]
    return [x.strip() for x in DIM.split(name)], _txt(cur.group(1)) if cur else "", labels


DIM = re.compile(r" / | · ")   # between dimensions: « / » today, « · » once the theme shows «160mm · Gris/Rojo»
def atoms(label):
    """«160mm / Gris/Rojo» -> ['160mm', 'Gris', 'Rojo'] (the theme joins dimensions with « / », parts with «, », colours with «/»)."""
    return [a.strip() for d in DIM.split(label) for p in d.split(", ") for a in p.split("/")]


def es_findings(legend, cur, labels):
    """What is wrong with the Spanish texts of one family page."""
    out = []
    if not labels or any(not l for l in labels):
        out.append("plaquita sin texto")
    if len(set(labels)) != len(labels):
        out.append("dos plaquitas con el mismo texto: " + " | ".join(labels))
    if cur and cur not in labels:
        out.append(f"el valor actual «{cur}» no está entre las plaquitas")
    rows = [DIM.split(l) for l in labels]
    for l in labels:
        if re.search(r"\d,\s\d", l) or l.startswith("/") or l.endswith("/") or "  " in l:
            out.append(f"texto roto «{l}»")
    for l in labels:
        if re.match(r"(?:Longitud|Salida|Ancho|Medida|Capacidad|Talla|Color)\s+\S", l):
            out.append(f"la plaquita repite el nombre del grupo: «{l}»")
    if any(len(r) != len(legend) for r in rows):
        out.append(f"la leyenda «{' / '.join(legend)}» tiene {len(legend)} parte(s) y las plaquitas otro número: " + " | ".join(labels[:4]))
        return out
    for d, name in enumerate(legend):
        col = [r[d] for r in rows]
        if name == "Característica":
            out.append("leyenda genérica «Característica»: " + " | ".join(col[:6]))
        elif name in LEGEND_OK and not all(LEGEND_OK[name](v) for v in col):
            out.append(f"la leyenda «{name}» no cuadra con sus valores: " + " | ".join(col[:6]))
        elif name == "Tipo" and all(a in SIDES or a in POS for v in col for a in v.split(", ")):
            out.append("leyenda «Tipo» sobre lados/posiciones: " + " | ".join(col[:6]))
        if len(col) > 1 and len(set(col)) == 1 and len(legend) > 1:
            out.append(f"la parte «{name}» es igual en todas las plaquitas ({col[0]})")
    return out


def lang_findings(lang, legend_es, labels_es, legend_l, labels_l):
    """Spanish page against the same page in another language: every word translated as the table says, codes untouched."""
    out, key = [], LOC.get(lang, lang)
    pairs = list(zip(legend_es, legend_l)) if len(legend_es) == len(legend_l) else None
    if pairs is None:
        return [f"leyenda distinta: «{' / '.join(legend_es)}» → «{' / '.join(legend_l)}»"]
    if len(labels_es) != len(labels_l):
        return [f"{len(labels_es)} plaquitas en español y {len(labels_l)} en {lang}"]
    for a, b in zip(labels_es, labels_l):
        x, y = atoms(a), atoms(b)
        if len(x) != len(y):
            out.append(f"«{a}» → «{b}»: distinto número de partes"); continue
        pairs += list(zip(x, y))
    seen = set()
    for a, b in pairs:
        if (a, b) in seen:
            continue
        seen.add((a, b))
        want = (TR.get(a) or {}).get(key)
        if want:
            if b != want:
                out.append(f"«{a}» sale «{b}», debe ser «{want}»")
        elif needs(a):
            out.append(f"«{a}» no tiene traducción en la tabla (sale «{b}»)")
        elif b != a:
            out.append(f"«{a}» (código/medida) cambia a «{b}»")
    return out


def textos(errs, notes, langs):
    """Family pages listed in familias_muestras.json (one product per family, written from the connector's data): Spanish texts
    of every family + the other languages on the smallest set of pages that shows every word."""
    muestras = json.load(open(os.path.join(HERE, "familias_muestras.json")))
    if SAMPLE and len(muestras) > SAMPLE:
        muestras = random.Random(int(time.time() // 86400)).sample(muestras, SAMPLE)
    es_pages, dead = {}, 0
    for h in muestras:
        st, html = get(f"/products/{h}")
        t = tiles_of(html) if st == 200 else None
        if PV and st == 200 and f'"id":{PV}' not in html.replace(" ", ""):
            errs.append(f"SCRIPT CIEGO: /products/{h} no es la copia {PV}"); continue
        if not t:
            dead += 1; continue
        es_pages[h] = t
        for f in es_findings(*t):
            if f"{h}: {f}" not in KNOWN_TXT:
                errs.append(f"textos de familia /products/{h}: {f}")
    if not es_pages or dead > max(5, len(muestras) // 5):
        errs.append(f"SCRIPT CIEGO: {dead} de {len(muestras)} fichas de muestra ya no tienen plaquitas (regenerar familias_muestras.json)")
    elif dead:
        notes.append(f"{dead} fichas de muestra sin plaquitas (producto retirado o familia deshecha)")
    # smallest set of pages that shows every word (greedy cover)
    words = {h: set(t[0]) | {a for l in t[2] for a in atoms(l)} for h, t in es_pages.items()}
    todo, cover = set().union(*words.values()) if words else set(), []
    while todo:
        h = max(words, key=lambda k: len(words[k] & todo))
        if not words[h] & todo:
            break
        cover.append(h); todo -= words[h]
    if SAMPLE:   # sampled run (theme gate): the pages with most words; the nightly full run (FAM_SAMPLE=0) shows every word
        cover = cover[:int(os.environ.get("FAM_TXT_PAGES", "12"))]
    bad = collections.Counter()
    for lang in [l for l in langs if l != "es"]:
        for h in cover:
            st, html = get(f"/{lang}/products/{h}")
            t = tiles_of(html) if st == 200 else None
            if not t:
                errs.append(f"[{lang}] /{lang}/products/{h}: HTTP {st} o sin plaquitas (en español sí las tiene)"); continue
            for f in lang_findings(lang, es_pages[h][0], es_pages[h][2], t[0], t[2]):
                bad[(lang, f)] += 1
                if bad[(lang, f)] == 1:
                    errs.append(f"[{lang}] traducción de plaquitas: {f} (p. ej. /{lang}/products/{h})")
    notes.append(f"textos de familias: {len(es_pages)} fichas en español, {len(cover)} fichas × {len([l for l in langs if l != 'es'])} idiomas, palabras distintas {len(set().union(*words.values())) if words else 0}")


def selftest():
    ok = lambda c, m: (_ for _ in ()).throw(SystemExit("SELFTEST FALLA: " + m)) if not c else None
    page = lambda leg, cur, labs: f'<p class="mp-fam__legend">{leg}:\n <strong>{cur}</strong></p>' + "".join(f'<span class="mp-fam__lbl">{x}</span>' for x in labs)
    t = tiles_of(page("Medida / Color", "160mm / Gris/Rojo", ["140mm / Azul", "160mm / Gris/Rojo"]))
    ok(t == (["Medida", "Color"], "160mm / Gris/Rojo", ["140mm / Azul", "160mm / Gris/Rojo"]), "tiles_of")
    ok(tiles_of("<p>nada</p>") is None, "tiles_of vacío")
    ok(atoms("160mm · Gris/Rojo") == ["160mm", "Gris", "Rojo"] and not es_findings(["Medida", "Color"], "160mm · Gris/Rojo", ["140mm · Azul", "160mm · Gris/Rojo"]), "separador ·")
    ok(atoms("160mm / Gris/Rojo") == ["160mm", "Gris", "Rojo"] and atoms("Trasera, Derecha") == ["Trasera", "Derecha"], "atoms")
    bad = [(["Característica"], "Azul", ["Azul", "Dorado"]), (["Amperios"], "10 AWG", ["10 AWG", "12 AWG"]), (["Amperios"], "2A", ["2A", "Salida 10A"]),
           (["Amperios"], "50A", ["50A", "80"]), (["Tipo"], "Derecha", ["Derecha", "Izquierda"]), (["Color"], "Negro / L", ["Negro / L", "Azul / M"]),
           (["Conector", "Salida"], "GX16", ["GX16", "LP16"]), (["Medida"], "0, 5mm", ["0, 5mm", "1mm"]), (["Conector", "Salida"], "/ 53.6V", ["/ 53.6V", "Julet 3105 / 54.6V"]),
           (["Color"], "Negro", ["Negro", "Negro"]), (["Talla"], "M", ["M", "Azul"]), (["Conector", "Salida"], "GX16 / 42V", ["GX16 / 42V", "XLR / 42V"]),
           (["Color"], "Rojo", ["Negro", "Azul"]), (["Medida"], "Longitud 1,45 M", ["Longitud 1,45 M", "Longitud 1,8 M"])]
    for b in bad:
        ok(es_findings(*b), f"debía fallar: {b}")
    good = [(["Color"], "Negro/Rojo", ["Negro/Rojo", "Tricolor"]), (["Talla"], "S", ["S", "XL"]), (["Lado"], "Derecha", ["Derecha", "Izquierda"]),
            (["Posición"], "Trasera, Derecha", ["Delantera, Derecha", "Trasera, Derecha"]), (["Amperios"], "1A", ["1A", "10A"]),
            (["Calibre"], "10 AWG", ["10 AWG", "12 AWG"]), (["Tipo"], "Resina", ["Cerámica", "Resina"]), (["Medida", "Color"], "160mm / Gris/Rojo", ["140mm / Azul", "160mm / Gris/Rojo"]),
            (["Conector", "Salida"], "GX16 / 58.8V", ["GX16 / 58.8V", "LP16 / 58.1V"]), (["Orientación"], "Delantera", ["Delantera", "Trasera"])]
    for g in good:
        ok(not es_findings(*g), f"no debía fallar: {g} -> {es_findings(*g)}")
    ok(not lang_findings("de", ["Color"], ["Negro/Rojo", "Azul"], ["Farbe"], ["Schwarz/Rot", "Blau"]), "de bueno")
    ok(lang_findings("de", ["Color"], ["Negro/Rojo"], ["Farbe"], ["Schwarz/Rojo"]), "de palabra española")
    ok(lang_findings("de", ["Color"], ["Negro"], ["Color"], ["Schwarz"]), "de leyenda sin traducir")
    ok(lang_findings("pt", ["Color"], ["Negro"], ["Cor"], ["Negro"]), "pt usa pt-PT")
    ok(not lang_findings("pt", ["Color"], ["Negro"], ["Cor"], ["Preto"]), "pt bueno")
    ok(not lang_findings("ru", ["Conector"], ["GX16", "DC 5.5x2.1mm"], ["Разъём"], ["GX16", "DC 5.5x2.1mm"]), "códigos iguales")
    ok(lang_findings("ru", ["Conector"], ["GX16"], ["Разъём"], ["ГX16"]), "código cambiado")
    ok(lang_findings("fr", ["Tipo"], ["Reforzada", "Normal"], ["Type"], ["Reforzada", "Normal"]), "palabra fuera de la tabla")
    ok(lang_findings("fr", ["Color"], ["Negro", "Azul"], ["Couleur"], ["Noir"]), "faltan plaquitas")
    for w, t in TR.items():   # the table itself: 19 languages, no separator inside a translation
        for l in "ar bg cs de el en fr hr hu it nb nl pl pt-PT ro ru sv tr uk".split():
            ok((t.get(l) or "").strip(), f"tabla: falta {l} de «{w}»")
            ok(" / " not in t[l] and ", " not in t[l] and "/" not in t[l], f"tabla: separador dentro de «{t[l]}»")
    ok(needs("Posición") and needs("GTC 8mm magnético") and not needs("DC 5.5x2.1mm") and not needs("VC 90x90°") and not needs("T850"), "needs")
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    main()

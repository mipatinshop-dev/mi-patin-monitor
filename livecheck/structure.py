#!/usr/bin/env python3
"""Structure checks of tienda.mi-patin.es (package F, 17.12.2026). Scripts only, read-only.

Run after every publication together with check.py (same workflow).
Writes livecheck-out/structure.md + structure.json; exit 1 if errors.

1. «tagged» / «tipo:» never in <title> (model + type pages and new pages).
2. 30 random «model + type» pages /collections/<model>/tipo-<type> in all
   languages: HTTP 200, H1 contains the model name AND the localized type
   label (label = the chip text of that type on the model page of the same
   language), H1 is not just the model name, non-es H1 differs from es H1,
   at least one «add to cart» button.  <title>/meta description: warnings.
3. Words DGT / homologado / VMP / matrícula only when the shipping country
   is Spain (pages opened with other countries must not show them), and an
   ES-version scooter must show «DGT» when the country is Spain.
4. Header menu: same links in every language as in es, every link keeps the
   language prefix, every menu collection exists (200) and is not empty.
5. New pages (all languages): 200 + add-to-cart on cards; one available
   product of each: product page has the add-to-cart button.
   Planned pages that do not exist yet (404) are warnings «pendiente».
Env: STORE, SAMPLE (30), SEED (random), WORKERS (3).
"""
import json, os, random, re, sys, time, urllib.parse, urllib.request, http.cookiejar
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
UA = "Mozilla/5.0 (compatible; mp-livecheck/1.1)"
SAMPLE = int(os.environ.get("SAMPLE", "30"))
SEED = int(os.environ.get("SEED") or time.time())
WORKERS = int(os.environ.get("WORKERS", "2"))
BUDGET = int(os.environ.get("BUDGET", "2100"))  # seconds; GitHub job timeout is 40 min
LABEL_MODEL = "xiaomi-m365"  # model page with (almost) all type chips -> labels per language
NEW_COLLECTIONS = ["all", "patinetes-electricos", "bicicletas-electricas", "recambios-bicicleta-electrica", "estilo"]
WORDS = re.compile(r"(?i)(?<![\w-])(DGT|homologad[oa]s?|VMP|matr[ií]cula)(?![\w])")
DGT_PAGES = ["/", "/collections/patinetes-electricos", "/collections/all", "/collections/accesorios",
             "/products/patinete-niu-kqi-100p-es-gy", "/products/patinete-niu-kqi-100p-eu-gy",
             "/pages/envios", "/cart", "/search?q=casco"]
# shipping country -> languages to look at (es = Spanish speaker abroad)
DGT_COUNTRIES = {"FR": ["fr", "es"], "PT": ["pt"], "DE": ["de"], "IT": ["it"], "NL": ["nl"], "PL": ["pl"], "AT": ["en"]}

issues, warns = [], []

PREVIEW = os.environ.get("PREVIEW_THEME_ID", "").strip()
_THEME_BAD = []


def with_preview(url):
    """Open the unpublished theme copy: ?preview_theme_id=<id> on every HTML page (not .json / POST)."""
    if not PREVIEW or ".json" in url.split("?")[0]:
        return url
    return url + ("&" if "?" in url else "?") + "preview_theme_id=" + PREVIEW


def theme_ok(html, where):
    """Error if the page was rendered by another theme than PREVIEW_THEME_ID (script would check the wrong theme)."""
    if not PREVIEW or not html or "<html" not in html[:3000]:
        return
    m = re.search(r'Shopify\.theme = \{[^}]*"id":(\d+)', html)
    if not m and len(_THEME_BAD) < 3:
        _THEME_BAD.append(f"{where}: SCRIPT CIEGO: la página no declara Shopify.theme (no se sabe qué tema se comprobó)")
    if m and m.group(1) != PREVIEW and len(_THEME_BAD) < 3:
        _THEME_BAD.append(f"{where}: SCRIPT CIEGO: tema {m.group(1)} en vez de la copia {PREVIEW}")
T0 = time.time()
STATS = {"req": 0, "429": 0}


def log(msg):
    print(f"[{int(time.time() - T0):4d}s] {msg} · peticiones {STATS['req']}, 429: {STATS['429']}", flush=True)


def opener(lang_header="es"):
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    o.addheaders = [("User-Agent", UA), ("Accept-Language", lang_header)]
    return o


def get(o, path, data=None, tries=8):
    url = path if path.startswith("http") else BASE + path
    if data is None:
        url = with_preview(url)
    for i in range(tries):
        if time.time() - T0 > BUDGET:
            STATS["skipped"] = STATS.get("skipped", 0) + 1
            return -1, ""
        STATS["req"] += 1
        try:
            r = o.open(url, data=data, timeout=60)
            return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                STATS["429"] += 1
            if e.code in (429, 502, 503) and i < tries - 1:
                time.sleep(6 * (i + 1)); continue
            return e.code, ""
        except Exception as e:
            if i < tries - 1:
                time.sleep(4); continue
            return 0, str(e)
        finally:
            time.sleep(0.3)


def jget(path):
    st, body = get(opener(), path)
    try:
        return st, json.loads(body) if st == 200 else None
    except ValueError:
        return st, None


def clean(s):
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    for a, b in (("&amp;", "&"), ("&ndash;", "–"), ("&quot;", '"'), ("&#39;", "'"), ("&nbsp;", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def visible(html):
    html = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", " ", html)
    html = re.sub(r"(?is)<!--.*?-->", " ", html)
    return clean(html)


def title_of(html):
    m = re.search(r"(?s)<title>(.*?)</title>", html)
    return clean(m.group(1)) if m else ""


def h1s(html):
    return [clean(x) for x in re.findall(r"(?s)<h1\b[^>]*>(.*?)</h1>", html)]


def meta_desc(html):
    m = re.search(r'<meta name="description" content="([^"]*)"', html)
    return clean(m.group(1)) if m else ""


def n_add(html):
    return len(re.findall(r'name="add"', html))


def header_part(html):
    m = re.search(r"shopify-section-group-header-group", html)
    if not m:
        return ""
    end = html.find("<main", m.start())
    return html[m.start(): end if end > 0 else m.start() + 600000]


def locales():
    st, home = get(opener(), "/")
    if st != 200:
        print("home HTTP", st); sys.exit(2)
    alts = re.findall(r'<link rel="alternate" href="([^"]+)" hreflang="([^"]+)"', home) or \
        [(h, l) for l, h in re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', home)]
    locs = {}
    for h, l in alts:
        if l.lower() != "x-default":
            locs[l.lower()] = urllib.parse.urlparse(h).path.rstrip("/")
    locs.setdefault("es", "")
    if os.environ.get("LANGS"):  # gate FAST mode: only some languages
        keep = set(os.environ["LANGS"].split(",")) | {"es"}
        locs = {k: v for k, v in locs.items() if k in keep}
    return locs, home


def pmap(fn, items):
    with ThreadPoolExecutor(WORKERS) as ex:
        return list(ex.map(fn, items))


# ---------- 1+2: model + type pages ----------
def all_collections(prefix=""):
    out, page = [], 1
    while True:
        st, d = jget(f"{prefix}/collections.json?limit=250&page={page}")
        if not d or not d.get("collections"):
            break
        out += d["collections"]
        page += 1
    return out


def model_info(c):
    """(handle, title, tipos) if c is a model collection (products tagged modelo:<title>)."""
    st, d = jget(f"/collections/{c['handle']}/products.json?limit=250")
    if not d or not d.get("products"):
        return None
    tag = "modelo:" + c["title"]
    prods = d["products"]
    if sum(tag in p["tags"] for p in prods) < max(1, len(prods) // 2):
        return None
    tipos = sorted({t[5:] for p in prods for t in p["tags"] if t.startswith("tipo:")})
    return (c["handle"], c["title"], tipos) if tipos else None


def type_labels(prefix, model):
    st, html = get(opener(), f"{prefix}/collections/{model}")
    lab = {}
    for href, txt in re.findall(r'(?s)<a\b[^>]*href="[^"]*/collections/' + re.escape(model) + r'/tipo-([a-z0-9-]+)"[^>]*>(.*?)</a>', html):
        t = clean(txt)
        if t:
            lab.setdefault(href, t)
    hs = h1s(html)
    return lab, (hs[0] if hs else "")


COLS = {}


def check_model_types(locs):
    cols = all_collections()
    COLS.update({c["handle"]: c for c in cols})
    rnd = random.Random(SEED)
    cand = [c for c in cols if c["products_count"] > 0 and "-" in c["handle"]]
    rnd.shuffle(cand)
    picks = []
    for c in cand:
        if len(picks) >= SAMPLE:
            break
        mi = model_info(c)
        if mi:
            picks.append((mi[0], mi[1], rnd.choice(mi[2])))
    if len(picks) < SAMPLE:
        warns.append(f"solo {len(picks)} páginas modelo + tipo encontradas")
    # labels per language: from LABEL_MODEL, plus the picked model page when a type is missing
    log(f"muestra {len(picks)} modelos")
    labels = {loc: type_labels(p, LABEL_MODEL)[0] for loc, p in locs.items()}
    want = {m for m, _, _ in picks}
    names = {"es": {h: c["title"] for h, c in COLS.items() if h in want}}
    for loc, p in locs.items():
        if loc != "es":
            names[loc] = {c["handle"]: c["title"] for c in all_collections(p) if c["handle"] in want}
    log("etiquetas de tipos")
    if len(labels.get("es", {})) < 5:
        issues.append(f"SCRIPT CIEGO: solo {len(labels.get('es', {}))} chips de tipo en /collections/{LABEL_MODEL} (<5)")
    jobs = [(loc, p, m, t, tp) for (m, t, tp) in picks for loc, p in sorted(locs.items())]

    def one(job):
        loc, prefix, model, mtitle, tipo = job
        lab = labels[loc].get(tipo)
        mname = names.get(loc, {}).get(model) or mtitle
        if not lab:
            l2, h = type_labels(prefix, model)
            lab = l2.get(tipo)
        path = f"{prefix}/collections/{model}/tipo-{tipo}"
        st, html = get(opener(), path)
        theme_ok(html, path)
        cards = re.split(r"<product-card\b", html)[1:] if html else []
        avail = sum(1 for c in cards if "sold-out" not in c[:30000] and "Agotado" not in c[:30000])
        return (loc, path, model, mname, tipo, lab, st, html and title_of(html), html and h1s(html), html and meta_desc(html), html and n_add(html),
                len(cards), avail)

    res = pmap(one, jobs)
    es_h1 = {(r[2], r[4]): (r[8][0] if r[8] else "") for r in res if r[0] == "es"}
    bad_pages, errs, wrn = set(), {}, {}

    def err(kind, path, msg):
        errs.setdefault(kind, []).append(msg); bad_pages.add(path)

    for loc, path, model, mname, tipo, lab, st, title, hs, desc, adds, cards, avail in res:
        where = f"[{loc}] {path}"
        if st == -1:
            continue
        if st != 200:
            err("HTTP", path, f"{where}: HTTP {st}"); continue
        if re.search(r"(?i)\btagged\b|tipo:", title):
            err("tagged", path, f"{where}: <title> con «tagged»/«tipo:» → «{title[:120]}»")
        h = hs[0] if hs else ""
        if len(hs) != 1:
            err("nH1", path, f"{where}: {len(hs)} H1")
        hl = h.casefold()
        if not lab:
            wrn.setdefault("nolabel", []).append(f"{where}: sin etiqueta del tipo «{tipo}» en la página del modelo")
        elif lab.casefold() not in hl:
            err("tipo", path, f"{where}: H1 «{h}» sin el tipo «{lab}»")
        parts = [x for x in re.split(r"\s+y\s+", mname.casefold()) if x]
        vbase = re.split(r"\s+versi[oó]n\b", mname.casefold())[0].strip()  # «versión» is translated inside the model name on some languages (ru «версия», cs «verze»)
        if mname.casefold() not in hl and not (len(parts) > 1 and all(x in hl for x in parts)) and not (vbase != mname.casefold() and len(vbase) >= 6 and vbase in hl):
            err("modelo", path, f"{where}: H1 «{h}» sin el modelo «{mname}»")
        if hl == mname.casefold():
            err("solo", path, f"{where}: H1 = solo el modelo «{h}»")
        es_lab = labels["es"].get(tipo)
        if loc != "es" and h and hl != mname.casefold() and h == es_h1.get((model, tipo)) and lab and es_lab and lab != es_lab:
            err("es", path, f"{where}: H1 en español «{h}»")
        if lab and lab.casefold() not in title.casefold():
            wrn.setdefault("title", []).append(f"{where}: <title> sin el tipo «{lab}»")
        if not desc or mname.casefold() not in desc.casefold():
            wrn.setdefault("desc", []).append(f"{where}: meta description sin el modelo")
        if avail and not adds:
            err("add", path, f"{where}: {avail} productos disponibles y ningún botón «Añadir al carrito»")
        if not cards:
            err("vacia", path, f"{where}: página sin productos")
    for src, dst in ((errs, issues), (wrn, warns)):
        for kind, msgs in src.items():
            if len(msgs) > 5:
                dst.append(f"modelo+tipo «{kind}»: {len(msgs)} páginas, p. ej.: " + " | ".join(msgs[:3]))
            else:
                dst.extend(msgs)
    return picks, len(res), len(bad_pages)


# ---------- 3: DGT words only for Spain ----------
def set_country(o, cc, lang):
    body = urllib.parse.urlencode({"form_type": "localization", "utf8": "✓", "_method": "put",
                                   "country_code": cc, "language_code": lang, "return_to": "/"}).encode()
    get(o, "/localization", data=body)


NOHOM = []


def check_dgt(locs):
    if not COLS:
        COLS.update({c["handle"]: c for c in all_collections()})
    NOHOM[:] = sorted({c["title"] for h, c in COLS.items() if "homologad" in h}, key=len, reverse=True)
    jobs = [(cc, lang) for cc, ls in DGT_COUNTRIES.items() for lang in ls if lang in locs]

    def one(job):
        cc, lang = job
        o = opener(lang)
        set_country(o, cc, lang)
        out = []
        for p in DGT_PAGES:
            st, html = get(o, locs[lang] + p)
            if st != 200:
                out.append(("err", f"[país {cc} · {lang}] {locs[lang] + p}: HTTP {st}")); continue
            # model names are not claims: «SmartGyro Rockway (no homologado)» is a separate eWheel model with its own parts
            # (shop thread 17.12) -> ignore links to *-no-homologado collections and those model titles; body texts still count
            html = re.sub(r'(?s)<a\b[^>]*href="[^"]*no-homologad[^"]*"[^>]*>.*?</a>', ' ', html)
            txt = visible(html)
            # words in alt / title / aria-label are read by Google and screen readers too (Fable 17.12)
            body = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", " ", html)
            txt += " · " + " · ".join(clean(x) for x in re.findall(r'\b(?:alt|title|aria-label)="([^"]{3,200})"', body))
            for t in NOHOM:
                txt = txt.replace(t, " ")
            hits = {}
            for m in WORDS.finditer(txt):
                hits.setdefault(m.group(1), txt[max(0, m.start() - 60): m.end() + 40])
            for w, ctx in hits.items():
                inmenu = w in visible(header_part(html))
                out.append(("err", f"[país {cc} · {lang}] {locs[lang] + p}: «{w}»{' (menú)' if inmenu else ''} … {ctx} …"))
        return out

    n, menu = 0, []
    for res in pmap(one, jobs):
        for kind, msg in res:
            n += 1
            (menu if " (menú)" in msg else issues).append(msg)
    if len(menu) > 5:
        issues.append(f"palabras DGT/homologado/VMP/matrícula en el MENÚ fuera de España: {len(menu)} páginas, p. ej.: {menu[0]}")
    else:
        issues.extend(menu)
    # Spain must show the DGT certificate on an ES-version scooter
    o = opener("es")
    set_country(o, "ES", "es")
    st, html = get(o, "/products/patinete-niu-kqi-100p-es-gy")
    if st == 200 and "DGT" not in visible(html):
        issues.append("[país ES] /products/patinete-niu-kqi-100p-es-gy: falta «Certificado DGT»")
    return len(jobs) * len(DGT_PAGES), n


# ---------- 4: header menu ----------
def menu_links(html, prefix):
    hp = header_part(html)
    out = set()
    for h in re.findall(r'href="(/[^/"#][^"#]*|/)"', hp):
        h = h.split("?")[0]
        if h.startswith(("/cdn", "/cart", "/account", "/search", "/localization", "/checkout", "/services")):
            continue
        out.add(h)
    return out


def check_menu(locs, home_es):
    es = menu_links(home_es, "")
    if len(es) < 10:
        issues.append(f"SCRIPT CIEGO: menú de cabecera con {len(es)} enlaces (<10): ¿cambió el marcado del menú?")
        if not es:
            return 0, 0

    def one(item):
        loc, prefix = item
        st, html = get(opener(loc), prefix + "/")
        return loc, prefix, st, (menu_links(html, prefix) if st == 200 else set())

    for loc, prefix, st, links in pmap(one, sorted((l, p) for l, p in locs.items() if l != "es")):
        if st != 200:
            issues.append(f"[{loc}] menú: home HTTP {st}"); continue
        noprefix = sorted(h for h in links if prefix and not (h == prefix or h.startswith(prefix + "/")) and not h.startswith("/policies/"))
        if noprefix:
            issues.append(f"[{loc}] menú: {len(noprefix)} enlaces sin el prefijo {prefix} (cambian de idioma): {', '.join(noprefix[:5])}")
        stripped = {h[len(prefix):] or "/" if prefix and h.startswith(prefix) else h for h in links}
        # los enlaces del menú van con el handle del idioma (menu_301 comprueba que resuelven): aquí solo el número
        if len([h for h in stripped if h.startswith("/collections/")]) == len([h for h in es if h.startswith("/collections/")]) and {h for h in stripped if not h.startswith("/collections/")} - es <= {"/account"}:
            missing, extra = [], []
        else:
            missing = sorted(es - stripped)
            extra = sorted(stripped - es)
        if missing:
            issues.append(f"[{loc}] menú: faltan {len(missing)} enlaces que hay en es: {', '.join(missing[:5])}")
        if extra:
            warns.append(f"[{loc}] menú: {len(extra)} enlaces que no hay en es: {', '.join(extra[:5])}")
    colls = sorted({h.split("/collections/")[1].split("/")[0] for h in es if h.startswith("/collections/")})
    others = sorted(h for h in es if not h.startswith("/collections/"))

    def chk(h):
        if h.startswith("coll:"):
            c = COLS.get(h[5:])
            if h[5:] == "all":
                return None
            if not c:
                return f"menú: /collections/{h[5:]} no existe (no está en collections.json)"
            return None if c.get("products_count") else f"menú: /collections/{h[5:]} vacía (0 productos)"
        st, _ = get(opener(), h)
        if st == 429:
            warns.append(f"menú: {h} HTTP 429 (límite de Shopify, no comprobado)"); return None
        return None if st == 200 else f"menú: {h} HTTP {st}"

    for r in pmap(chk, ["coll:" + c for c in colls] + others):
        if r:
            issues.append(r)
    return len(es), len(colls)


# ---------- 5: new pages + add to cart ----------
def check_new_pages(locs):
    exist = []
    for c in NEW_COLLECTIONS:
        st, _ = jget(f"/collections/{c}.json")
        if st == 404:
            warns.append(f"pendiente: /collections/{c} aún no existe"); continue
        st, d = jget(f"/collections/{c}/products.json?limit=250")
        if st == 404:
            warns.append(f"pendiente: /collections/{c} aún no existe"); continue
        if st != 200 or not d:
            issues.append(f"/collections/{c}/products.json HTTP {st}"); continue
        prods = d.get("products") or []
        if not prods:
            issues.append(f"/collections/{c}: 0 productos"); continue
        avail = next((p["handle"] for p in prods if any(v.get("available") for v in p["variants"])), None)
        exist.append((c, avail))
    jobs = [(loc, p, c, a) for c, a in exist for loc, p in sorted(locs.items())]

    def one(job):
        loc, prefix, c, avail = job
        out = []
        st, html = get(opener(loc), f"{prefix}/collections/{c}")
        where = f"[{loc}] {prefix}/collections/{c}"
        if st != 200:
            out.append(f"{where}: HTTP {st}")
        else:
            if re.search(r"(?i)\btagged\b", title_of(html)):
                out.append(f"{where}: <title> con «tagged»")
            if re.search(r"<product-card\b", html) and not n_add(html):
                out.append(f"{where}: tarjetas sin botón «Añadir al carrito»")
            if len(h1s(html)) != 1:
                out.append(f"{where}: {len(h1s(html))} H1")
        if avail and loc in ("es", "en", "fr", "de", "ru"):
            st, html = get(opener(loc), f"{prefix}/products/{avail}")
            if st != 200:
                out.append(f"[{loc}] {prefix}/products/{avail}: HTTP {st}")
            elif not n_add(html):
                out.append(f"[{loc}] {prefix}/products/{avail}: producto disponible sin botón «Añadir al carrito»")
        return out

    for r in pmap(one, jobs):
        issues.extend(r)
    return [c for c, _ in exist], len(jobs)


def main():
    t0 = time.time()
    locs, home = locales()
    log(f"idiomas {len(locs)}")
    picks, n_mt, bad_mt = check_model_types(locs)
    log("modelo+tipo hecho")
    n_dgt, hits = check_dgt(locs)
    log("DGT hecho")
    n_menu, n_mcol = check_menu(locs, home)
    log("menú hecho")
    news, n_new = check_new_pages(locs)
    log("páginas nuevas hecho")
    issues[:] = [i for i in issues if "HTTP -1" not in i]
    issues.extend(_THEME_BAD)
    if STATS.get("skipped"):
        issues.insert(0, f"TIEMPO AGOTADO ({BUDGET} s): {STATS['skipped']} peticiones sin hacer, informe INCOMPLETO (repetir)")
    os.makedirs("livecheck-out", exist_ok=True)
    rep = [f"# Structure check{' COPIA ' + PREVIEW if PREVIEW else ''} {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} (seed {SEED}, {int(time.time() - t0)} s)",
           f"Idiomas: {len(locs)} · modelo+tipo: {len(picks)} × {len(locs)} = {n_mt} páginas ({bad_mt} con error) · "
           f"DGT fuera de ES: {n_dgt} páginas · menú: {n_menu} enlaces, {n_mcol} colecciones · páginas nuevas: {', '.join(news) or '-'} ({n_new})",
           "Muestra: " + ", ".join(f"{m}/tipo-{t}" for m, _, t in picks),
           f"## Errores ({len(issues)})"] + [f"- {i}" for i in issues] + [f"## Avisos ({len(warns)})"] + [f"- {w}" for w in warns]
    open("livecheck-out/structure.md", "w").write("\n".join(rep) + "\n")
    json.dump({"seed": SEED, "issues": issues, "warnings": warns, "sample": picks}, open("livecheck-out/structure.json", "w"), ensure_ascii=False, indent=1)
    print("\n".join(rep[:3] + [rep[3]] + rep[4:4 + 300]))
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()

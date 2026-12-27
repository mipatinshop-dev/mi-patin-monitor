#!/usr/bin/env python3
"""SEO tags + Spanish texts on other languages (gate step, 17.12.2026). Read-only, scripts only.

Pages × all languages (from hreflang of the home page), on the theme COPY when PREVIEW_THEME_ID is set:
  errors: <title> empty or with «tagged»; meta description missing on home/collection/product; canonical missing,
          pointing to another language or containing preview_theme_id; hreflang set incomplete (every language +
          x-default) or without the page itself; JSON-LD that does not parse; product without Product+Offer(price,
          availability); collection / product without BreadcrumbList (warning until package C1 adds it); not 1 H1.
  notes:  product names in Spanish on other languages (product translations = data, not theme: listed, not blocking).
Writes OUTDIR/seo.md; exit 1 on errors.  usage: [PREVIEW_THEME_ID=<id>] [LANGS=es,en] python3 seo.py [OUTDIR]
"""
import json, os, re, sys, time, urllib.parse, urllib.request, http.cookiejar

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
PV = os.environ.get("PREVIEW_THEME_ID", "").strip()
OUT = sys.argv[1] if len(sys.argv) > 1 else "livecheck-out"
PAGES = {"home": "/", "coleccion": "/collections/cargadores", "hub": "/collections/frenos", "modelo": "/collections/xiaomi-m365",
         "modelo_tipo": "/collections/xiaomi-m365/tipo-ruedas", "producto": "/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi",
         "articulo": "/blogs/blog/casco-luces-chaleco-patinete-electrico", "pagina": "/pages/envios"}
NEED_DESC = {"home", "coleccion", "hub", "producto", "articulo"}
# Spanish words that do not exist in the other languages (pt shares «para», «de», so pt uses its own short list)
ES_WORDS = re.compile(r"(?i)\b(para|con|delantero|trasero|rueda|ruedas|cargador|freno|frenos|tambores|neumático|cámara|patinete|manillar|guardabarros|batería|pastillas)\b")
IT_WORDS = re.compile(r"(?i)\b(para|delantero|trasero|rueda|ruedas|cargador|frenos|tambores|neumático|cámara|patinete|manillar|guardabarros|batería|pastillas)\b")  # «con» y «freno» también son italiano
PT_WORDS = re.compile(r"(?i)\b(rueda|ruedas|cargador|freno|frenos|tambores|neumático|patinete|pastillas)\b")
errors, warns, notes = [], [], []


PAUSE = float(os.environ.get("SEO_PAUSE", "1.05"))      # 21.12: was 0.3 s -> bursts -> HTTP 429 -> on GitHub the script never ended
MAX_SEC = int(os.environ.get("SEO_MAX_SEC", "900"))     # own time budget: the rest is reported as INCOMPLETO, the report is still written
T0 = time.time(); _last = [0.0]


def over_budget():
    return time.time() - T0 > MAX_SEC


def get(path, tries=6):
    url = path if path.startswith("http") else BASE + path
    w = PAUSE - (time.time() - _last[0])
    if w > 0: time.sleep(w)
    _last[0] = time.time()
    if PV:
        url += ("&" if "?" in url else "?") + "preview_theme_id=" + PV
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    o.addheaders = [("User-Agent", "Mozilla/5.0 (compatible; mp-livecheck/1.1)")]
    for i in range(tries):
        try:
            r = o.open(url, timeout=60)
            return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503) and i < tries - 1 and not over_budget():
                time.sleep(6 * (i + 1)); continue
            return e.code, ""
        except Exception as e:
            if i < tries - 1:
                time.sleep(4); continue
            return 0, str(e)
        finally:
            time.sleep(0.3)


def clean(s):
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    for a, b in (("&amp;", "&"), ("&ndash;", "–"), ("&quot;", '"'), ("&#39;", "'"), ("&nbsp;", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def ld_types(obj, out):
    if isinstance(obj, list):
        for x in obj:
            ld_types(x, out)
    elif isinstance(obj, dict):
        t = obj.get("@type")
        if t:
            out.append((t if isinstance(t, str) else ",".join(t), obj))
        for k in ("@graph", "mainEntity", "itemListElement"):
            if k in obj:
                ld_types(obj[k], out)


def main():
    st, home = get("/")
    alts = re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', home) or \
        [(l, h) for h, l in re.findall(r'<link rel="alternate" href="([^"]+)" hreflang="([^"]+)"', home)]
    locs = {l.lower(): urllib.parse.urlparse(h).path.rstrip("/") for l, h in alts if l.lower() != "x-default"}
    locs.setdefault("es", "")
    if os.environ.get("LANGS"):
        keep = set(os.environ["LANGS"].split(","))
        locs = {k: v for k, v in locs.items() if k in keep}
    if len(locs) < 2 and not os.environ.get("LANGS"):
        errors.append(f"SCRIPT CIEGO: solo {len(locs)} idiomas en hreflang de la portada")
    all_langs = {l.lower() for l, _ in alts}
    need = int(os.environ.get("EXPECT_LANGS", "17"))  # project rule: 17 languages since 25.12 (ar tr nb unpublished); the home page itself may be the broken one
    if len(all_langs - {"x-default"}) < need:
        errors.append(f"[es] /: hreflang con {len(all_langs - {'x-default'})} idiomas, deben ser {need}")
    if "x-default" not in all_langs:
        errors.append("[es] /: hreflang sin x-default")
    todo = len(locs) * len(PAGES); done = 0
    for loc, pre in sorted(locs.items()):
        if any(e.startswith("TIEMPO AGOTADO") for e in errors): break
        for name, p in PAGES.items():
            path = pre + (p if p != "/" or not pre else "")
            where = f"[{loc}] {path}"
            if over_budget():
                errors.append(f"TIEMPO AGOTADO ({MAX_SEC} s): {todo - done} de {todo} páginas sin comprobar, informe INCOMPLETO (repetir)"); break
            done += 1
            st, html = get(path)
            if st != 200:
                errors.append(f"{where}: HTTP {st}"); continue
            if PV:
                m = re.search(r'Shopify\.theme = \{[^}]*"id":(\d+)', html)
                if not m:
                    errors.append(f"{where}: SCRIPT CIEGO: la página no declara Shopify.theme")
                if m and m.group(1) != PV:
                    errors.append(f"{where}: SCRIPT CIEGO: tema {m.group(1)} en vez de la copia {PV}")
            head = html[: html.find("</head>")] if "</head>" in html else html[:200000]
            t = re.search(r"(?s)<title>(.*?)</title>", head)
            title = clean(t.group(1)) if t else ""
            if not title:
                errors.append(f"{where}: sin <title>")
            elif re.search(r"(?i)\btagged\b", title):
                errors.append(f"{where}: <title> con «tagged»")
            d = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', head)
            if name in NEED_DESC and not (d and d.group(1).strip()):
                errors.append(f"{where}: sin meta description")
            elif name not in NEED_DESC and not (d and d.group(1).strip()):
                warns.append(f"{where}: sin meta description")
            c = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', head)
            if not c:
                errors.append(f"{where}: sin canonical")
            else:
                cu = c.group(1)
                if "preview_theme_id" in cu:
                    errors.append(f"{where}: canonical con preview_theme_id")
                cp = urllib.parse.urlparse(cu).path
                # article handles are translated (/de/blogs/blog/<es handle> -> canonical with the German handle): same blog is enough
                # 21.12: since 18.12 product and collection handles are translated too (/en/collections/cargadores ->
                # canonical /en/collections/chargers): every gate since then listed 3 false errors per language. Same kind
                # of page in the same language is enough here; redirects and canonicals of translated handles are
                # checked one by one in handles_gate.py.
                kind = next((k for k in ("/blogs/blog/", "/collections/", "/products/") if p.startswith(k)), None)
                same = cp.rstrip("/") == path.rstrip("/") or bool(pre and kind and cp.startswith(pre + kind))
                if not same:
                    errors.append(f"{where}: canonical a otra página {cp}")
                if pre and not (cp == pre or cp.startswith(pre + "/")):
                    errors.append(f"{where}: canonical a otro idioma {cp}")
                if not pre and re.match(r"^/[a-z]{2}(-[a-z]{2})?(/|$)", cp) and cp.split("/")[1] in all_langs:
                    errors.append(f"{where}: canonical a otro idioma {cp}")
            rb = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', head)
            if rb and "noindex" in rb.group(1).lower():
                errors.append(f"{where}: <meta robots> «{rb.group(1)}» en una página que debe indexarse")
            hl = {l.lower(): h for l, h in (re.findall(r'<link\s+rel="alternate"\s+hreflang="([^"]+)"\s+href="([^"]+)"', head) or
                                            [(l, h) for h, l in re.findall(r'<link\s+rel="alternate"\s+href="([^"]+)"\s+hreflang="([^"]+)"', head)])}
            miss = sorted(all_langs - set(hl))
            if miss:
                errors.append(f"{where}: hreflang sin {', '.join(miss[:6])}")
            types = []
            for blk in re.findall(r'(?s)<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html):
                try:
                    ld_types(json.loads(blk), types)
                except ValueError as e:
                    errors.append(f"{where}: JSON-LD no válido ({str(e)[:60]})")
            names = [t for t, _ in types]
            if name == "producto":
                prod = [o for t, o in types if "Product" in t]
                if not prod:
                    errors.append(f"{where}: sin JSON-LD Product")
                else:
                    offers = prod[0].get("offers")
                    offers = offers[0] if isinstance(offers, list) and offers else offers
                    if not isinstance(offers, dict) or not (offers.get("price") or offers.get("lowPrice")) or not offers.get("availability"):
                        errors.append(f"{where}: Product sin offers.price/availability")
            if name in ("producto", "coleccion", "hub", "modelo", "modelo_tipo") and not any("BreadcrumbList" in t for t in names):
                warns.append(f"{where}: sin BreadcrumbList")
            h1 = re.findall(r"(?s)<h1\b[^>]*>(.*?)</h1>", html)
            if len(h1) != 1:
                errors.append(f"{where}: {len(h1)} H1")
            if loc not in ("es",) and name in ("coleccion", "hub", "modelo_tipo"):
                rx = PT_WORDS if loc == "pt" else IT_WORDS if loc == "it" else ES_WORDS
                tt = [clean(x) for x in re.findall(r'(?s)<a[^>]+href="[^"]*/products/[^"]*"[^>]*>(.*?)</a>', html)]
                es_t = sorted({x for x in tt if x and rx.search(x)})
                if es_t:
                    notes.append(f"{where}: {len(es_t)} nombres de producto en español, p. ej. «{es_t[0][:60]}»")
    os.makedirs(OUT, exist_ok=True)
    md = [f"## SEO y textos{' copia ' + PV if PV else ''} ({len(errors)})"] + [f"- {e}" for e in errors] + \
         [f"### Avisos SEO ({len(warns)})"] + [f"- {w}" for w in warns[:80]] + \
         [f"### Nombres en español en otros idiomas ({len(notes)})"] + [f"- {n}" for n in notes[:80]]
    open(os.path.join(OUT, "seo.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

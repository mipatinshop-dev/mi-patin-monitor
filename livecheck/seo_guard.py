#!/usr/bin/env python3
"""SEO GUARD (17.12.2026, Alex: «чтобы никто не затёр то, что сделано по SEO»). Read-only, ~1 request/s.

Protects EVERY SEO element of tienda.mi-patin.es against being lost or overwritten by a theme copy, a new home page,
a staging theme built from an old base, or data jobs.  Two layers:

  1. COPY vs LIVE (gate, PREVIEW_THEME_ID=<id>): the same page is loaded from the live theme and from the copy at the
     same moment (same data, so every difference comes from the theme).  For each page type × language it compares
     title, meta description, robots, canonical, hreflang set, <html lang>, H1, Open Graph / Twitter tags, every JSON-LD
     type and its fields, breadcrumb names, verification metas, internal links to «tipo + modelo» pages, robots.txt.
       - something live HAS and the copy LOST (tag, JSON-LD type or field, hreflang language, link block) = problem;
       - a TEXT that changed (title, description, H1…) = problem unless the change is listed in seo_aprobado.json
         (who, why, which item of acciones.md): SEO texts change only on purpose;
       - anything the copy ADDS = note (improvements pass).
  2. INVARIANTS (copy and live): Google / Bing verification metas with the pinned values, robots.txt keeps the sitemap
     and does not block the catalogue, pages that must be indexed carry no noindex, pages closed by the standard keep
     noindex, canonical = own URL, 20 languages + x-default, exactly one H1, valid JSON-LD with the required types.

usage:  [PREVIEW_THEME_ID=<id>] python3 -I seo_guard.py OUTDIR [--langs es,en] [--types home,hub] [--aprobado FILE]
        python3 -I seo_guard.py --selftest          (offline: every rule must fire on a bad sample, pass on a good one)
Output: OUTDIR/seo_guard.md with «## Guardia SEO» (problems), «### Cambios aprobados», «### Mejoras» (notes),
        OUTDIR/seo_guard.json (fingerprints: live run = snapshot of the SEO state).  Exit 1 on problems.
Standard: mi-patin/indexacion/seo-referencia-2026-12-17/etalon-seo.md.  No personal data in this file (public repo).
"""
import html, http.cookiejar, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
PV = (os.environ.get("PREVIEW_THEME_ID") or os.environ.get("PREVIEW") or "").strip()
LANGS = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
HERE = os.path.dirname(os.path.abspath(__file__))
# page type -> Spanish path.  Other languages are reached through the hreflang links of the Spanish LIVE page.
PAGES = {
    "home": "/",
    "hub": "/collections/frenos",
    "hub2": "/collections/cargadores",
    "sub": "/collections/frenos/sub-disco",
    "marca": "/collections/xiaomi",
    "modelo": "/collections/xiaomi-m365",
    "modelo_tipo": "/collections/xiaomi-m365/tipo-frenos",
    "modelo_tipo_p2": "/collections/xiaomi-m365/tipo-frenos?page=2",
    "producto": "/products/pinza-de-freno-rs001-a04-semihidraulica-l-70mm-negra-xtech",
    "producto2": "/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi",
    "patinete": "/products/patinete-niu-kqi-100p-es-gy",
    "bici": "/products/terram-2-0-mtb-verde-sierra-negro",
    "col_patinetes": "/collections/patinetes-electricos",
    "col_bicis": "/collections/bicicletas-electricas",
    "blog": "/blogs/blog",
    "articulo": "/blogs/blog/como-elegir-bateria-recambio-patinete-electrico",
    "pagina": "/pages/envios",
    "contacto": "/pages/contact",
    "colecciones": "/collections",
    "buscar": "/search?q=freno",
    "todo": "/collections/all",
    "politica": "/policies/refund-policy",
}
# closed by the standard (etalon 0.2): noindex is REQUIRED here once it is live, and never an error
NOINDEX_OK = {"buscar", "todo", "politica"}
# JSON-LD every page of the type must carry (only what is live on 17.12; the guard itself protects whatever is added later)
REQUIRED_LD = {"producto": {"Product"}, "producto2": {"Product"}, "patinete": {"Product"}, "bici": {"Product"}, "articulo": {"Article|BlogPosting"}}
# verification metas: public values printed in the page <head>; losing one drops the shop out of Search Console / Bing
PINS_FILE = os.path.join(HERE, "seo_guard_pins.json")
TEXT_FIELDS = ("title", "description", "h1", "og:title", "og:description", "twitter:title", "twitter:description", "migas")
OG = ("og:title", "og:description", "og:type", "og:url", "og:image", "og:image:alt", "og:site_name", "og:locale", "twitter:card", "twitter:title", "twitter:description", "twitter:image")
last = [0.0]


def opener():
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    o.addheaders = [("User-Agent", "Mozilla/5.0 (compatible; MiPatinSeoGuard/1.0)")]
    return o


def get(op, url, preview=False):
    if preview:
        url += ("&" if "?" in url else "?") + "preview_theme_id=" + PV
    for i in range(6):
        w = 1.05 - (time.time() - last[0])
        if w > 0:
            time.sleep(w)
        last[0] = time.time()
        try:
            r = op.open(url, timeout=60)
            return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503):
                time.sleep(8 * (i + 1)); continue
            return e.code, ""
        except Exception:
            time.sleep(5 * (i + 1))
    return 0, ""


def un(s):
    return html.unescape(re.sub(r"\s+", " ", s or "")).strip()


ATTR = re.compile(r"""([\w:.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""")


def tags(name, s):
    """Every <name ...> tag; quotes may be single, double or absent, and a quoted value may contain «>»."""
    return re.findall(r"""<%s\b(?:[^>"']|"[^"]*"|'[^']*')*>""" % name, s, re.I)


def attrs(tag):
    return {m[0].lower(): html.unescape(m[1] or m[2] or m[3]) for m in ATTR.findall(tag)}


def pct_norm(u):
    """%D8 and %d8 are the same URL (Shopify writes canonicals in lower-case hex): compare with upper-case hex."""
    return re.sub(r"%[0-9a-fA-F]{2}", lambda m: m.group(0).upper(), u)


def strip_pv(u):
    u = re.sub(r"([?&])preview_theme_id=\d+&?", r"\1", u or "")
    return re.sub(r"[?&]$", "", u)


STABLE = {"name", "url", "priceCurrency", "itemCondition", "inLanguage", "target", "urlTemplate", "item", "returnPolicyCategory",
          "applicableCountry", "addressCountry", "headline", "logo", "sameAs", "email", "query-input", "position"}


def walk_ld(d, out):
    """Every typed node anywhere in a JSON-LD block (lists, @graph in any wrapping, mainEntity, nested Offer…)."""
    if isinstance(d, list):
        for x in d:
            walk_ld(x, out)
    elif isinstance(d, dict):
        if "@type" in d:
            out.append(d)
        for v in d.values():
            if isinstance(v, (dict, list)):
                walk_ld(v, out)


def keypaths(d, pre="", out=None, vals=None, depth=0):
    """Paths 'field.sub' of a JSON-LD node + 'path=value' for stable fields (names, URLs, currency, nested types).
    Prices, stock and dates move with the data, so their values are ignored; the structure must not change."""
    out = set() if out is None else out
    vals = set() if vals is None else vals
    if isinstance(d, list):
        for x in d[:60]:
            keypaths(x, pre, out, vals, depth)
    elif isinstance(d, dict) and depth < 7:
        for k, v in d.items():
            if k == "@type" and pre:
                vals.add("%s.@type=%s" % (pre, v))
            if k.startswith("@") or v in (None, "", [], {}):
                continue
            p = pre + "." + k if pre else k
            out.add(p)
            if k in STABLE and isinstance(v, (str, int, float)):
                vals.add("%s=%s" % (p, strip_pv(un(str(v)))[:200]))
            keypaths(v, p, out, vals, depth + 1)
    return out, vals


def fingerprint(s):
    """Everything a search engine reads from the page, as a flat dict."""
    f = {}
    nos = re.sub(r"(?is)<script\b.*?</script>", "", s)   # «</head>» inside an inline script must not cut the head
    head = nos.split("</head>")[0] if "</head>" in nos else nos
    titles = re.findall(r"<title[^>]*>(.*?)</title>", re.sub(r"(?is)<svg\b.*?</svg>", "", head), re.S | re.I)
    f["title"] = un(titles[0]) if titles else ""
    f["title_n"] = len(titles)
    metas, links = {}, []
    for tag in tags("meta", head):
        a = attrs(tag)
        k = a.get("name") or a.get("property")
        if k:
            metas.setdefault(k.lower(), []).append(un(a.get("content", "")))
    for tag in tags("link", head):
        a = attrs(tag)
        a["rel"] = " ".join(sorted(a.get("rel", "").lower().split()))
        links.append(a)
    one = lambda k: (metas.get(k) or [""])[0]
    f["description"] = one("description")
    f["description_n"] = len(metas.get("description", []))
    rob = set()
    for tag in tags("meta", nos):   # anywhere in the document: Google also obeys a robots meta placed in <body>
        a = attrs(tag)
        if (a.get("name") or "").lower() in ("robots", "googlebot", "bingbot"):
            metas.setdefault("_robots", []).append(a.get("content", ""))
    for k in ("_robots",):
        for v in metas.get(k, []):
            rob |= {x.strip().lower() for x in v.split(",") if x.strip()}
    if "none" in rob:
        rob |= {"noindex", "nofollow"}
    f["robots"] = ", ".join(sorted(rob - {"index", "follow", "all", "none"}))
    can = [strip_pv(l.get("href", "")) for l in links if "canonical" in l["rel"].split()]
    f["canonical"] = can[0] if can else ""
    f["canonical_n"] = len(can)
    f["hreflang"] = {l["hreflang"].lower(): strip_pv(l.get("href", "")) for l in links if "alternate" in l["rel"].split() and l.get("hreflang")}
    ht = attrs((tags("html", s) or [""])[0])
    f["lang"] = ht.get("lang", "")
    f["dir"] = ht.get("dir", "")
    f["h1"] = [un(re.sub(r"<[^>]+>", " ", x)) for x in re.findall(r"<h1\b[^>]*>(.*?)</h1>", s, re.S | re.I)]
    for k in OG:
        f[k] = strip_pv(one(k)) if k == "og:url" else one(k)
    f["meta_keys"] = sorted(k for k in metas if k.startswith(("og:", "twitter:", "product:", "article:")))
    f["verif"] = {k: "|".join(sorted(metas[k])) for k in ("google-site-verification", "msvalidate.01", "facebook-domain-verification", "p:domain_verify", "yandex-verification") if k in metas}
    ld, vals, cnt, bad, crumbs = {}, {}, {}, 0, []
    for j in re.findall(r"<script[^>]+application/ld\+json[^>]*>(.*?)</script>", s, re.S | re.I):
        j = re.sub(r"^\s*(?://\s*)?<!\[CDATA\[|(?://\s*)?\]\]>\s*$", "", j.strip())
        try:
            d = json.loads(j)
        except Exception:
            bad += 1; continue
        nodes = []
        walk_ld(d, nodes)
        for node in nodes:
            t = node.get("@type")
            t = "+".join(sorted(map(str, t))) if isinstance(t, list) else str(t)
            p, v = keypaths(node)
            ld.setdefault(t, set()).update(p); vals.setdefault(t, set()).update(v)
            cnt[t] = cnt.get(t, 0) + 1
            if t == "BreadcrumbList":
                els = node.get("itemListElement") or []
                for it in (els if isinstance(els, list) else [els]):
                    if not isinstance(it, dict):
                        crumbs.append(("", strip_pv(str(it)))); continue
                    item = it.get("item")
                    url = (item.get("@id") or item.get("url") or "") if isinstance(item, dict) else str(item or "")
                    crumbs.append((un(str(it.get("name") or (item.get("name") if isinstance(item, dict) else "") or "")), strip_pv(str(url))))
    f["ld"] = {k: sorted(v) for k, v in ld.items()}
    f["ld_vals"] = {k: sorted(v) for k, v in vals.items()}
    f["ld_n"] = cnt
    f["ld_bad"] = bad
    f["migas"] = [c[0] for c in crumbs]
    f["migas_url"] = [c[1] for c in crumbs]
    body = nos.split("</head>", 1)[-1]
    L = {"links_tipo": set(), "links_col": set(), "links_prod": set(), "links_blog": set()}
    nof = 0
    for tag in tags("a", body):
        a = attrs(tag)
        h = re.sub(r"^https?://[^/]+", "", strip_pv(a.get("href", "")).split("#")[0].split("?")[0]).rstrip("/")
        if not h.startswith("/"):
            continue
        if "nofollow" in a.get("rel", "").lower():
            nof += 1
        if re.search(r"/collections/[^/]+/tipo-[a-z0-9-]+$", h): L["links_tipo"].add(h)
        elif re.search(r"/collections/[^/]+$", h): L["links_col"].add(h)
        elif re.search(r"/products/[^/]+$", h): L["links_prod"].add(h)
        elif re.search(r"/blogs/[^/]+/[^/]+$", h): L["links_blog"].add(h)
    for k, v in L.items():
        f[k] = sorted(v)
    f["nofollow"] = nof
    imgs = tags("img", body)
    f["img_sin_alt"] = len([t for t in imgs if not attrs(t).get("alt", "").strip()])
    f["imgs"] = len(imgs)
    return f


def theme_id(s):
    m = re.search(r'Shopify\.theme\s*=\s*\{[^}]*?"id"\s*:\s*(\d+)', s)
    return m.group(1) if m else ""


# ---------------------------------------------------------------- rules
def has_lang(codes, l):
    return any(c == l or c.startswith(l + "-") for c in codes)


def invariants(t, lang, url, f, pins):
    """Absolute rules for one page (copy or live). -> [(key, message)]"""
    out = []
    path = urllib.parse.urlparse(url)
    own = BASE + path.path.rstrip("/") + (("?" + path.query) if "page=" in (path.query or "") else "")
    if own == BASE:
        own = BASE + "/"
    if not f["title"]:
        out.append(("title-vacio", "sin <title>"))
    if f["title_n"] > 1:
        out.append(("title-n", "%d etiquetas <title> en el <head>" % f["title_n"]))
    if f["description_n"] > 1:
        out.append(("description-n", "%d meta description" % f["description_n"]))
    if t in NOINDEX_OK:
        return out
    if "noindex" in f["robots"]:
        out.append(("noindex", "noindex en una página que debe indexarse (%s)" % f["robots"]))
    if "nofollow" in f["robots"]:
        out.append(("nofollow", "meta robots nofollow: los enlaces de la página dejan de contar (%s)" % f["robots"]))
    if f["canonical_n"] != 1:
        out.append(("canonical-n", "canonical: %d etiquetas (debe ser 1)" % f["canonical_n"]))
    elif pct_norm(f["canonical"].rstrip("/")) != pct_norm(own.rstrip("/")):
        out.append(("canonical", "canonical no es la propia página: %s" % f["canonical"]))
    codes = set(f["hreflang"])
    miss = [l for l in LANGS + ["x-default"] if not has_lang(codes, l)]
    if miss:
        out.append(("hreflang", "hreflang sin: %s" % ",".join(miss)))
    elif not any(u.rstrip("/") == own.rstrip("/") for u in f["hreflang"].values()):
        out.append(("hreflang-propia", "hreflang no incluye la propia página"))
    if not f["lang"].lower().startswith(lang):
        out.append(("html-lang", "<html lang=%r> en la versión %s" % (f["lang"], lang)))
    if len(f["h1"]) != 1:
        out.append(("h1-n", "H1: %d (debe ser 1)" % len(f["h1"])))
    if f["ld_bad"]:
        out.append(("ld-roto", "JSON-LD que no se puede leer: %d bloque(s)" % f["ld_bad"]))
    for need in REQUIRED_LD.get(t, ()):
        if not any(x in f["ld"] for x in need.split("|")):
            out.append(("ld-falta-" + need, "falta JSON-LD %s" % need))
    for i, u in enumerate(f["migas_url"]):
        if not u.startswith("https://"):
            out.append(("migas-url", "BreadcrumbList: item %d no es URL (%s)" % (i + 1, u[:60])))
    if t == "home":
        for k, v in (pins.get("verif") or {}).items():
            if v not in f["verif"].get(k, "").split("|"):
                out.append(("verif-" + k, "meta de verificación %s perdida o cambiada (Search Console / Bing dejan de reconocer la tienda)" % k))
    return out


def approved(ap, t, lang, field, new):
    text = " ".join(map(str, new)) if isinstance(new, (list, tuple)) else str(new)
    for a in ap:
        if a.get("tipo") not in ("*", t) or a.get("campo") not in ("*", field):
            continue
        if a.get("idiomas", "*").strip() != "*" and lang not in [x.strip() for x in a["idiomas"].split(",")]:
            continue
        if a.get("contiene") and a["contiene"].lower() not in text.lower():
            continue
        return a
    return None


LINK_BLOCKS = (("links_tipo", "enlaces a «tipo + modelo»"), ("links_col", "enlaces a colecciones"), ("links_prod", "enlaces a productos"), ("links_blog", "enlaces a artículos"))


def compare(t, lang, live, copy, ap):
    """Copy against live for one page. -> (problems [(key,msg)], approved [(key,msg)], better [(key,msg)])"""
    P, A, B = [], [], []
    sh = lambda v: (json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v)[:110]

    def changed(k, a, b, what=None):
        ok = approved(ap, t, lang, k, b)
        (A if ok else P).append(("cambio-" + k, "%s cambia: «%s» → «%s»%s" % (what or k, sh(a), sh(b), (" [aprobado: %s]" % ok.get("motivo", "")) if ok else " (no está en seo_aprobado.json)")))

    for k in TEXT_FIELDS + ("canonical", "lang", "dir", "og:type", "og:url", "og:site_name", "og:locale", "og:image", "og:image:alt", "twitter:card", "twitter:image"):
        a, b = live.get(k), copy.get(k)
        if a == b:
            continue
        if a and not b:
            P.append(("perdido-" + k, "la copia PIERDE %s (en vivo: %s)" % (k, sh(a))))
        elif not a and b:
            B.append(("nuevo-" + k, "la copia añade %s: %s" % (k, sh(b))))
        else:
            changed(k, a, b)
    for k in ("title_n", "description_n", "canonical_n"):
        if copy[k] != live[k] and copy[k] != 1:
            P.append(("duplicado-" + k, "%s: %d en vivo → %d en la copia" % (k.replace("_n", ""), live[k], copy[k])))
    ra, rb = set(filter(None, live["robots"].split(", "))), set(filter(None, copy["robots"].split(", ")))
    if ra != rb:
        if "noindex" in rb - ra:
            if t in NOINDEX_OK:
                B.append(("noindex-estandar", "la copia cierra la página con noindex (según el estándar)"))
            else:
                P.append(("noindex-nuevo", "la copia pone noindex donde en vivo se indexa"))
        if "noindex" in ra - rb:
            P.append(("noindex-perdido", "la copia QUITA el noindex que hay en vivo (%s)" % live["robots"]))
        rest = (ra ^ rb) - {"noindex"} - ({"nofollow"} if t in NOINDEX_OK else set())
        if rest:
            changed("robots", live["robots"], copy["robots"], "meta robots")
    lost = sorted(c for c in live["hreflang"] if c not in copy["hreflang"])
    if lost:
        P.append(("hreflang-perdido", "la copia PIERDE hreflang: %s" % ",".join(lost)))
    more = sorted(c for c in copy["hreflang"] if c not in live["hreflang"])
    if more:
        B.append(("hreflang-nuevo", "la copia añade hreflang: %s" % ",".join(more)))
    diff = sorted(c for c in set(live["hreflang"]) & set(copy["hreflang"]) if live["hreflang"][c] != copy["hreflang"][c])
    if diff:
        P.append(("hreflang-url", "hreflang con otra dirección en la copia: %s (%s → %s)" % (",".join(diff), live["hreflang"][diff[0]], copy["hreflang"][diff[0]])))
    for k, v in live["verif"].items():
        if set(v.split("|")) - set(copy["verif"].get(k, "").split("|")):
            P.append(("verif-" + k, "la copia PIERDE o cambia la meta de verificación %s" % k))
    for typ, paths in live["ld"].items():
        if typ not in copy["ld"]:
            P.append(("ld-perdido-" + typ, "la copia PIERDE el JSON-LD %s" % typ)); continue
        gone = sorted(set(paths) - set(copy["ld"][typ]))
        if gone:
            P.append(("ld-campos-" + typ, "JSON-LD %s pierde campos: %s" % (typ, ", ".join(gone[:8]))))
        if copy["ld_n"].get(typ, 0) < live["ld_n"].get(typ, 0):
            P.append(("ld-menos-" + typ, "JSON-LD %s: %d en vivo → %d en la copia" % (typ, live["ld_n"][typ], copy["ld_n"].get(typ, 0))))
        va, vb = set(live["ld_vals"].get(typ, [])), set(copy["ld_vals"].get(typ, []))
        if typ in ("BreadcrumbList", "ListItem"):
            continue   # names and URLs of the crumbs are compared below (migas, migas_url)
        if typ == "ItemList":
            continue   # the product list of a collection follows stock/sort order (sort_sold_out job): only count and fields are checked above
        if va - vb and not gone and copy["ld_n"].get(typ, 0) >= live["ld_n"].get(typ, 0):
            a1, b1 = sorted(va - vb)[:3], sorted(vb - va)[:3]
            if True:
                ok = approved(ap, t, lang, "ld", b1) or approved(ap, t, lang, "ld:" + typ, b1)
                (A if ok else P).append(("ld-valores-" + typ, "JSON-LD %s cambia valores: %s → %s%s" % (typ, sh(a1), sh(b1), " [aprobado: %s]" % ok.get("motivo", "") if ok else " (no está en seo_aprobado.json)")))
    for typ in copy["ld"]:
        if typ not in live["ld"]:
            B.append(("ld-nuevo-" + typ, "la copia añade JSON-LD %s" % typ))
        else:
            more = sorted(set(copy["ld"][typ]) - set(live["ld"][typ]))
            if more:
                B.append(("ld-mas-" + typ, "JSON-LD %s gana campos: %s" % (typ, ", ".join(more[:8]))))
    if live["migas_url"] and copy["migas_url"] and live["migas_url"] != copy["migas_url"]:
        if any(not u.startswith("https://") for u in live["migas_url"]) and all(u.startswith("https://") for u in copy["migas_url"]):
            B.append(("migas-corregidas", "direcciones de las migas corregidas: %s → %s" % (sh(live["migas_url"]), sh(copy["migas_url"]))))
        else:
            changed("migas_url", live["migas_url"], copy["migas_url"], "direcciones de las migas")
    gone = sorted(set(live["meta_keys"]) - set(copy["meta_keys"]) - set(OG))
    if gone:
        P.append(("perdido-metas", "la copia PIERDE metas: %s" % ", ".join(gone[:8])))
    # internal linking (standard §3): the links themselves, not only how many
    for k, name in LINK_BLOCKS:
        a, b = set(live[k]), set(copy[k])
        gone = a - b
        if a and (len(gone) >= max(1, 0.4 * len(a)) or not b):
            ok = approved(ap, t, lang, k, sorted(b))
            (A if ok else P).append(("enlaces-" + k, "%s: la copia pierde %d de %d (%s)%s" % (name, len(gone), len(a), ", ".join(sorted(gone)[:3]), " [aprobado: %s]" % ok.get("motivo", "") if ok else "")))
        elif len(b - a) >= 3:
            B.append(("enlaces-mas-" + k, "%s: +%d en la copia" % (name, len(b - a))))
    if copy["nofollow"] > live["nofollow"]:
        P.append(("nofollow-enlaces", "enlaces internos con rel=nofollow: %d en vivo → %d en la copia" % (live["nofollow"], copy["nofollow"])))
    if copy["img_sin_alt"] > live["img_sin_alt"]:
        P.append(("alt", "imágenes sin alt: %d en vivo → %d en la copia" % (live["img_sin_alt"], copy["img_sin_alt"])))
    return P, A, B


CATALOGUE = ("/", "/collections", "/collections/frenos", "/collections/xiaomi-m365/tipo-frenos", "/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi",
             "/blogs/blog", "/blogs/blog/guia", "/pages/envios", "/collections/frenos?page=2", "/en", "/en/collections/frenos", "/de/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi", "/ru/blogs/blog/guia")


def robots_groups(txt):
    """[(agents, [(allow?, pattern)])] — consecutive User-agent lines share one group."""
    groups, agents, rules, in_rules = [], [], [], False
    for line in txt.replace("\r", "").splitlines():
        line = line.split("#")[0].strip()
        m = re.match(r"(?i)(user-agent|allow|disallow)\s*:\s*(.*)", line)
        if not m:
            continue
        k, v = m.group(1).lower(), m.group(2).strip()
        if k == "user-agent":
            if in_rules:
                groups.append((agents, rules)); agents, rules, in_rules = [], [], False
            agents.append(v.lower())
        else:
            in_rules = True
            if v:
                rules.append((k == "allow", v))
    if agents:
        groups.append((agents, rules))
    return groups


def robots_blocked(rules, path):
    best = (-1, True)
    for allow, pat in rules:
        rx_ = "^" + re.escape(pat).replace(r"\*", ".*").replace(r"\$", "$")
        if re.search(rx_, path) and (len(pat), allow) > best:
            best = (len(pat), allow)
    return best[0] >= 0 and not best[1]


def robots_rules(txt, live_txt=None, ap=()):
    out = []
    host = urllib.parse.urlparse(BASE).netloc
    if not re.search(r"(?im)^\s*sitemap:\s*https://%s/sitemap\.xml\s*$" % re.escape(host), txt.replace("\r", "")):
        out.append(("robots-sitemap", "robots.txt sin la línea Sitemap de %s" % host))
    for agents, rules in robots_groups(txt):
        if not any(a == "*" or a.startswith(("googlebot", "bingbot")) for a in agents):
            continue
        hit = [p for p in CATALOGUE if robots_blocked(rules, p)]
        if hit:
            out.append(("robots-bloquea", "robots.txt bloquea para %s: %s" % (",".join(agents), ", ".join(hit[:4]))))
    if live_txt is not None:
        norm = lambda x: sorted({l.split("#")[0].strip() for l in x.replace("\r", "").splitlines()} - {""})
        a, b = norm(live_txt), norm(txt)
        if a != b:
            ch = sorted(set(a) ^ set(b))
            ok = approved(ap, "robots", "-", "robots", ch)
            if not ok:
                out.append(("robots-cambia", "robots.txt de la copia difiere del vivo: −%d líneas, +%d (%s)" % (len(set(a) - set(b)), len(set(b) - set(a)), "; ".join(ch[:3]))))
    return out


# ---------------------------------------------------------------- run
def run(outdir, langs, types, ap_file):
    os.makedirs(outdir, exist_ok=True)
    pins = json.load(open(PINS_FILE)) if os.path.exists(PINS_FILE) else {}
    ap = json.load(open(ap_file)).get("cambios", []) if ap_file and os.path.exists(ap_file) else []
    lv, cp = opener(), opener()
    probs, appr, better, snap = [], [], [], {}
    n = 0

    def add(lst, t, lang, items):
        for key, msg in items:
            lst.append((t, lang, key, msg))

    for t in types:
        st, es = get(lv, BASE + PAGES[t])
        if st != 200:
            probs.append((t, "es", "http", "HTTP %s en vivo" % st)); continue
        alts = fingerprint(es)["hreflang"]
        for lang in langs:
            url = BASE + PAGES[t] if lang == "es" else next((u for c, u in sorted(alts.items()) if c == lang or c.startswith(lang + "-")), "")
            if not url:
                probs.append((t, lang, "sin-version", "no hay versión en este idioma (hreflang del vivo)")); continue
            if lang == "es":
                body = es
            else:
                st, body = get(lv, url)
                if st != 200:
                    probs.append((t, lang, "http", "HTTP %s en vivo: %s" % (st, url))); continue
            live = fingerprint(body)
            snap["%s|%s" % (t, lang)] = dict(live, url=url)
            n += 1
            if not PV:
                add(probs, t, lang, invariants(t, lang, url, live, pins)); continue
            st, cbody = get(cp, url, preview=True)
            if st != 200:
                probs.append((t, lang, "http-copia", "HTTP %s en la copia: %s" % (st, url))); continue
            if theme_id(cbody) != PV:
                probs.append((t, lang, "script-ciego", "SCRIPT CIEGO: la página no viene de la copia %s" % PV)); continue
            copy = fingerprint(cbody)
            add(probs, t, lang, invariants(t, lang, url, copy, pins))
            P, A, B = compare(t, lang, live, copy, ap)
            add(probs, t, lang, P); add(appr, t, lang, A); add(better, t, lang, B)
        print(t, "ok", flush=True)
    st, rb = get(lv, BASE + "/robots.txt")
    if st != 200:
        probs.append(("robots", "-", "http", "robots.txt HTTP %s" % st))
    else:
        rcopy = None
        if PV:
            st2, rcopy = get(cp, BASE + "/robots.txt", preview=True)
            rcopy = rcopy if st2 == 200 else None
        add(probs, "robots", "-", robots_rules(rcopy if rcopy is not None else rb, rb if rcopy is not None else None, ap))
        snap["robots.txt"] = rb
    st, sm = get(lv, BASE + "/sitemap.xml")
    if st != 200 or "<sitemap>" not in sm:
        probs.append(("sitemap", "-", "sitemap", "sitemap.xml no responde o está vacío (HTTP %s)" % st))
    elif len(set(re.findall(r"sitemap_products_\d+\.xml", sm))) == 0:
        probs.append(("sitemap", "-", "sitemap-productos", "sitemap.xml sin productos"))

    def table(rows):
        agg = {}
        for t, lang, key, msg in rows:
            agg.setdefault((t, key), []).append((lang, msg))
        out = []
        for (t, key), v in sorted(agg.items()):
            ls = sorted({x[0] for x in v})
            out.append("- %s [%s]: %s — %s" % (t, "todos" if len(ls) >= len(langs) else ",".join(ls), key, v[0][1].replace("\n", " ")))
        return out

    what = "copia %s contra el sitio en vivo" % PV if PV else "sitio en vivo (invariantes)"
    L = ["# Guardia SEO — %s — %s" % (time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), what), "",
         "Páginas: %d (%d tipos × %d idiomas) + robots.txt + sitemap." % (n, len(types), len(langs)), "",
         "## Guardia SEO"] + table(probs) + ["", "### Cambios aprobados"] + table(appr) + ["", "### Mejoras"] + table(better)
    L += ["", "Problemas: %d, cambios aprobados: %d, mejoras: %d." % (len(probs), len(appr), len(better))]
    open(os.path.join(outdir, "seo_guard.md"), "w").write("\n".join(L) + "\n")
    json.dump({"when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "preview": PV, "pages": snap,
               "problems": probs, "approved": appr, "better": better}, open(os.path.join(outdir, "seo_guard.json"), "w"), ensure_ascii=False)
    print("\n".join(L[4:]))
    return 1 if probs else 0


# ---------------------------------------------------------------- selftest
GOOD = """<!doctype html><html lang="es" dir="ltr"><head><title>Frenos para Xiaomi M365 | Mi Patín Tienda</title>
<meta name="description" content="Frenos para Xiaomi M365: pastillas, discos y cables. Envío rápido.">
<meta name="google-site-verification" content="GOOGLE-PIN"><meta name="msvalidate.01" content="BING-PIN">
<link rel="canonical" href="https://tienda.mi-patin.es/collections/xiaomi-m365/tipo-frenos">
%s
<meta property="og:title" content="Frenos para Xiaomi M365"><meta property="og:type" content="website">
<meta property="og:image" content="https://cdn.shopify.com/a.jpg"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
{"@type":"ListItem","position":1,"name":"Inicio","item":"https://tienda.mi-patin.es/"},
{"@type":"ListItem","position":2,"name":"Frenos","item":"https://tienda.mi-patin.es/collections/xiaomi-m365/tipo-frenos"}]}</script>
<script type="application/ld+json">{"@type":"Product","name":"x","sku":"1","gtin13":"2","offers":{"@type":"Offer","price":"9.95","priceCurrency":"EUR","availability":"https://schema.org/InStock","shippingDetails":{"@type":"OfferShippingDetails","shippingRate":{"value":4}}}}</script>
</head><body><h1>Frenos para Xiaomi M365</h1>
<a href="/collections/xiaomi-m365/tipo-ruedas">r</a><a href="/collections/xiaomi-m365/tipo-motor">m</a><a href="/collections/xiaomi-m365/tipo-luces">l</a>
<a href="/collections/xiaomi-m365/tipo-baterias">b</a><a href="/collections/xiaomi-m365/tipo-cargadores">c</a>
<img src="a.jpg" alt="Freno"></body></html>""" % "\n".join(
    '<link rel="alternate" hreflang="%s" href="https://tienda.mi-patin.es%s/collections/xiaomi-m365/tipo-frenos">' % (l, "" if l in ("es", "x-default") else "/" + l)
    for l in LANGS + ["x-default"])


def selftest():
    url = "https://tienda.mi-patin.es/collections/xiaomi-m365/tipo-frenos"
    pins = {"verif": {"google-site-verification": "GOOGLE-PIN", "msvalidate.01": "BING-PIN"}}
    g = fingerprint(GOOD)
    fails = []

    def expect(name, cond):
        if not cond:
            fails.append(name)

    expect("bueno: invariantes limpias", invariants("producto", "es", url, g, pins) == [])
    expect("bueno: home con verificación", invariants("home", "es", url, g, pins) == [])
    expect("bueno: copia = vivo", compare("producto", "es", g, g, []) == ([], [], []))
    # each mutation must raise the key (inv = invariants, cmp = compare against the good page)
    muts = [
        ("title vacío", lambda s: re.sub(r"<title>.*?</title>", "<title></title>", s), "title-vacio", "perdido-title"),
        ("title cambiado", lambda s: s.replace("<title>Frenos para Xiaomi M365 |", "<title>Mi Patín |"), None, "cambio-title"),
        ("description quitada", lambda s: re.sub(r'<meta name="description"[^>]*>', "", s), None, "perdido-description"),
        ("description cambiada", lambda s: s.replace("pastillas, discos y cables", "texto del proveedor"), None, "cambio-description"),
        ("noindex", lambda s: s.replace("<title>", '<meta name="robots" content="noindex, follow"><title>'), "noindex", "noindex-nuevo"),
        ("canonical a otra página", lambda s: s.replace('rel="canonical" href="https://tienda.mi-patin.es/collections/xiaomi-m365/tipo-frenos"', 'rel="canonical" href="https://tienda.mi-patin.es/collections/xiaomi-m365"'), "canonical", "cambio-canonical"),
        ("canonical quitado", lambda s: re.sub(r'<link rel="canonical"[^>]*>', "", s), "canonical-n", "perdido-canonical"),
        ("hreflang sin ar", lambda s: re.sub(r'<link rel="alternate" hreflang="ar"[^>]*>', "", s), "hreflang", "hreflang-perdido"),
        ("hreflang sin x-default", lambda s: re.sub(r'<link rel="alternate" hreflang="x-default"[^>]*>', "", s), "hreflang", "hreflang-perdido"),
        ("hreflang a otra URL", lambda s: s.replace('hreflang="de" href="https://tienda.mi-patin.es/de/collections/xiaomi-m365/tipo-frenos"', 'hreflang="de" href="https://tienda.mi-patin.es/de/"'), None, "hreflang-url"),
        ("html lang", lambda s: s.replace('<html lang="es"', '<html lang="en"'), "html-lang", "cambio-lang"),
        ("dos H1", lambda s: s.replace("<body>", "<body><h1>Otro</h1>"), "h1-n", "cambio-h1"),
        ("sin H1", lambda s: re.sub(r"<h1>.*?</h1>", "", s), "h1-n", "perdido-h1"),
        ("H1 cambiado", lambda s: s.replace("<h1>Frenos para Xiaomi M365</h1>", "<h1>Frenos</h1>"), None, "cambio-h1"),
        ("JSON-LD roto", lambda s: s.replace('{"@type":"Product"', '{"@type":"Product",,'), "ld-roto", "ld-perdido-Product"),
        ("Product quitado", lambda s: re.sub(r'<script type="application/ld\+json">\{"@type":"Product".*?</script>', "", s), "ld-falta-Product", "ld-perdido-Product"),
        ("Offer sin shippingDetails", lambda s: re.sub(r',"shippingDetails":\{.*?\}\}', "", s), None, "ld-campos-Product"),
        ("Product sin gtin", lambda s: s.replace('"gtin13":"2",', ""), None, "ld-campos-Product"),
        ("migas quitadas", lambda s: re.sub(r'<script type="application/ld\+json">\{"@context".*?</script>', "", s, flags=re.S), None, "ld-perdido-BreadcrumbList"),
        ("migas item no URL", lambda s: s.replace('"item":"https://tienda.mi-patin.es/collections/xiaomi-m365/tipo-frenos"', '"item":"https-tienda-mi-patin-es-collections-xiaomi-m365-tipo-frenos"'), "migas-url", "cambio-migas_url"),
        ("migas nombre", lambda s: s.replace('"name":"Frenos"', '"name":"Brakes"'), None, "cambio-migas"),
        ("og:image quitada", lambda s: re.sub(r'<meta property="og:image"[^>]*>', "", s), None, "perdido-og:image"),
        ("og:title quitado", lambda s: re.sub(r'<meta property="og:title"[^>]*>', "", s), None, "perdido-og:title"),
        ("twitter:card quitada", lambda s: re.sub(r'<meta name="twitter:card"[^>]*>', "", s), None, "perdido-twitter:card"),
        ("verificación Google quitada", lambda s: re.sub(r'<meta name="google-site-verification"[^>]*>', "", s), "verif-google-site-verification", "verif-google-site-verification"),
        ("verificación Bing cambiada", lambda s: s.replace("BING-PIN", "OTRO"), "verif-msvalidate.01", "verif-msvalidate.01"),
        ("enlaces tipo+modelo quitados", lambda s: re.sub(r'<a href="/collections/xiaomi-m365/tipo-[a-z]+">.</a>', "", s), None, "enlaces-links_tipo"),
        ("alt quitados", lambda s: s.replace('<img src="a.jpg" alt="Freno">', '<img src="a.jpg"><img src="b.jpg"><img src="c.jpg"><img src="d.jpg">'), None, "alt"),
    ]
    for name, fn, inv_key, cmp_key in muts:
        bad = fn(GOOD)
        if bad == GOOD:
            fails.append("mutación sin efecto: " + name); continue
        b = fingerprint(bad)
        ik = {k for k, _ in invariants("home", "es", url, b, pins) + invariants("producto", "es", url, b, pins)}
        ck = {k for k, _ in compare("producto", "es", g, b, [])[0]}
        if inv_key and inv_key not in ik:
            fails.append("invariante no salta: %s (%s) %s" % (name, inv_key, sorted(ik)))
        if cmp_key and cmp_key not in ck:
            fails.append("comparación no salta: %s (%s) %s" % (name, cmp_key, sorted(ck)))
    # approved change passes as approved, not as problem; unapproved language still fails
    b = fingerprint(GOOD.replace("<title>Frenos para Xiaomi M365 |", "<title>Frenos Xiaomi M365: pastillas |"))
    ap = [{"tipo": "producto", "campo": "title", "idiomas": "es,en", "contiene": "pastillas", "motivo": "A5"}]
    P, A, B = compare("producto", "es", g, b, ap)
    expect("aprobado pasa", not P and len(A) == 1)
    expect("aprobado solo en sus idiomas", len(compare("producto", "de", g, b, ap)[0]) == 1)
    expect("aprobado solo con su texto", len(compare("producto", "es", g, fingerprint(GOOD.replace("<title>Frenos para", "<title>Otra cosa")), ap)[0]) == 1)
    # improvement = note
    b = fingerprint(GOOD.replace('"sku":"1",', '"sku":"1","mpn":"X",'))
    P, A, B = compare("producto", "es", g, b, [])
    expect("mejora no bloquea", not P and any(k == "ld-mas-Product" for k, _ in B))
    # noindex pages of the standard
    n = fingerprint(GOOD.replace("<title>", '<meta name="robots" content="noindex, follow"><title>'))
    expect("buscar con noindex pasa", invariants("buscar", "es", url, n, pins) == [])
    expect("noindex estándar = mejora", compare("buscar", "es", g, n, [])[0] == [])
    expect("quitar noindex del vivo = problema", any(k == "noindex-perdido" for k, _ in compare("buscar", "es", n, g, [])[0]))
    # preview parameter never counts as a difference
    expect("preview_theme_id ignorado", compare("producto", "es", g, fingerprint(GOOD.replace('tipo-frenos">', 'tipo-frenos?preview_theme_id=123">', 1)), [])[0] == [])
    # robots.txt
    ok = "User-agent: *\nDisallow: /cart\nDisallow: /search\nSitemap: https://tienda.mi-patin.es/sitemap.xml\n"
    expect("robots bueno", robots_rules(ok, ok) == [])
    expect("robots sin sitemap", any(k == "robots-sitemap" for k, _ in robots_rules("User-agent: *\nDisallow: /cart\n")))
    expect("robots bloquea todo", any(k == "robots-bloquea" for k, _ in robots_rules(ok.replace("Disallow: /cart", "Disallow: /"))))
    expect("robots bloquea colecciones", any(k == "robots-bloquea" for k, _ in robots_rules(ok.replace("Disallow: /cart", "Disallow: /collections"))))
    expect("robots otro agente no cuenta", robots_rules(ok + "User-agent: AhrefsBot\nDisallow: /\n") == [])
    expect("robots copia distinta", any(k == "robots-cambia" for k, _ in robots_rules(ok + "Disallow: /blogs/x\n", ok)))
    for f in fails:
        print("FALLA:", f)
    print("selftest seo_guard: %d mutaciones, %s" % (len(muts), "OK" if not fails else "%d fallos" % len(fails)))
    return 1 if fails else 0


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        sys.exit(selftest())
    opt = lambda k, d="": a[a.index(k) + 1] if k in a else d
    outdir = next((x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--langs", "--types", "--aprobado"))), "seo-guard-out")
    langs = [x for x in (opt("--langs") or os.environ.get("LANGS", "")).split(",") if x in LANGS] or LANGS
    types = [x for x in (opt("--types") or os.environ.get("TYPES", "")).split(",") if x in PAGES] or list(PAGES)
    sys.exit(run(outdir, langs, types, opt("--aprobado", os.path.join(HERE, "seo_aprobado.json"))))


if __name__ == "__main__":
    main()

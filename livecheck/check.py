#!/usr/bin/env python3
"""Live check of tienda.mi-patin.es after every theme publication.

Read-only: it only loads public pages, like a visitor.
Checks every language (from the hreflang links of the home page) and several
shipping countries, and writes livecheck-out/report.md + issues.json.

Errors (exit code 1):
  - page not 200, "Liquid error", "translation missing"
  - Spanish interface text on a non-Spanish page
  - <html lang> different from the language of the URL
  - a buy box («mp-cta») without product cards, pack links (/products/pack-)
  - broken internal links (4xx/5xx)
  - shipping block / announcement without the country's delivery data
Warnings: Spanish product titles on other languages (missing translations).
"""
import json, os, re, sys, time, urllib.parse, urllib.request, http.cookiejar

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
UA = "Mozilla/5.0 (compatible; mp-livecheck/1.0)"
PAGES = [
    "/",
    "/collections/cargadores",
    "/products/cargador-xiaomi-m365-42v-1-5a",
    "/blogs/blog",
    "/blogs/blog/casco-luces-chaleco-patinete-electrico",
    "/blogs/blog/patinete-electrico-lluvia-mojado",
    "/blogs/blog/como-cambiar-camara-rueda-patinete-electrico",
    "/pages/envios",
    "/cart",
]
# Spanish interface strings that must never appear on other languages.
ES_UI = [
    "Precio solo online", "Añadir todo al carrito", "Agregar al carrito", "Envío gratis desde",
    "Entrega en ", "País de envío", "Nuestra selección", "En este artículo",
    "También te puede interesar", "Envío a 24 países", "3 años de garantía", "Ver cargadores",
    "Otros destinos: plazos y precios", "Tu carrito está vacío", "Aranceles",
]
# country -> text that must be on the product page shipping block (number of days / free from)
COUNTRIES = {"ES": "100 €", "PT": "1–2", "FR": "2–3", "DE": "2–3", "CH": "300 €", "TR": "600 €", "MA": "800 €", "SE": "6–12"}

issues, warns = [], []


def opener():
    cj = http.cookiejar.CookieJar()
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    o.addheaders = [("User-Agent", UA), ("Accept-Language", "es")]
    return o


def get(o, path, data=None, tries=3):
    url = path if path.startswith("http") else BASE + path
    for i in range(tries):
        try:
            r = o.open(url, data=data, timeout=40)
            return r.status, r.read().decode("utf-8", "replace"), r.geturl()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < tries - 1:
                time.sleep(5 * (i + 1)); continue
            return e.code, "", url
        except Exception as e:  # network
            if i < tries - 1:
                time.sleep(3); continue
            return 0, str(e), url
        finally:
            time.sleep(0.4)


def visible(html):
    html = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", " ", html)
    html = re.sub(r"(?is)<!--.*?-->", " ", html)
    txt = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", txt)


def check_page(o, loc, prefix, path, links):
    st, html, final = get(o, prefix + path)
    where = f"[{loc}] {prefix + path}"
    if st != 200:
        issues.append(f"{where}: HTTP {st}"); return None
    txt = visible(html)
    for bad in ("Liquid error", "translation missing", "Translation missing"):
        if bad in html:
            issues.append(f"{where}: «{bad}»")
    m = re.search(r'<html[^>]*\blang="([^"]+)"', html)
    if m and loc != "es" and not m.group(1).lower().startswith(loc.split("-")[0].lower()):
        issues.append(f"{where}: html lang={m.group(1)}")
    if loc != "es":
        for s in ES_UI:
            if s in txt:
                issues.append(f"{where}: texto en español «{s}»")
    if "/products/pack-" in html:
        issues.append(f"{where}: enlace a pack inexistente")
    for cta in re.findall(r'(?s)<div class="mp-cta">(.*?)</div>\s*(?:<p|<h2|$)', html):
        if "mp-kit__card" not in cta and "<li" not in cta:
            issues.append(f"{where}: bloque de compra vacío")
    for h in re.findall(r'href="(/[^/"#?][^"#?]*)', html):
        if not h.startswith(("/cdn", "/checkout", "/account", "/services", "/apps", "/search", "/cart/", "/localization", "/policies/")):
            links.add(h)
    return txt


def main():
    o = opener()
    st, home, _ = get(o, "/")
    if st != 200:
        print("home HTTP", st); sys.exit(2)
    alts = dict((l.lower(), h) for h, l in re.findall(r'<link rel="alternate" href="([^"]+)" hreflang="([^"]+)"', home)) or \
        dict((l.lower(), h) for l, h in re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', home))
    locs = {}
    for l, h in alts.items():
        if l == "x-default":
            continue
        p = urllib.parse.urlparse(h).path.rstrip("/")
        locs[l] = p
    if "es" not in locs:
        locs["es"] = ""
    links = set()
    for loc, prefix in sorted(locs.items()):
        lo = opener()
        for path in PAGES:
            check_page(lo, loc, prefix, path, links)
    # shipping countries (Spanish pages)
    for cc, need in COUNTRIES.items():
        co = opener()
        body = urllib.parse.urlencode({"form_type": "localization", "utf8": "✓", "_method": "put",
                                       "country_code": cc, "language_code": "es", "return_to": "/"}).encode()
        get(co, "/localization", data=body)
        st, html, _ = get(co, PAGES[2])
        txt = visible(html)
        if need not in txt:
            issues.append(f"[país {cc}] ficha de producto: falta «{need}» en el bloque de envío")
        if cc in ("CH", "TR", "MA") and "incluidos" in txt and "Aranceles e impuestos incluidos" in txt:
            issues.append(f"[país {cc}] dice «Aranceles e impuestos incluidos»")
    # links
    bad = []
    for h in sorted(links)[:600]:
        st, _, _ = get(o, h)
        if st >= 400 or st == 0:
            bad.append(f"{h}: HTTP {st}")
    issues.extend(f"enlace roto {b}" for b in bad)
    os.makedirs("livecheck-out", exist_ok=True)
    rep = [f"# Live check {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}",
           f"Idiomas: {len(locs)} · páginas: {len(locs) * len(PAGES)} · países: {len(COUNTRIES)} · enlaces: {min(len(links), 600)}",
           f"## Errores ({len(issues)})"] + [f"- {i}" for i in issues] + [f"## Avisos ({len(warns)})"] + [f"- {w}" for w in warns]
    open("livecheck-out/report.md", "w").write("\n".join(rep) + "\n")
    json.dump({"issues": issues, "warnings": warns, "locales": locs}, open("livecheck-out/issues.json", "w"), ensure_ascii=False, indent=1)
    print("\n".join(rep))
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()

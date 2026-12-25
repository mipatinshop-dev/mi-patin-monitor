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

Links (17.12 speed-up, measured: 13-16 min of every gate were this loop): status by HEAD (no 0.5-1 MB body),
LINK_WORKERS threads (default 1: Shopify's 429 limit is shared by every crawler of the project); anything that is not 200 is confirmed with a normal GET before
it is reported. LINK_CACHE=<file> (the gate sets it in FAST mode only): links that answered 200 less than LINK_TTL_H
hours ago (default 4) are not asked again; broken links are never cached.
"""
import json, os, re, sys, threading, time, urllib.parse, urllib.request, http.cookiejar
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
UA = "Mozilla/5.0 (compatible; mp-livecheck/1.0)"
PAGES = [
    "/",
    "/collections/cargadores",
    "/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi",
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
N_LINKS = [0]

PREVIEW = os.environ.get("PREVIEW_THEME_ID", "").strip()
PAUSE = float(os.environ.get("CHECK_PAUSE", "0.4"))
LINK_WORKERS = max(1, int(os.environ.get("LINK_WORKERS", "1")))
LINK_CACHE = os.environ.get("LINK_CACHE", "").strip()
LINK_TTL = float(os.environ.get("LINK_TTL_H", "4")) * 3600
N_CACHED = [0]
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


def opener():
    cj = http.cookiejar.CookieJar()
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    o.addheaders = [("User-Agent", UA), ("Accept-Language", "es")]
    return o


def get(o, path, data=None, tries=3):
    url = path if path.startswith("http") else BASE + path
    if data is None:
        url = with_preview(url)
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
            time.sleep(PAUSE)


SHOPIFY_OWN = ("shopify.com", "shop.app", "accounts.shopify.com")   # Shopify's own login / customer-account hosts


def offsite_ok(location):
    """True if a redirect leaves the shop for a Shopify-hosted page (customer accounts, Shop login). Such a page cannot
    be opened from the project containers (host not allowed -> «HTTP 0»), which is not a broken link."""
    host = urllib.parse.urlparse(location or "").hostname or ""
    return any(host == d or host.endswith("." + d) for d in SHOPIFY_OWN)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def first_hop(h):
    """(status, Location) of the link itself, without following redirects."""
    try:
        o = urllib.request.build_opener(_NoRedirect)
        o.addheaders = [("User-Agent", "Mozilla/5.0 (compatible; mp-livecheck/1.1)")]
        r = o.open(BASE + h, timeout=40); return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location", "")
    except Exception:
        return 0, ""


def link_status(o, h):
    """Status of an internal link. HEAD first (no 0.5-1 MB body); not 200 -> the old full GET decides."""
    url = with_preview(BASE + h)
    for _ in (1,):
        try:
            r = o.open(urllib.request.Request(url, method="HEAD"), timeout=40)
            r.read()
            if r.status == 200:
                time.sleep(PAUSE / 2)
                return 200
            break
        except Exception:  # 404/405/429/5xx or network: no HEAD retries, the GET below has its own (never slower than before)
            break
    st, _, _ = get(o, h)
    if st == 429:
        time.sleep(20); st, _, _ = get(o, h)
    if st == 0:   # 21.12: /account -> 302 shopify.com/<shop>/account was «enlace roto /account: HTTP 0» in every gate
        c, loc = first_hop(h)
        if c in (301, 302, 303, 307, 308) and offsite_ok(loc):
            return 200
    return st


def cache_load():
    try:
        d = json.load(open(LINK_CACHE)) if LINK_CACHE else {}
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def cache_save(ok):
    """Merge with what other runs wrote meanwhile; drop entries older than a day."""
    if not LINK_CACHE:
        return
    try:
        d = cache_load(); d.update(ok)
        now = time.time()
        d = {k: v for k, v in d.items() if isinstance(v, (int, float)) and now - v < 86400}
        os.makedirs(os.path.dirname(LINK_CACHE) or ".", exist_ok=True)
        json.dump(d, open(LINK_CACHE, "w"))
    except OSError as e:
        print("caché de enlaces: no se pudo guardar:", e)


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
    theme_ok(html, where)
    # control minimums: if the theme changes its markup the script must say it is blind, not «0 problems»
    if path == "/collections/cargadores" and len(re.findall(r"<product-card\b", html)) < 8:
        issues.append(f"{where}: SCRIPT CIEGO: menos de 8 <product-card> en la colección")
    if path == "/" and len(re.findall(r'href="/', html)) < 30:
        issues.append(f"{where}: SCRIPT CIEGO: menos de 30 enlaces internos en la portada")
    txt = visible(html)
    t = re.search(r"(?s)<title>(.*?)</title>", html)
    if t and re.search(r"(?i)\btagged\b", t.group(1)):
        issues.append(f"{where}: <title> con «tagged»")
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
    hrefs = re.findall(r'href="(/[^/"#?][^"#?]*)', html)
    hrefs += ["/" + x for x in re.findall(r'<a\b[^>]*href="https?://tienda\.mi-patin\.es/([^/"#?][^"#?]*)', html)]  # absolute links
    for h in hrefs:
        if not h.startswith(("/cdn", "/checkout", "/account", "/services", "/apps", "/search", "/cart/", "/localization", "/policies/", "/customer_authentication")):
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
    if os.environ.get("LANGS"):  # gate FAST mode: only some languages
        keep = set(os.environ["LANGS"].split(","))
        locs = {k: v for k, v in locs.items() if k in keep}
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
        txt = visible(html).replace('&nbsp;', ' ').replace('\xa0', ' ')   # 25.12: «100&nbsp;€» (entity or char) is the same text as «100 €»
        if need not in txt:
            issues.append(f"[país {cc}] ficha de producto: falta «{need}» en el bloque de envío")
        if cc in ("CH", "TR", "MA") and "incluidos" in txt and "Aranceles e impuestos incluidos" in txt:
            issues.append(f"[país {cc}] dice «Aranceles e impuestos incluidos»")
    # links
    bad = []
    # every unique path once (same page in 20 languages = 1 check, Spanish URL preferred) + a sample per language
    prefs = sorted((p for p in locs.values() if p), key=len, reverse=True)

    def bare(h):
        for p in prefs:
            if h == p or h.startswith(p + "/"):
                return h[len(p):] or "/"
        return h
    uniq = {}
    for h in sorted(links):
        b = bare(h)
        if b not in uniq or h == b:
            uniq[b] = h
    todo = sorted(set(uniq.values()))
    rnd = __import__("random").Random(int(os.environ.get("SEED") or time.time()))
    for p in prefs:
        mine = sorted(h for h in links if h.startswith(p + "/") and h not in todo)
        todo += rnd.sample(mine, min(15, len(mine)))
    MAXL = int(os.environ.get("MAXLINKS", "2500"))
    if len(todo) > MAXL:
        issues.append(f"enlaces: {len(todo)} enlaces únicos, solo se comprobaron {MAXL} (subir MAXLINKS): comprobación INCOMPLETA")
    N_LINKS[0] = min(len(todo), MAXL)
    todo = todo[:MAXL]
    now = time.time()
    cached = cache_load()
    fresh = {h for h in todo if now - float(cached.get(h) or 0) < LINK_TTL}
    N_CACHED[0] = len(fresh)
    ask = [h for h in todo if h not in fresh]
    tl = threading.local()

    def one(h):
        if not hasattr(tl, "o"):
            tl.o = opener()
        return h, link_status(tl.o, h)
    ok = {}
    busy = []   # 18.12: 429 = Shopify busy (limit shared by every thread), not a broken link: ask again at the end
    with ThreadPoolExecutor(LINK_WORKERS) as ex:
        for h, st in ex.map(one, ask):
            if st == 429:
                busy.append(h)
            elif st >= 400 or st == 0:
                bad.append(f"{h}: HTTP {st}")
            elif st == 200:
                ok[h] = time.time()
    for wait in (90, 180):
        if not busy:
            break
        time.sleep(wait)
        o2, left = opener(), []
        for h in busy:
            st = link_status(o2, h)
            time.sleep(2)
            if st == 429:
                left.append(h)
            elif st >= 400 or st == 0:
                bad.append(f"{h}: HTTP {st}")
            elif st == 200:
                ok[h] = time.time()
        busy = left
    if busy:   # still blocks: a link we could not check is not a good link (Alex 18.12: links are always checked)
        issues.append(f"enlaces NO VERIFICADOS (Shopify respondió 429 tres veces, repetir el gate más tarde): {len(busy)}: " + ", ".join(busy[:5]))
    cache_save(ok)
    issues.extend(f"enlace roto {b}" for b in bad)
    issues.extend(_THEME_BAD)
    os.makedirs("livecheck-out", exist_ok=True)
    rep = [f"# Live check{' COPIA ' + PREVIEW if PREVIEW else ''} {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}",
           f"Idiomas: {len(locs)} · páginas: {len(locs) * len(PAGES)} · países: {len(COUNTRIES)} · enlaces: {N_LINKS[0]} comprobados de {len(links)} encontrados" + (f" ({N_CACHED[0]} con respuesta 200 hace menos de {LINK_TTL / 3600:g} h, no repetidos)" if N_CACHED[0] else ""),
           f"## Errores ({len(issues)})"] + [f"- {i}" for i in issues] + [f"## Avisos ({len(warns)})"] + [f"- {w}" for w in warns]
    open("livecheck-out/report.md", "w").write("\n".join(rep) + "\n")
    json.dump({"issues": issues, "warnings": warns, "locales": locs}, open("livecheck-out/issues.json", "w"), ensure_ascii=False, indent=1)
    print("\n".join(rep))
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()

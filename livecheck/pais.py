#!/usr/bin/env python3
"""País de envío manda, el idioma solo traduce (regla T17, 17.12.2026). Solo lectura, sin IA.

1. Bloque de normas de la portada en CADA país de envío (idioma es): el nombre del país es el de la cookie,
   casco / reflectante / luces = normativa.json; países sin dato fiable: sin bloque y sin «obligatori…».
2. España en otros idiomas (ru, en, de, ar): el bloque DGT y el certificado del patinete ES siguen ahí.
3. Otro país en es y en su idioma: ninguna palabra ligada a España (DGT, VMP, matrícula, península, «en España»,
   Baleares… y sus traducciones) en portada, patinetes, cascos, producto, carrito, búsqueda.
   Fuera de España la ficha de un patinete lleva la nota «comprueba los requisitos de tu país» (.mp-dgt--x).
   No cuentan: modelos eWheel «(no homologado)», «homologado EN 1078», «soporte de matrícula», listas de países.
4. Datos: /products.json y /collections.json (es; modo completo: todos los idiomas): DGT, VMP, península,
   «en España» en títulos y descripciones = error (texto nuevo de proveedor sin revisar).
Env: STORE, PREVIEW_THEME_ID, LANGS (lista; si falta = completo), PAIS_PAUSE (0.45 s).
Salida: «## Errores» / «## Avisos» (formato de gate.sh); exit 1 si hay errores.
"""
import html as H, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error, http.cookiejar

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
PREVIEW = os.environ.get("PREVIEW_THEME_ID", "").strip()
PAUSE = float(os.environ.get("PAIS_PAUSE", "0.45"))
FAST = bool(os.environ.get("LANGS", "").strip())
HERE = os.path.dirname(os.path.abspath(__file__))
NPATH = next((p for p in (os.path.join(HERE, "normativa.json"), "/mnt/project-files/mi-patin/normativa/normativa.json") if os.path.exists(p)), None)
NORMA = json.load(open(NPATH, encoding="utf-8"))["paises"]
ALL_LOCS = "es en ru uk de fr it pt pl nl sv cs hu ro bg el hr".split()
errs, warns, STATS, _last = [], [], {"req": 0, "429": 0}, [0.0]
HITS, BLOG = {}, {}  # (path, word, context) -> [país·idioma]

# expected Spanish text of the home block for each normativa.json code ('' = line absent)
CASCO = {"todos": "Casco obligatorio para todos", "no": "Casco no obligatorio", "fuera_poblado": "Casco obligatorio fuera de poblado",
         "mas_20kmh": "Casco obligatorio en patinetes de más de 20 km/h"}
REFL = {"noche": "Ropa reflectante obligatoria de noche", "poca_visibilidad": "Ropa reflectante obligatoria con poca visibilidad",
        "siempre": "Ropa de alta visibilidad obligatoria", "no": "De noche, que te vean", "no_aplica": "", "sin_dato": "", "sin_datos": ""}
LUCES = {"luces_del_tras": "Luces delantera y trasera obligatorias", "luces_reflectores": "Luces y reflectores obligatorios",
         "luces_reflectores_intermitentes_timbre": "Luces, reflectores, intermitentes y timbre obligatorios", "": "", "sin_dato": "", "sin_datos": ""}
ALL_CLAIMS = [v for d in (CASCO, REFL, LUCES) for v in d.values() if v and "que te vean" not in v] + ["Casco obligatorio para menores"]

SPAIN = re.compile(r"""(?ix)(?<![\w-])(DGT|VMP|VPL|homologad[oa]s?|matr[ií]culas?|pen[ií]nsula\w*|peninsular\w*|Baleares|Real\ Decreto|
 Halbinsel|p[ée]ninsule|penisola|полуостров\w*|півостр\w*|półwysp\w*|schiereiland|halvön|halvøya|poloostrov\w*|félsziget\w*|poluotok\w*|yarımada\w*|χερσόνησ\w*|شبه\ الجزيرة|
 en\ España|in\ Spain|in\ Spanien|en\ Espagne|in\ Spagna|em\ Espanha|в\ Испании|в\ Іспанії|w\ Hiszpanii|in\ Spanje|i\ Spanien|i\ Spania|ve\ Španělsku|Spanyolországban|în\ Spania|в\ Испания|στην\ Ισπανία|u\ Španjolskoj|İspanya'da|في\ إسبانيا)(?![\w])""")
OKCTX = re.compile(r"(?i)\(no homologad|\((não|не е|non|not|nicht|ne|nie) homologad|no-homologad|EN ?1078|soportes? [^.]{0,40}de matr|metálicos y de matr")
# data scan (titles/descriptions): only unambiguous law words; «homologado»/«matrícula» live in eWheel model and product names
DATA = re.compile(r"(?i)(?<![\w-])(DGT|VMP|pen[ií]nsula\w*|en España|Real Decreto|in Spain|в Испании|in Spanien|en Espagne)(?![\w])")
PAGES3 = ["/", "/collections/patinetes-electricos", "/collections/cascos-chalecos", "/products/patinete-niu-kqi-100p-es-gy",
          "/products/patinete-niu-kqi-100p-eu-gy", "/cart", "/search?q=casco"]
OTHER = [("DE", "de"), ("DE", "es"), ("FR", "fr"), ("IT", "it"), ("PT", "pt"), ("PL", "ru"), ("NL", "en"), ("GR", "el"), ("BG", "bg"), ("SE", "sv")]
OTHER_FAST = [("DE", "es"), ("FR", "en"), ("PL", "ru")]


def opener():
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    o.addheaders = [("User-Agent", "Mozilla/5.0 (compatible; mp-livecheck/pais)"), ("Accept-Language", "es")]
    return o


def get(o, path, data=None):
    if PREVIEW and data is None and ".json" not in path.split("?")[0]:
        path += ("&" if "?" in path else "?") + "preview_theme_id=" + PREVIEW
    for a in range(7):
        w = PAUSE - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        _last[0] = time.time(); STATS["req"] += 1
        try:
            r = o.open(urllib.request.Request(BASE + path, data=data), timeout=60)
            return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503, 520, 525):
                STATS["429"] += 1; time.sleep(8 * (a + 1)); continue
            return e.code, ""
        except Exception:
            time.sleep(5 * (a + 1))
    return 0, ""


def session(cc, lang):
    o = opener()
    body = urllib.parse.urlencode({"form_type": "localization", "utf8": "✓", "_method": "put", "country_code": cc,
                                   "language_code": lang, "return_to": "/"}).encode()
    get(o, "/localization", data=body)
    return o


def visible(h):
    h = re.sub(r"(?is)<(script|style|noscript|template|svg)\b.*?</\1>", " ", h)
    h = re.sub(r"(?is)<!--.*?-->", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"(?s)<[^>]+>", " ", h)))


def page(o, cc, lang, path):
    """-> html or None; checks status, country actually applied and theme copy."""
    st, h = get(o, ("" if lang == "es" else "/" + lang) + path)
    tag = f"[país {cc} · {lang}] {path}"
    if st != 200:
        errs.append(f"{tag}: HTTP {st}"); return None
    m = re.search(r'Shopify\.country\s*=\s*"(\w+)"', h)
    if not m or m.group(1) != cc:
        errs.append(f"{tag}: SCRIPT CIEGO, la página salió con país {m.group(1) if m else '?'}"); return None
    t = re.search(r'Shopify\.theme\s*=\s*\{[^}]*"id":(\d+)', h)
    if PREVIEW and (not t or t.group(1) != PREVIEW):
        errs.append(f"{tag}: SCRIPT CIEGO, tema {t.group(1) if t else '?'} en vez de la copia {PREVIEW}"); return None
    return h


def law_block(h):
    m = re.search(r'(?s)<div class="mp-h2-law">(.*?)</section>', h)
    return visible(m.group(1)) if m else ""


def no_selectors(h):
    h = re.sub(r"(?is)<(localization-form|dropdown-localization|drawer-localization)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r'(?s)<a\b[^>]*href="[^"]*no-homologad[^"]*"[^>]*>.*?</a>', " ", h)
    return re.sub(r'(?is)<option\b[^>]*>.*?</option>', " ", h)


BLOGLINK = re.compile(r'(?s)<a\b[^>]*href="[^"]*/blogs/[^"]*"[^>]*>.*?</a>')


def _words(v):
    out = {}
    for m in SPAIN.finditer(v):
        if OKCTX.search(v[max(0, m.start() - 45): m.end() + 25]): continue
        out.setdefault(m.group(1).lower(), v[max(0, m.start() - 70): m.end() + 50].strip())
    return out


def spain_words(h, cc, lang, path):
    """Spain-bound words on a page opened with another shipping country. Blog teasers (links to /blogs/) = notes:
    an article about Spain may be listed, its text is the blog's business; everything else = error."""
    h = no_selectors(h)
    for w, ctx in _words(visible(BLOGLINK.sub(" ", h))).items():
        # 28.12 intended mentions: the warranty sentence lists the countries with 3 years (Spain, Portugal, Sweden) and the ES scooter page says «only sold in Spain»
        if re.search(r"(?i)portu|portog|португал|πορτογαλ", ctx) or "-es-" in path: continue
        HITS.setdefault((path, w, ctx[:90]), []).append(f"{cc}·{lang}")
    for w, ctx in _words(visible(" ".join(BLOGLINK.findall(h)))).items():
        BLOG.setdefault((path, w, ctx[:90]), []).append(f"{cc}·{lang}")


VERIFIED = {  # facts checked against official sources (rsa.ie, gesetze-im-internet.de eKFV, 18.12.2026): must not drift
    "IE": {"casco": "todos", "reflectante": "siempre"},   # RSA: helmet + hi-vis for ALL e-scooter users from 4-9-2026
    "DE": {"casco": "no"},                                # eKFV: no helmet duty
}


def check_normativa_file():
    import datetime
    for cc, n in NORMA.items():
        if n.get("fiabilidad") == "alta":
            if not str(n.get("fuente", "")).startswith("http") or not n.get("verificado"):
                errs.append(f"normativa.json {cc}: fiabilidad alta sin fuente https o sin fecha «verificado»")
            else:
                age = (datetime.date.today() - datetime.date.fromisoformat(str(n["verificado"])[:10])).days
                if age > 120: warns.append(f"normativa.json {cc}: verificado hace {age} días, revisar la fuente")
    for cc, want in VERIFIED.items():
        for k, v in want.items():
            if NORMA.get(cc, {}).get(k) != v:
                errs.append(f"normativa.json {cc}.{k} = {NORMA.get(cc, {}).get(k)!r}, verificado en fuente oficial: {v!r}")


def check_law_blocks():
    o = session("ES", "es")
    h = page(o, "ES", "es", "/")
    if h is None: return
    ccs = sorted(set(re.findall(r'data-value="([A-Z]{2})"', h)))
    if len(ccs) < 15:
        errs.append(f"SCRIPT CIEGO: solo {len(ccs)} países en el selector de la portada"); return
    b = law_block(h)
    if "DGT" not in b or "Casco: obligatorio siempre" not in b:
        errs.append(f"[país ES · es] portada: el bloque de normas de España no nombra DGT / casco obligatorio: «{b[:120]}»")
    for cc in ccs:
        if cc == "ES": continue
        if cc not in NORMA:
            warns.append(f"país de envío {cc} sin fila en normativa.json"); n = {"casco": "sin_dato", "fiabilidad": "baja"}
        else: n = NORMA[cc]
        h = page(session(cc, "es"), cc, "es", "/")
        if h is None: continue
        b = law_block(h); tag = f"[país {cc} · es] portada, bloque de normas"
        spain_words(h, cc, "es", "/")
        if n["casco"] in ("sin_dato", "sin_datos") or n.get("fiabilidad") == "baja":
            if re.search(r"(?i)obligatori", b): errs.append(f"{tag}: afirma obligatoriedad sin dato fiable: «{b[:140]}»")
            continue
        if not b:
            errs.append(f"{tag}: falta (normativa.json tiene datos de {cc})"); continue
        name = re.search(r'<p class="mp-h2-law__k">\s*([^<·]+?)\s*·', h)
        cname = re.search(r'data-value="%s"[^>]*>(?:\s*<[^>]+>)*\s*([^<]+?)\s*<' % cc, h)
        if "España" in b or "DGT" in b: errs.append(f"{tag}: nombra España/DGT")
        cas = n["casco"]
        exp = f"Casco obligatorio para menores de {cas.split('_')[1]} años" if cas.startswith("menores_") else CASCO[cas]
        want = [exp, REFL[n["reflectante"]], LUCES[n["luces"]]]
        for x in want:
            if x and x not in b: errs.append(f"{tag}: falta «{x}» (normativa.json) · hay: «{b[:160]}»")
        for x in ALL_CLAIMS:
            if x in b and not any(x in y for y in want if y): errs.append(f"{tag}: «{x}» no coincide con normativa.json")


def check_spain_other_langs():
    for lang in (["ru"] if FAST else ["ru", "en", "de", "ar"]):
        o = session("ES", lang)
        h = page(o, "ES", lang, "/")
        if h is not None and "DGT" not in law_block(h):
            errs.append(f"[país ES · {lang}] portada: falta el bloque de normas DGT (el idioma no debe cambiar el contenido del país)")
        h = page(o, "ES", lang, "/products/patinete-niu-kqi-100p-es-gy")
        if h is not None and "DGT" not in visible(h):
            errs.append(f"[país ES · {lang}] patinete versión ES: falta el certificado DGT")


def check_other_countries():
    for cc, lang in (OTHER_FAST if FAST else OTHER):
        o = session(cc, lang)
        for p in PAGES3:
            h = page(o, cc, lang, p)
            if h is None: continue
            spain_words(h, cc, lang, p)
            if "/products/patinete-" in p and "mp-dgt--x" not in h:   # Alex 17.12: note «check your country's requirements» outside Spain
                errs.append(f"[país {cc} · {lang}] {p}: falta la nota «comprueba los requisitos de tu país» (.mp-dgt--x)")


def check_data():
    o = opener(); seen = 0
    for lang in (["es"] if FAST else ALL_LOCS):
        pre = "" if lang == "es" else "/" + lang
        for kind, fields in (("products", ("title", "body_html", "product_type")), ("collections", ("title", "description"))):
            pg = 1
            while pg < 40:
                st, t = get(o, f"{pre}/{kind}.json?limit=250&page={pg}")
                if st != 200:
                    errs.append(f"datos {pre}/{kind}.json página {pg}: HTTP {st}"); break
                items = json.loads(t).get(kind) or []
                if not items: break
                for it in items:
                    seen += 1
                    for f in fields:
                        v = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", it.get(f) or "")))
                        m = DATA.search(v)
                        if m and not (f == "title" and re.search(r"(?i)ninebot serie", v)):
                            errs.append(f"datos [{lang}] {kind}/{it['handle']} ({f}): «{m.group(1)}» … {v[max(0, m.start() - 60): m.end() + 50]} …")
                pg += 1
    if seen < 3000: errs.append(f"SCRIPT CIEGO: solo {seen} productos+colecciones leídos")
    return seen


if __name__ == "__main__":
    t0 = time.time()
    check_normativa_file(); check_law_blocks(); check_spain_other_langs(); check_other_countries(); n = check_data()
    for (p, w, ctx), who in HITS.items():
        errs.append(f"{p}: «{w}» fuera de España en {len(who)} país·idioma ({', '.join(who[:6])}{'…' if len(who) > 6 else ''}) … {ctx} …")
    for (p, w, ctx), who in BLOG.items():
        warns.append(f"{p}: anuncio de artículo del blog con «{w}» fuera de España ({len(who)} país·idioma) … {ctx} …")
    errs = list(dict.fromkeys(errs))
    print(f"# País de envío (T17): {len(errs)} errores, {len(warns)} avisos · {STATS['req']} peticiones, 429: {STATS['429']}, {int(time.time() - t0)} s · datos: {n} · {'copia ' + PREVIEW if PREVIEW else 'tema publicado'}")
    print("\n## Errores"); [print("- " + e) for e in errs[:200]]
    print("\n## Avisos"); [print("- " + w) for w in warns]
    sys.exit(1 if errs else 0)

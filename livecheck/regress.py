#!/usr/bin/env python3
"""regress.py — comprobaciones de regresión nacidas de las auditorías (regla R30).

Cada hallazgo de una auditoría que se puede ver desde fuera tiene aquí una regla.
Las reglas son funciones puras (texto/datos -> lista de (clave, mensaje)), de modo
que se prueban sin red:  python3 regress.py --selftest

Uso:
  python3 regress.py OUTDIR [--scope tema|datos|all] [--langs es,en,de] [--tlangs en,de] [--cache DIR]
                     [--baseline FILE] [--shrink] [--init-baseline]
  PREVIEW=<id tema>  comprueba la copia (solo tiene sentido con --scope tema)
  STORE=https://...  otra dirección de la tienda (pruebas)

Trinquete: lo que ya estaba mal al crear la regla está en regress_baseline.json y
sale como «pendiente conocido» (no bloquea). Todo lo que NO está en esa lista es una
regresión y bloquea (rc=1). --shrink quita de la lista lo ya arreglado: la lista
solo puede encoger.

El teléfono y el correo prohibidos no están escritos aquí (repositorio público):
se comparan por su huella SHA-256.
"""
import sys, os, re, json, time, html, hashlib, collections, urllib.request, urllib.error, urllib.parse, http.cookiejar

STORE = os.environ.get("STORE", "https://tienda.mi-patin.es").rstrip("/")
PREVIEW = os.environ.get("PREVIEW", "").strip()
PAUSE = float(os.environ.get("PAUSE", "0.8"))
LANGS20 = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
UA = "Mozilla/5.0 (X11; Linux x86_64) regress-check"

H_PHONE = "fa4c964ae39f3392ae8ab4cc5d8f323adc4a2b70e3c1cafb348c4cdf8ca4af28"
H_MAIL_OLD = "73151d3e5d0aca10ce401b19e1d19faecdb8232868795914abb8cd31de21f827"
PUBLIC_PHONE = "644040888"


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


# ───────────────────────── utilidades de texto ─────────────────────────
def visible(h):
    """Texto que ve el visitante (sin script/style/template/comentarios)."""
    h = re.sub(r"(?is)<(script|style|template|noscript|svg)\b.*?</\1>", " ", h)
    h = re.sub(r"(?s)<!--.*?-->", " ", h)
    h = re.sub(r"(?s)<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(h)).strip()


def meta(h, name):
    for tag in re.findall(r"(?is)<meta\b[^>]*>", re.sub(r"(?s)<!--.*?-->", " ", h)):
        if re.search(r"(?i)\b(?:name|property)\s*=\s*[\"']?%s(?:[\"'\s/>]|$)" % re.escape(name), tag):
            m = re.search(r"(?is)\bcontent\s*=\s*\"([^\"]*)\"|\bcontent\s*=\s*'([^']*)'|\bcontent\s*=\s*([^\s\"'>]+)", tag)
            if m:
                return html.unescape(m.group(1) or m.group(2) or m.group(3) or "")
    return None


def title_of(h):
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", h)
    return html.unescape(re.sub(r"\s+", " ", m.group(1)).strip()) if m else ""


def ctx(text, m, n=40):
    return text[max(0, m.start() - n): m.end() + n].strip()


def flat(raw):
    """HTML sin comentarios, con entidades y escapes (%40, \\u0040) resueltos."""
    h = re.sub(r"(?s)<!--.*?-->", " ", raw)
    h = html.unescape(h).replace("%40", "@").replace("\\u0040", "@").replace("\u00a0", " ")
    return h


def attr_texts(raw):
    """Textos que el visitante ve o oye fuera del cuerpo: placeholder, alt, aria-label, title, descriptions."""
    h = re.sub(r"(?s)<!--.*?-->", " ", raw)
    h = re.sub(r"(?is)<(script|style|template)\b.*?</\1>", " ", h)
    out = [html.unescape(a or b) for a, b in re.findall(r"(?is)\b(?:placeholder|alt|aria-label|title)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", h)]
    for n in ("description", "og:description"):
        v = meta(raw, n)
        if v:
            out.append(v)
    return " ¦ ".join(x for x in out if x)


H17 = r"(?i)(?<![\d:.,€$])(?:17\s?[:.h]\s?00|17\s?(?:h|horas|uhr|ч)\b|\b5(?:[:.]00)?\s?p\.?\s?m\b)(?!\s?(?:€|eur|mm|cm|kg|v\b|w\b)|\d)"


DESC = {
    "es": r"\b(descuentos?|rebajas?|cup[oó]n(?:es)?|c[oó]digo\s+promocional|(?:recibe|recibir)\s+(?:nuestras\s+)?ofertas|ofertas(?:\s+y\s+novedades)?|promoci[oó]n(?:es)?|black\s+friday)\b",
    "en": r"\b(discounts?|coupons?|promo\s+codes?|special\s+offers|deals)\b",
    "de": r"\b(rabatt\w*|gutschein\w*|sonderangebot\w*)\b",
    "fr": r"\b(r[ée]ductions?|code\s+promo|remises?)\b",
    "it": r"\b(sconti?|codice\s+sconto|coupon)\b",
    "ru": r"(скидк\w+|промокод\w*)",
}


TRES = r"(?i)(?<![\d.,])(3|36)(?![\d.,]\d)|\b(tres|drei|three|trois|tre|três|tri|три|trzy|üç|drie|τρία|három|trei)\b"


CERRADOS = r"(?i)(canar\w*|kanar\w*|ceuta|melill?a|канар\w*|сеут\w*|мелиль\w*|κανάρι\w*|καναρ\w*|θέουτα|μελίγια|الكناري|سبتة|مليلية)"


def ltags(p):
    return {x.lower() for x in tags(p)}


G1_AVISO = r"(?i)(superen|superan|superar|exced\w+|m[aá]s\s+de|por\s+encima\s+de|hasta|[ií]ndice|no\s+usar)\W+(?:\w+\W+){0,3}$"


AJENO_OK = r"(?i)(tipo\s+(?:de\s+)?autom[oó]vil|v[aá]lvula\s+(?:de\s+)?(?:coche|autom[oó]vil|moto)|ante\s+(?:los\s+)?(?:autom[oó]viles|coches)|motocicletas?\s+el[eé]ctricas?|(?:coches|autom[oó]viles|motos)\s+(?:te\s+)?(?:vean|ven))"


B2B_OK = r"(?i)(talleres?\s+especializad\w+|en\s+un\s+taller|acud\w+\s+a\s+un\s+taller)"


RUEDA_TAGS = {"sub:neumatico", "sub:camara", "sub:rueda-maciza", "tipo:ruedas", "tipo:neumaticos"}


VOCAL = set("aeiou")


TIPO_INTL = {"motor", "led", "bms", "display", "kit", "gps", "usb", "set"}


def has_safety(h):
    h = re.sub(r"(?s)<!--.*?-->", " ", h)
    for m in re.finditer(r"(?is)<(\w+)\b([^>]*\bclass\s*=\s*[\"'][^\"']*\bmp-safety\b[^\"']*[\"'][^>]*)>(.*?)</\1>", h):
        if re.search(r"(?i)display\s*:\s*none|\bhidden\b", m.group(2)):
            continue
        if len(visible(m.group(3))) >= 20:
            return True
    return False


LEY_ES = r"(?i)\bDGT\b|\bДГТ\b|Direcci[oó]n General de Tr[aá]fico|\b(in Spanien|in Spain|en Espagne|in Spagna|em Espanha|in Spanje|w Hiszpanii|в Испании|в Іспанії|i Spanien|i Spania|İspanya'da|ve Španělsku|în Spania|в Испания|u Španjolskoj|στην Ισπανία|Spanyolországban|في إسبانيا)\b"


MENU_RX = r"(?i)men[uúü]\s+(?:de\s+)?\W{0,2}compatibles"


RAPIDO_RX = r"(?i)(?:los\s+cargadores\s+son|el\s+cargador\s+es)\s+lo\s+que\s+(?:enviamos|sale|mandamos)\s+m[aá]s\s+r[aá]pido|cargadores\s+con\s+entrega\s+en\s+24\s?h|solo\s+(?:los\s+)?cargadores\s+(?:en|llegan\s+en)\s+24\s?h"


# ───────────────────────── reglas de PÁGINA ─────────────────────────
# firma: rule(url, lang, raw_html) -> [(clave, mensaje)]

def r_telefono(url, lang, raw):
    """independiente M2, seo P0-1, R27: el teléfono personal no puede estar publicado."""
    h = flat(raw)
    for text in (h, re.sub(r"(?s)<[^>]+>", "", h)):
        for m in re.finditer(r"\d(?:[\s.\-/()]{0,3}\d){8,}", text):
            d = re.sub(r"\D", "", m.group(0))
            cand = [d] if len(d) == 9 else [d[2:]] if len(d) == 11 and d.startswith("34") else [d[4:]] if len(d) == 13 and d.startswith("0034") else []
            if any(sha(x) == H_PHONE for x in cand):
                return [("tel", "teléfono personal prohibido publicado")]
    return []


def r_correo(url, lang, raw):
    """seo P0-3, lógica 3, R28: un solo correo; el antiguo no puede aparecer."""
    h = flat(raw)
    for text in (h, re.sub(r"(?s)<[^>]+>", "", h)):
        for m in re.finditer(r"([A-Za-z0-9._%+\-]+)@([A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+)", text):
            loc, dom = m.group(1).lower().split("."), m.group(2).lower().split(".")
            for i in range(len(loc)):                      # «E-mail.usuario@…» pegado por delante
                for j in range(2, len(dom) + 1):           # «…dominio.com.Los pedidos» pegado por detrás
                    if sha(".".join(loc[i:]) + "@" + ".".join(dom[:j])) == H_MAIL_OLD:
                        return [("mail", "correo antiguo (…shop1@) publicado")]
    return []


def r_hora_corte(url, lang, raw):
    """independiente M3, analista M0, R29: corte 12:00; «17:00» no puede prometerse (texto, campos, FAQ en JSON-LD)."""
    ld = " ¦ ".join(re.findall(r"(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>", raw))
    t = visible(raw) + " ¦ " + attr_texts(raw) + " ¦ " + ld
    out, seen = [], set()
    for m in re.finditer(H17, t):
        if re.search(r"(?:€|eur)\s?$", t[max(0, m.start() - 4):m.start()], re.I) or re.search(r"\d{1,2}[:.]\d\d\s?[–\-—a]\s?$", t[max(0, m.start() - 9):m.start()]):
            continue                                        # precio «€17.00» u horario «10:00–17:00»
        c = re.sub(r"\d+", "#", ctx(t, m, 25).lower())
        k = "17-" + sha(c)[:6]
        if k not in seen:
            seen.add(k)
            out.append((k, "hora de corte 17:00 (debe ser 12:00): «%s»" % ctx(t, m, 50)))
    return out


def r_liquid(url, lang, raw):
    """contenido P3: código de plantilla visible ({{amount_with_comma_separator}})."""
    t = visible(raw) + " ¦ " + attr_texts(raw)
    out, seen = [], set()
    for m in re.finditer(r"\{\{[^{}]{1,200}\}\}|\{%[^{}]{1,200}%\}", t):
        k = "liquid-" + sha(m.group(0))[:6]
        if k not in seen:
            seen.add(k)
            out.append((k, "código de plantilla visible: «%s»" % m.group(0)[:80]))
    return out


def r_talleres(url, lang, raw):
    """T2 / W5: en la Tienda no hay WhatsApp ni enlaces al sitio del taller."""
    out = []
    h = re.sub(r"(?s)<!--.*?-->", " ", raw)
    if re.search(r"(?i)href\s*=\s*[\"']?\s*(?:(?:https?:)?//(?:wa\.me|(?:api|web|chat)\.whatsapp\.com)|whatsapp:)", h):
        out.append(("wa", "enlace de WhatsApp"))
    elif re.search(r"(?i)\bwhats\s?app\b", visible(raw)):
        out.append(("wa-texto", "se menciona WhatsApp"))
    if re.search(r"(?i)href\s*=\s*[\"']?\s*(?:https?:)?//(?:www\.)?mi-patin\.es(?:[/\"'?#\s>]|$)", h):
        out.append(("taller", "enlace al sitio del taller mi-patin.es"))
    return out


def r_noindex(url, lang, raw):
    """seo S1: /policies/*, /cart y /apps/withdrawal no deben indexarse."""
    if not re.search(r"/(policies/|cart/?(?:$|\?)|apps/withdrawal)", url):
        return []
    rob = meta(raw, "robots") or ""
    return [] if "noindex" in rob.lower() else [("noindex", "página indexable (falta noindex)")]


def r_og_https(url, lang, raw):
    """seo S9: og:image por https."""
    h = re.sub(r"(?s)<!--.*?-->", " ", raw)
    for tag in re.findall(r"(?is)<meta\b[^>]*>", h):
        if re.search(r"(?i)\bproperty\s*=\s*[\"']?og:image(?::url)?[\"'\s>]", tag):
            m = re.search(r"(?is)\bcontent\s*=\s*[\"']?\s*([^\"'\s>]+)", tag)
            if m and not m.group(1).lower().startswith("https://"):
                return [("og", "og:image sin https: %s" % m.group(1)[:60])]
    return []


def r_page2(url, lang, raw):
    """seo S5: «Page 2» en inglés en una página que no es inglesa (en francés «Page» es correcto)."""
    if lang in ("en", "fr") or "page=" not in url:
        return []
    t = title_of(raw).replace("\u00a0", " ")
    return [("page", "título con «Page N» sin traducir: «%s»" % t[:90])] if re.search(r"(?i)\bpage\s?\d", t) else []


def r_descuento(url, lang, raw):
    """independiente m11, analista M7: no hay descuentos; no hablar de ellos (texto y campos)."""
    pat = DESC.get(lang)
    if not pat:
        return []
    t = visible(raw) + " ¦ " + attr_texts(raw)
    out, seen = [], set()
    for m in re.finditer("(?i)" + pat, t):
        k = "desc-" + sha(m.group(0).lower())[:6]
        if k not in seen:
            seen.add(k)
            out.append((k, "se habla de descuentos/ofertas: «%s»" % ctx(t, m, 30)))
    return out


GAR = r"(?i)(garant[ií]as?\b|\w*garantie\w*|warrant\w+|guarantee\w*|garanzi\w+|garanti(?!z)\w*|гаранті\w*|gwarancj\w*|гаранти\w*|гаранці\w*|гаранци\w*|záru[kc]\w*|εγγύησ\w*|jamstv\w*|jótállás\w*|garanci\w*|ضمان)"
GAR_OK = r"(?i)(legal|gesetzlich|gewährleistung|l[ée]gale|statutory|ustawow|rękojmi|законн|wettelijk|lovpligtig|lovfestet|zákonn|νόμιμ|törvény|szavatoss|yasal|lagstadgad|reklamationsrätt|юридичн|legală|законов|zakonsk|قانوني)"


def r_garantia_legal(url, lang, raw):
    """23.12 (Alex R47, «убирай legal»): «3 años de garantía» NO debe llevar «legal» al lado (antes de 23.12 era al revés)."""
    out = []
    for name in ("description", "og:description"):
        d = meta(raw, name) or ""
        for m in re.finditer(GAR, d):
            w = d[max(0, m.start() - 45): m.end() + 45]
            if re.search(TRES, w) and re.search(GAR_OK, w):
                out.append(("gar", "description promete «garantía 3» CON «legal»: «%s»" % w.strip()[:110]))
                return out
    return out


def r_destinos(url, lang, raw):
    """independiente m10, seo L8: destinos cerrados (Canarias, Ceuta, Melilla) con precio."""
    if not re.search(r"envio|shipping", url):
        return []
    out, seen = [], set()
    h = re.sub(r"(?s)<!--.*?-->", " ", raw)
    for row in re.findall(r"(?is)<tr\b.*?</tr>|<li\b.*?</li>", h):
        t = visible(row)
        m = re.search(CERRADOS, t)
        if not m or re.search(r"(?i)\b(no|sin|not|nicht|non|except\w*|salvo|kein\w*)\b[^.]{0,25}" + CERRADOS[4:], t):
            continue
        if re.search(r"\d\s?(?:€|eur)|(?:€|eur)\s?\d|\b\d{1,3}[.,]\d{2}\b", t, re.I):
            k = sha(m.group(0).lower())[:6]
            if k not in seen:
                seen.add(k)
                out.append((k, "destino cerrado con precio en la tabla: «%s»" % t[:80]))
    return out


def r_contacto(url, lang, raw):
    """seo L10: la página de contacto da correo y teléfono público."""
    if not url.split("?")[0].rstrip("/").endswith("/pages/contact"):
        return []
    out = []
    h = flat(raw)
    body = re.sub(r"(?is)<(script|style|template)\b.*?</\1>", " ", h)
    t = visible(raw)
    tels = [re.sub(r"\D", "", x) for x in re.findall(r"\d(?:[\s.\-]{0,2}\d){8,12}", t)] + \
           [re.sub(r"\D", "", x) for x in re.findall(r"(?i)href\s*=\s*[\"']?tel:([+\d\s.\-]+)", body)]
    if not any(x.endswith(PUBLIC_PHONE) for x in tels):
        out.append(("sin-tel", "contacto sin teléfono público"))
    if not re.search(r"(?i)href\s*=\s*[\"']?mailto:", body) and not re.search(r"[\w.+\-]+@[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.(?:com|es|eu|net|org)\b", t, re.I):
        out.append(("sin-mail", "contacto sin correo"))
    return out


def r_menu_texto(url, lang, raw):
    """lógica 4, visual 17: el texto remite al menú «Compatibles» y la cabecera ya no tiene ese punto."""
    if lang != "es":
        return []
    head = re.search(r"(?is)<header\b.*?</header>", raw)
    if head and re.search(r">\s*Compatibles\s*<", head.group(0)):
        return []
    body = raw.replace(head.group(0), " ") if head else raw
    t = visible(body) + " ¦ " + " ¦ ".join(re.findall(r"(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>", raw))
    m = re.search(MENU_RX, t)
    return [("menu", "remite al menú «Compatibles», que no está en la cabecera: «%s»" % ctx(t, m, 40))] if m else []


def r_cookies(url, lang, raw):
    """visual 4: la política de cookies remite al enlace «Configurar cookies» del pie; el enlace tiene que existir."""
    if "/pages/politica-de-cookies" not in url:
        return []
    foot = re.search(r"(?is)<footer\b.*?</footer>", raw)
    main = raw.replace(foot.group(0), " ") if foot else raw
    if re.search(r"(?i)configurar\s+cookies", visible(main)) and not (foot and re.search(r"(?is)<(a|button)\b[^>]*>(?:(?!</\1>).)*configurar\s+cookies", foot.group(0))):
        return [("cookies", "la política remite a «Configurar cookies» del pie y ese enlace no existe")]
    return []


PAGE_RULES = collections.OrderedDict([
    ("telefono", r_telefono), ("correo", r_correo), ("hora-corte", r_hora_corte), ("liquid", r_liquid),
    ("talleres", r_talleres), ("noindex", r_noindex), ("og-https", r_og_https), ("page-2", r_page2),
    ("descuento", r_descuento), ("garantia-legal", r_garantia_legal), ("destinos", r_destinos),
    ("contacto", r_contacto), ("menu-texto", r_menu_texto), ("cookies-enlace", r_cookies),
])

# ───────────────────────── reglas de PRODUCTO (catálogo ES) ─────────────────────────
# firma: rule(p) -> [(clave, mensaje)]   p = objeto de /products.json

def tags(p):
    t = p.get("tags") or []
    return [x.strip() for x in (t.split(",") if isinstance(t, str) else t) if x.strip()]


def desc(p):
    return visible(p.get("body_html") or "")


def is_vehicle(p):
    """Patinete o bicicleta completos (no un recambio)."""
    t, h, pt = p.get("title", ""), p.get("handle", ""), p.get("product_type", "")
    if re.match(r"(?i)\s*(patinete|bicicleta|fat\s?bike|e-?bike)\b", t) or re.match(r"patinete-|bicicleta-", h):
        return True
    if re.search(r"(?i)\bbicicletas?\b|\bpatinetes?\s+el[eé]ctricos?\b|\be-?bikes?\b", pt):
        return True
    return bool(re.search(r"(?i)\s-\s(fat\s?bike|mtb|e-?bike|urban\s?bike|city\s?bike|trekking)\b", t))


G1_PAT = [
    r"desactivar?\s+(?:la\s+|el\s+)?limita(?:ci|dor)", r"(?:quitar|eliminar|anular|saltar(?:se)?|retirar)\s+(?:el\s+|la\s+)?limita(?:dor|ci)",
    r"deslimit", r"sin\s+l[ií]mit\w+\s+de\s+velocidad", r"desbloque\w+\s+(?:de\s+)?(?:la\s+)?velocidad",
    r"reprogramaci[oó]n\s+del\s+firmware", r"firmware\s+modificado", r"aumenta\w*\s+la\s+velocidad\s+m[aá]xima",
]


def p_g1(p):
    """contenido 4, G1: nada que quite el límite de velocidad; piezas configuradas a más de 25 km/h."""
    t = p.get("title", "") + " " + desc(p)
    out = []
    for pat in G1_PAT:
        m = re.search("(?i)" + pat, t)
        if m:
            out.append(("frase", "G1: «%s»" % ctx(t, m, 30)))
            break
    for m in re.finditer(r"(?i)(\d{2,3})\s?(?:km\s?/?\s?h\b|kil[oó]metros\s+por\s+hora)", t):
        if int(m.group(1)) > 25 and not re.search(G1_AVISO, t[max(0, m.start() - 40):m.start()]):
            out.append(("kmh", "G1: velocidad > 25 km/h: «%s»" % ctx(t, m, 30)))
            break
    return out


def p_vehiculo_accesorio(p):
    """contenido 5, lógica 12: patinetes/bicis no son «accesorios» ni tienen la marca como tipo."""
    if not is_vehicle(p):
        return []
    out = []
    pt = p.get("product_type", "").strip().lower()
    if "tipo:accesorios" in ltags(p) or pt == "accesorios":
        out.append(("tipo-tag", "vehículo clasificado como accesorio"))
    if pt and pt == p.get("vendor", "").strip().lower():
        out.append(("tipo", "tipo de producto = marca («%s»)" % p.get("product_type")))
    return out


def p_descripcion(p):
    """contenido 6: producto publicado sin descripción (≥ 200 caracteres)."""
    n = len(desc(p))
    return [("corta", "descripción de %d caracteres (mín. 200)" % n)] if n < 200 else []


def p_garantia_plazo(p):
    """contenido 9: «garantía de 1 año» contradice los 3 años legales."""
    t = desc(p)
    N = r"(\d{1,2}|un|una|dos|seis|doce)"
    for m in re.finditer(r"(?i)garant[ií]a\b[^.;\n]{0,25}?\b%s\s+(a[ñn]os?|mes(?:es)?)\b|\b%s\s+(a[ñn]os?|mes(?:es)?)\s+de\s+garant" % (N, N), t):
        n, u = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        v = {"un": 1, "una": 1, "dos": 2, "seis": 6, "doce": 12}.get(n.lower()) or int(n)
        meses = v * 12 if u.lower().startswith("a") else v
        if meses < 36:
            return [("plazo", "plazo de garantía distinto de 3 años: «%s»" % ctx(t, m, 20))]
    return []


def p_handle(p):
    """independiente m12, contenido P3: «mi-patin-tienda» dentro de la dirección del producto."""
    return [("handle", "dirección con «mi-patin-tienda»")] if "mi-patin-tienda" in p.get("handle", "") else []


def p_precio(p):
    """contenido P3: precios terminan en ,95 (excepto vehículos)."""
    if is_vehicle(p):
        return []
    out = []
    for v in p.get("variants") or []:
        pr = str(v.get("price", ""))
        if pr and not pr.endswith(".95"):
            out.append(("precio", "precio %s no termina en ,95" % pr))
            break
    return out


def p_titulo(p):
    """contenido 13: títulos en MAYÚSCULAS, con «SMG» o que empiezan en minúscula."""
    t = p.get("title", "").strip()
    letters = [c for c in t if c.isalpha()]
    out = []
    if len(letters) >= 10 and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        out.append(("mayus", "título en mayúsculas: «%s»" % t[:60]))
    elif re.search(r"\bSMG\b", t):
        out.append(("smg", "título con abreviatura SMG: «%s»" % t[:60]))
    if t[:1].isalpha() and t[:1].islower():
        out.append(("minus", "título empieza en minúscula: «%s»" % t[:60]))
    return out


LINEAS_CASCO = {"urban", "sport", "style", "infantiles"}


def p_tipo_linea(p):
    """contenido 12: tipo de producto = línea del casco (Urban/Sport/Style), no «Casco»."""
    return [("tipo", "tipo de producto «%s» es una línea, no un tipo" % p.get("product_type"))] \
        if p.get("product_type", "").strip().lower() in LINEAS_CASCO else []


AJENO = r"(?i)\b(n[aá]utic\w+|acu[aá]tic\w+|embarcaci\w+|motociclet\w+|motos?|coches?|autom[oó]vil(?:es)?|maquinaria\s+industrial|entornos?\s+industrial\w*|uso\s+industrial|equipos?\s+de\s+audio|tractor\w*)\b"
B2B = r"(?i)\b(talleres|tiendas\s+de\s+repuestos|distribuidor(?:es)?|mayoristas?|tu\s+negocio|flotas?(?:\s+de\s+\w+)?|operadores)\b"


def p_texto_ajeno(p):
    """contenido 8, lógica 7: descripción de otro sector, de otra categoría o frases para empresas."""
    t = desc(p)
    out = []
    for m in re.finditer(AJENO, t):
        if not re.search(AJENO_OK, t[max(0, m.start() - 30): m.end() + 30]):
            out.append(("ajeno", "descripción de otro sector: «%s»" % ctx(t, m, 30)))
            break
    for m in re.finditer(B2B, t):
        if not re.search(B2B_OK, t[max(0, m.start() - 20): m.end() + 20]):
            out.append(("b2b", "frase para empresas: «%s»" % ctx(t, m, 30)))
            break
    m = re.search(r"(?i)resistente:\s+(?:este\s+)?neum[aá]tico", t)
    if m and not (RUEDA_TAGS & ltags(p)) and not re.search(r"(?i)neum[aá]tico|rueda|cubierta", p.get("title", "")):
        out.append(("plantilla", "plantilla de neumático en un producto que no lo es: «%s»" % ctx(t, m, 30)))
    return out


def p_pack(p):
    """T16: ni packs al por mayor (≥3 uds) ni matrículas DGT."""
    t = p.get("title", "")
    out = []
    for m in re.finditer(r"(?i)\b(?:pack|lote|caja|juego|set)\s*(?:de\s+)?(\d{1,3})(?![\d.,]|\s?(?:v\b|w\b|a\b|ah\b|mm|cm|\"|”|''|pulgadas|x\s?\d|piezas))|\b(\d{1,3})\s?(?:pcs|uds?\b\.?|unid\w*|juegos|pares)|^\s*(\d{1,3})\s?x\s+(?=[A-Za-zÁÉÍÓÚáéíóú])", t):
        n = int(m.group(1) or m.group(2) or m.group(3))
        if n >= 3:
            out.append(("pack", "pack al por mayor: «%s»" % t[:60]))
            break
    if re.search(r"(?i)\bmatr[ií]culas?\b|\bplaca\s+identificativa", t) and not re.match(r"(?i)\s*(soporte|porta\w*|luz|tornill\w+|embellecedor)\b", t):
        out.append(("matricula", "matrícula a la venta: «%s»" % t[:60]))
    return out


PRODUCT_RULES = collections.OrderedDict([
    ("g1", p_g1), ("vehiculo-accesorio", p_vehiculo_accesorio), ("descripcion", p_descripcion),
    ("garantia-plazo", p_garantia_plazo), ("handle", p_handle), ("precio-95", p_precio),
    ("titulo-estilo", p_titulo), ("tipo-linea", p_tipo_linea), ("texto-ajeno", p_texto_ajeno),
    ("pack-mayorista", p_pack),
])

# ───────────────────────── reglas de CATÁLOGO (todos los productos a la vez) ─────────────────────────
# firma: rule(products) -> [(clave, mensaje)]

def volt_class(title):
    """Clase de batería (24/36/48/52/60/72 V) de un cargador según su título, o None."""
    t = title.replace(",", ".")
    vs = [float(x) for x in re.findall(r"(?i)(?<![\d.x])(\d{2}(?:\.\d{1,2})?)\s?v(?:olt\w*)?(?![a-z])", t)]
    if not vs:
        return None
    sal = re.search(r"(?i)salida\s+(\d{2}(?:\.\d{1,2})?)\s?v", t)
    out_v = float(sal.group(1)) if sal else None
    NOM = (24, 36, 48, 52, 60, 72)

    def from_out(v):
        for lo, hi, n in ((24.1, 30, 24), (40, 43.9, 36), (50, 55.5, 48), (57.5, 59.5, 52), (61.5, 64.5, 54), (66, 68.5, 60), (82, 85, 72)):
            if lo <= v <= hi:
                return n
        return None
    if out_v is not None and from_out(out_v):
        return from_out(out_v)
    for v in vs:
        if from_out(v):
            return from_out(v)
    for v in vs:
        if v in NOM:
            return int(v)
    return None


def models(p):
    return [t[7:].strip() for t in tags(p) if t.lower().startswith("modelo:") and t[7:].strip()]


def c_cargador_voltaje(ps):
    """independiente M1: los cargadores «compatibles» con un modelo son todos de la misma clase de voltaje."""
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    name = {}
    for p in ps:
        if "tipo:cargadores" not in ltags(p) and not re.match(r"(?i)\s*cargador\b", p.get("title", "")):
            continue
        if not re.search(r"(?i)\bcargador", p.get("title", "")):
            continue
        c = volt_class(p["title"])
        if c:
            for m in models(p):
                name.setdefault(m.lower(), m)
                by[m.lower()][c].append(p["handle"])
    out = []
    for m, d in sorted(by.items()):
        if len(d) > 1:
            out.append((name[m], "modelo «%s» con cargadores de %s V (p. ej. %s)" % (
                name[m], "/".join(str(k) for k in sorted(d)), ", ".join(v[0] for k, v in sorted(d.items())))))
    return out


def tyre_inch(title):
    """Diámetro en pulgadas de un neumático/cámara según su título, o None (medidas métricas 90/65-6,5: None)."""
    t = title.replace(",", ".")
    if re.search(r"\d{2,3}\s?/\s?\d{2,3}", t):
        m = re.search(r"(?i)(?<![\d./])(\d{1,2}(?:\.\d{1,2})?)\s?(?:x|×)\s?\d(?:\.\d+)?(?![\d/])", t)
        return float(m.group(1)) if m and 6 <= float(m.group(1)) <= 16 else None
    m = re.search(r"(?<![\d.])(\d{1,2})\s+1/2\s?(?:x|×|\"|”|pulgadas)", t, re.I)
    if m and 4 <= int(m.group(1)) <= 16:
        return int(m.group(1)) + 0.5
    m = re.search(r"(?i)(?<![\d.])(\d{1,2}(?:\.\d{1,2})?)\s?(?:x|×)\s?\d", t)
    if m and 4 <= float(m.group(1)) <= 16:
        return float(m.group(1))
    m = re.search(r"(?i)(?<![\d.])(\d{1,2}(?:\.\d{1,2})?)\s?(?:pulgadas|\"|”|'')", t)
    if m and 4 <= float(m.group(1)) <= 16:
        return float(m.group(1))
    return None


def c_neumatico_medida(ps):
    """independiente M5: un modelo no puede tener neumáticos de 8,5" y de 10" a la vez."""
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for p in ps:
        tg = tags(p)
        if not ({"sub:neumatico", "sub:camara", "sub:rueda-maciza"} & set(tg)):
            continue
        d = tyre_inch(p.get("title", ""))
        if d:
            for m in models(p):
                by[m][d].append(p["handle"])
    out = []
    for m, d in sorted(by.items()):
        if max(d) - min(d) >= 1.5:
            out.append((m, "modelo «%s» con ruedas de %s pulgadas" % (m, " / ".join("%g" % k for k in sorted(d)))))
    return out


MAX_MODELOS_FRENO = 40


def c_pastilla_generica(ps):
    """independiente M4, lógica 14: pastilla/zapata «compatible» con ≥40 modelos = compatibilidad al por mayor."""
    out = []
    for p in ps:
        lt = ltags(p)
        if ("sub:pastilla" in lt or "sub:zapata" in lt or re.match(r"(?i)\s*(pastillas?|zapatas?)\b", p.get("title", ""))) and len(models(p)) >= MAX_MODELOS_FRENO:
            out.append((p["handle"], "/products/%s: pastilla marcada para %d modelos (disco/tambor sin distinguir)" % (p["handle"], len(models(p)))))
    return out


TAG_OK = re.compile(r"(?i)^(modelo|tipo|sub|grupo|catalogo|color|marca|talla|voltaje):\s*\S|^(nuevo|estilo|mp-pendiente|mp-oculto)$")


def c_etiquetas(ps):
    """contenido 10/13, lógica 11: etiquetas rotas («5 Phoenix») o del proveedor («ewheel») públicas."""
    cnt = collections.Counter(t for p in ps for t in tags(p) if not TAG_OK.search(t) or "ewheel" in t.lower())
    out = [(t, "etiqueta fuera del esquema «%s» en %d productos" % (t, n)) for t, n in sorted(cnt.items())]
    n = sum(1 for p in ps if "ewheel" in (p.get("vendor") or "").lower())
    if n:
        out.append(("vendor:ewheel", "marca (vendor) «eWheel» pública en %d productos" % n))
    return out


def norm_model(m):
    return re.sub(r"[^a-z0-9+]", "", m.lower())


def one_edit(a, b):
    """True si a y b difieren en UNA vocal (cambiada, sobrante o dos letras vecinas cruzadas): errata probable.
    Una consonante o cifra distinta (G3/T3, D40/M40, G30E/G30LE) son modelos reales."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    lo, hi = (a, b) if len(a) <= len(b) else (b, a)
    k = next((n for n in range(len(lo)) if lo[n] != hi[n]), len(lo))
    if len(lo) == len(hi):
        if lo[k + 1:] == hi[k + 1:]:
            return lo[k] in VOCAL and hi[k] in VOCAL
        return k + 1 < len(lo) and lo[k] == hi[k + 1] and lo[k + 1] == hi[k] and lo[k + 2:] == hi[k + 2:] and lo[k].isalpha() and lo[k + 1].isalpha()
    return k < len(lo) and hi[k + 1:] == lo[k:] and hi[k] in VOCAL and k > 0


def c_modelos_duplicados(ps):
    """contenido 11, lógica 10: el mismo modelo escrito de dos formas (Seria/Serie, Achilles/Achilleus)."""
    names = sorted({m for p in ps for m in models(p)})
    by = collections.defaultdict(list)
    for n in names:
        by[norm_model(n)].append(n)
    out = [(k, "mismo modelo con dos escrituras: %s" % " | ".join(v)) for k, v in sorted(by.items()) if len(v) > 1]
    keys = sorted(by)
    bare = {k: k.replace("+", "") for k in keys}
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if min(len(bare[a]), len(bare[b])) >= 6 and one_edit(bare[a], bare[b]):
                out.append((a + "~" + b, "modelos casi iguales (¿errata?): %s | %s" % (by[a][0], by[b][0])))
    return out


CATALOG_RULES = collections.OrderedDict([
    ("cargador-voltaje", c_cargador_voltaje), ("neumatico-medida", c_neumatico_medida),
    ("pastilla-generica", c_pastilla_generica), ("etiquetas", c_etiquetas),
    ("modelos-duplicados", c_modelos_duplicados),
])

# ───────────────────────── reglas de TRADUCCIÓN de productos ─────────────────────────

def nums(title):
    """Cifras de un título (medidas, voltajes, cantidades, referencias), normalizadas: 2,50 = 2.5 ; 1.000 = 1000."""
    t = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", title.replace(",", "."))
    out = collections.Counter()
    for x in re.findall(r"\d+(?:\.\d+)?", t):
        out["%g" % float(x) if "." in x else x.lstrip("0") or "0"] += 1
    return out


def t_titulo(es, tr, lang):
    """seo P0-2: el título traducido conserva cifras, cantidades, medidas y referencias del español."""
    a, b = nums(es.get("title", "")), nums(tr.get("title", ""))
    miss = sorted((a - b).elements())
    extra = sorted((b - a).elements())
    ra = set(re.findall(r"\b[A-Z]{1,4}\d{2,}(?:-[A-Z0-9]+)?\b", es.get("title", "")))
    rb = set(re.findall(r"\b[A-Z]{1,4}\d{2,}(?:-[A-Z0-9]+)?\b", tr.get("title", "")))
    if miss or extra or ra != rb:
        return [("cifras", "[%s] cifras o referencias distintas del español (faltan %s, sobran %s): «%s» ↔ «%s»" % (
            lang, ",".join(miss + sorted(ra - rb)) or "—", ",".join(extra + sorted(rb - ra)) or "—", es.get("title", "")[:50], tr.get("title", "")[:50]))]
    return []


ES_WORDS = r"(?i)\b(pastillas?|discos?|recambios|frenos?|neum[aá]ticos?|c[aá]maras?|ruedas?|cargador(?:es)?|bater[ií]as?|guardabarros|caballete|maneta|tornillos?|cables?\s+de|y\s+accesorios|embellecedor|tapa\s+y|soporte|luces|pantalla|acelerador|controladora|manillar|puños|timbre|casco|chaleco|bolsas?|candados?|herramientas?)\b"


def t_tipo(es, tr, lang):
    """seo T1: el tipo de producto (filtro «Tipo de producto») está traducido."""
    a, b = es.get("product_type", "").strip(), tr.get("product_type", "").strip()
    if lang == "es" or not a or a.lower() != b.lower():
        return []
    if a.lower() == (es.get("vendor") or "").strip().lower() or a.lower() in TIPO_INTL or not re.search(r"[a-záéíóúñ]{3}", a):
        return []
    return [("tipo", "[%s] tipo de producto sin traducir: «%s»" % (lang, a))]


TRANS_RULES = collections.OrderedDict([("titulo-traduccion", t_titulo), ("tipo-traduccion", t_tipo)])

# ───────────────────────── reglas de BLOG ─────────────────────────
# entrada = {"id","url","title","html"} ; feeds = {lang: [entradas en el mismo orden que es]}
RIESGO = r"(?i)\b(bater[ií]as?|bms|cargador(?:es)?|cargar|carga\b|frenos?|pastillas?|controladoras?|battery|batteries|chargers?|charging|brakes?|controllers?)\b"


def b_links(entry, lang, handles):
    """contenido 2: enlaces de artículos a productos que no existen (packs borrados)."""
    out = []
    for h in sorted(set(re.findall(r"/products/([a-z0-9][a-z0-9\-]*)", entry["html"]))):
        if h not in handles:
            out.append((h, "[%s] enlace a producto inexistente /products/%s" % (lang, h)))
    return out


def b_seguridad(entry, lang, es_entry):
    """contenido 3 (regla 2b): bloque de seguridad en todo artículo de batería/BMS/carga/frenos (según título y secciones del español)."""
    heads = " ".join(visible(x) for x in re.findall(r"(?is)<h[23]\b.*?</h[23]>", es_entry["html"]))
    if re.search(RIESGO, es_entry["title"] + " " + heads) and not has_safety(entry["html"]):
        return [("seguridad", "[%s] artículo de riesgo sin bloque de seguridad" % lang)]
    return []


def b_estructura(entry, lang, es_entry):
    """contenido 1: la traducción tiene las mismas tablas, filas y secciones que el español (versión vieja o cortada)."""
    out = []
    for tag, name in (("table", "tablas"), ("tr", "filas de tabla"), ("h2", "secciones h2")):
        a = len(re.findall(r"(?i)<%s\b" % tag, es_entry["html"]))
        b = len(re.findall(r"(?i)<%s\b" % tag, entry["html"]))
        if a != b:
            out.append((tag, "[%s] %s: %d en español, %d en la traducción (¿versión antigua?)" % (lang, name, a, b)))
    la, lb = len(visible(es_entry["html"])), len(visible(entry["html"]))
    if la > 600 and lb < 0.45 * la:
        out.append(("corto", "[%s] texto de %d caracteres frente a %d en español (¿cortado?)" % (lang, lb, la)))
    if lang != "es" and la > 200 and visible(entry["html"]) == visible(es_entry["html"]):
        out.append(("igual", "[%s] texto idéntico al español (sin traducir)" % lang))
    return out


def b_ley_es(entry, lang, es_entry=None):
    """contenido 1/7, T17: en otros idiomas el artículo no puede dar la norma española como si fuera la del lector."""
    if lang == "es":
        return []
    t = visible(entry["html"])
    out, seen = [], set()
    for m in re.finditer(LEY_ES, t):
        k = "es-" + sha(m.group(0).lower())[:5]
        if k not in seen:
            seen.add(k)
            out.append((k, "[%s] norma española en un artículo no español: «%s»" % (lang, ctx(t, m, 40))))
    return out


def b_menu(entry, lang, menu_has_compatibles, es_entry=None):
    """lógica 4: el texto manda al menú «Compatibles», que ya no existe (traducciones: según el artículo español)."""
    if menu_has_compatibles:
        return []
    src = es_entry if es_entry is not None else entry
    if re.search(MENU_RX, visible(src["html"])):
        return [("menu", "[%s] remite al menú «Compatibles», que no está en la cabecera" % lang)]
    return []


def b_prioridad(entry, lang, es_entry=None):
    """contenido 14, regla «24 h = todos los productos»: los cargadores no son «lo más rápido» (traducciones: según el español)."""
    src = es_entry if es_entry is not None else entry
    if re.search(RAPIDO_RX, visible(src["html"])):
        return [("carg", "[%s] «los cargadores son lo que enviamos más rápido»" % lang)]
    return []


BLOG_IDS = ["articulo-enlaces", "articulo-seguridad", "articulo-estructura", "articulo-ley-es", "articulo-menu", "articulo-24h"]

# ───────────────────────── reglas con varias peticiones (tarjetas, país, recomendaciones, kit) ─────────────────────────

def soldout_cards(raw):
    """Direcciones de los productos cuya tarjeta dice «Agotado» en una página."""
    out = []
    for chunk in re.split(r"(?i)<product-card\b", re.sub(r"(?s)<!--.*?-->", " ", raw))[1:]:
        chunk = chunk.split("</product-card>")[0]
        if re.search(r"class\s*=\s*[\"'][^\"']*\bmp-stk--out\b", chunk):
            hs = handles_in(chunk)
            if hs and hs[0] not in out:
                out.append(hs[0])
    return out


def r_agotado(url, raw, available):
    """visual 2: tarjeta «Agotado · Avísame» de un producto que sí está disponible. available = {handle: True/False}."""
    return [(h, "tarjeta «Agotado» pero /products/%s está disponible" % h) for h in soldout_cards(raw) if available.get(h) is True]


SOLO_ES = r"(?i)(?<![\w/.,])24(?:\s?[-–/]\s?48)?\s?h(?:oras|rs?)?\b|\bpen[ií]nsula(?:r)?\b|\bbaleares\b|\bma[ñn]ana\b"
ENVIO_X = r"(?i)(entrega|env[ií]o|enviamos|recib[ei]|llega|sale|pedidos?|express|urgente|ma[ñn]ana)"
NO_ENVIO_X = r"(?i)(respond|escr[ií]b|contest|autonom[ií]a|atenci[oó]n|soporte|bater[ií]a\s+dura|en\s+espa[ñn]a\b[^.]{0,30}$)"


def r_pais_24h(url, cc, raw):
    """lógica 6, seo S7: con país de envío ≠ ES/PT la página no promete entrega en «24 h» ni habla de «Península»."""
    if cc.upper() in ("ES", "PT"):
        return []
    h = re.sub(r"(?is)<[^>]+\bhidden\b[^>]*>.*?</\w+>", " ", raw)
    t = visible(h) + " ¦ " + attr_texts(h)
    out, seen = [], set()
    for m in re.finditer(SOLO_ES, t):
        w = t[max(0, m.start() - 45): m.end() + 45]
        if re.match(r"(?i)ma", m.group(0)) and not re.search(ENVIO_X, w.replace(m.group(0), " ")):
            continue
        if re.match(r"(?i)24|ma", m.group(0)) and (re.search(NO_ENVIO_X, t[max(0, m.start() - 45): m.start()]) or re.search(r"(?i)^\W*(de\s+)?(autonom|uso|luz|bater)", t[m.end(): m.end() + 20])):
            continue                                        # «respondemos en 24 h», «24 h de autonomía», «En España: 24 h»
        k = cc.upper() + "-" + sha(re.sub(r"\d+", "#", re.sub(r"\s+", " ", ctx(t, m, 22).lower())))[:6]
        if k not in seen:
            seen.add(k)
            out.append((k, "país %s: promesa solo válida en España: «%s»" % (cc.upper(), ctx(t, m, 40))))
    return out


HANDLE_RX = r"href\s*=\s*[\"'](?:https?://[^/\"']+)?(?:/[a-z]{2}(?:-[a-z]{2})?)?/products/([^\"'?#/\s]+)"


def handles_in(html_):
    return list(dict.fromkeys(urllib.parse.unquote(x) for x in re.findall(HANDLE_RX, html_, re.I)))


def recs_of(raw):
    """Direcciones de los productos del bloque «También te puede interesar» de una ficha."""
    h = re.sub(r"(?s)<!--.*?-->", " ", raw)
    best = []
    for blk in re.findall(r"(?is)<product-recommendations\b.*?</product-recommendations>", h):
        hs = handles_in(blk)
        if len(hs) > len(best):
            best = hs
    return best


ALIAS = {"kugoo": "kukirin", "segway": "ninebot", "smg": "smartgyro", "minimotors": "dualtron", "mi": "xiaomi"}


def brands(p):
    return {ALIAS.get(m.split()[0].lower(), m.split()[0].lower()) for m in models(p) if m.split()}


def is_tyre(p):
    return bool({"sub:neumatico", "sub:camara", "sub:rueda-maciza"} & ltags(p))


def is_charger(p):
    return "tipo:cargadores" in ltags(p) and bool(re.search(r"(?i)\bcargador", p.get("title", "")))


def reco_issues(p, recs):
    """independiente M4, analista M6, lógica 8: recomendaciones incompatibles con el producto (p y recs = productos del catálogo)."""
    out = []
    pv = volt_class(p.get("title", "")) if is_charger(p) else None
    pd = tyre_inch(p.get("title", "")) if is_tyre(p) else None
    drum = bool(re.search(r"(?i)\btambor\b", p.get("title", ""))) or "sub:frenos-de-tambor" in ltags(p)
    pb = brands(p)
    for r in recs:
        why = []
        if pv and is_charger(r):
            rv = volt_class(r.get("title", ""))
            if rv and rv != pv:
                why.append("cargador de %d V junto a uno de %d V" % (rv, pv))
        if pd and is_tyre(r):
            rd = tyre_inch(r.get("title", ""))
            if rd and abs(rd - pd) >= 1:
                why.append("rueda de %g\" junto a una de %g\"" % (rd, pd))
        if drum and ({"sub:disco", "sub:pinza-y-soporte", "sub:pastilla"} & ltags(r) or re.search(r"(?i)hidr[aá]ulic|\bdiscos?\s+de\s+freno|\bpinza\s+de\s+freno", r.get("title", ""))) \
                and not re.search(r"(?i)tambor", r.get("title", "") + " " + r.get("handle", "")):
            why.append("pieza de freno de disco para un freno de tambor")
        rb = brands(r)
        if pb and rb and not (pb & rb):
            why.append("solo para otra marca (%s)" % ", ".join(sorted(rb))[:40])
        if is_vehicle(r) and re.match(r"patinete-.*-eu-", r.get("handle", "")):
            why.append("patinete versión EU")
        for w in why:
            code = "volt" if w.startswith("cargador") else "medida" if w.startswith("rueda") else "freno" if w.startswith("pieza") else "marca" if w.startswith("solo") else "eu"
            out.append(("%s>%s|%s" % (p["handle"], r["handle"], code), "/products/%s recomienda /products/%s: %s" % (p["handle"], r["handle"], w)))
    return out


def reco_sample(ps):
    """Muestra fija de fichas para mirar sus recomendaciones: cargadores, tambor, ruedas, pastillas, una sola marca."""
    ps = sorted(ps, key=lambda p: p["handle"])                # sin mirar el stock: la muestra no cambia de un día a otro
    pick = []

    def take(cond, n):
        k = 0
        for p in ps:
            if k < n and p not in pick and cond(p):
                pick.append(p)
                k += 1
    take(lambda p: is_charger(p) and volt_class(p["title"]) == 36, 2)
    take(lambda p: is_charger(p) and volt_class(p["title"]) == 48, 2)
    take(lambda p: is_charger(p) and volt_class(p["title"]) in (24, 72), 2)
    take(lambda p: re.search(r"(?i)\btambor\b", p["title"]) and any("g30" in m.lower() for m in models(p)), 1)
    take(lambda p: re.search(r"(?i)\btambor\b", p["title"]), 2)
    take(lambda p: is_tyre(p) and tyre_inch(p["title"]) == 8.5, 2)
    take(lambda p: is_tyre(p) and tyre_inch(p["title"]) == 10, 2)
    take(lambda p: "sub:pastilla" in ltags(p) and len(models(p)) < 12, 2)
    take(lambda p: len(brands(p)) == 1 and not is_charger(p) and not is_tyre(p), 3)
    return pick


COSTE_X = r"(recargo|suplemento|cost[eo]\s+adicional|cargo\s+adicional|gastos?\s+de\s+gesti[oó]n|se\s+a[ñn]ade[n]?|\+\s?\d+[.,]\d\d\s?€)"
PEQUE_X = r"(pedidos?\s+peque[ñn]os?|(?:pedidos?|compras?|importe|valor)\b[^.]{0,40}\b(?:inferior(?:es)?\s+a|menos\s+de|por\s+debajo\s+de|no\s+llegu?[ae]n?\s+a|menor(?:es)?\s+(?:de|a))\s*\d+[.,]\d\d\s?€)"


def r_recargo(url, lang, raw):
    """lógica 1: el recargo por pedido pequeño que cobra la caja está explicado (con su límite) en la página de envíos."""
    if lang != "es" or not url.split("?")[0].rstrip("/").endswith("/pages/envios"):
        return []
    foot = re.search(r"(?is)<footer\b.*?</footer>", raw)
    t = visible(raw.replace(foot.group(0), " ") if foot else raw)
    for m in re.finditer("(?i)" + PEQUE_X, t):
        w = t[max(0, m.start() - 110): m.end() + 110]
        if re.search("(?i)" + COSTE_X, w) and not re.search(r"(?i)\bsin\s+(recargo|suplemento|gastos)", w):
            return []
    return [("recargo", "la página de envíos no explica el recargo por pedido pequeño que aparece en la caja")]


PAGE_RULES["recargo-visible"] = r_recargo


def kit_issues(e):
    """independiente M1/M4/M5, m9: resultado del constructor de kits para un modelo.
    e = {"hub","model","modelText","slots":[{"l","c"}],"rows":[{"label","checked","options":[títulos],"sizes":[chips]}], "none":bool,
         "ew":{etiqueta en minúsculas: nº de piezas de ese tipo en la colección del modelo (lista del proveedor)}}
    Compatibilidad = solo la del proveedor: un hueco sin opciones es fallo solo si el proveedor SÍ da piezas (ew > 0);
    medidas mezcladas son fallo solo si la fila no ofrece chips para elegir medida."""
    out = []
    key = "%s|%s" % (e.get("hub"), e.get("model"))
    rows = e.get("rows") or []
    if not rows:
        return [(key + "|vacio", "kit %s, %s: el modelo está en la lista del kit y no sale ninguna pieza" % (e.get("hub"), e.get("modelText")))]
    lab = lambda r: (r.get("label") or "").lower()
    for r in rows:                                           # cargadores de varias clases de voltaje
        if re.search(r"cargador", lab(r)):
            cl = sorted({c for c in (volt_class(t) for t in r.get("options") or []) if c})
            if len(cl) > 1:
                out.append((key + "|volt", "kit %s, %s: cargadores de %s V en la misma lista" % (e.get("hub"), e.get("modelText"), "/".join(map(str, cl)))))
    tops = []                                                # medidas mezcladas en las primeras opciones de ruedas
    for r in rows:
        if re.search(r"neum[aá]tic|c[aá]mara|rueda", lab(r)):
            if len(r.get("sizes") or []) > 1:
                continue                                     # la fila tiene chips «Medida de tu rueda»: el cliente elige la suya
            tops += [d for d in (tyre_inch(" ".join(t.split(" · ")[:-1]) or t) for t in (r.get("options") or [])[:3]) if d]
    if tops and max(tops) - min(tops) >= 1:
        out.append((key + "|medida", "kit %s, %s: las primeras opciones mezclan ruedas de %s pulgadas" % (
            e.get("hub"), e.get("modelText"), " / ".join("%g" % x for x in sorted(set(tops))))))
    drum = [r for r in rows if re.search(r"tambor", lab(r)) and r.get("options")]
    disc = [r for r in rows if re.search(r"\bdiscos?\b", lab(r)) and r.get("options")]
    for r in rows:                                           # pastillas de disco para un modelo de tambor / lista al por mayor
        if re.search(r"pastilla", lab(r)):
            o = r.get("options") or []
            if drum and not disc and any(not re.search(r"(?i)tambor", t) for t in o):
                out.append((key + "|freno", "kit %s, %s: modelo con freno de tambor y pastillas de disco en la lista" % (e.get("hub"), e.get("modelText"))))
            if len(o) >= 30:
                out.append((key + "|lista", "kit %s, %s: %d pastillas «compatibles» (lista al por mayor)" % (e.get("hub"), e.get("modelText"), len(o))))
    have = " ¦ ".join(lab(r) for r in rows if r.get("options"))
    for s_ in e.get("slots") or []:                          # pieza principal del kit sin ninguna opción para el modelo
        if drum and not disc and re.search(r"(?i)\bdiscos?\b", s_.get("l") or ""):
            continue                                         # modelo sin piezas (aviso propio del kit) o de tambor: no lleva disco
        ew = (e.get("ew") or {}).get((s_.get("l") or "").lower()) if "ew" in e else None
        if "ew" in e and ew == 0:
            continue                                         # el proveedor no da ninguna pieza de este tipo para el modelo: hueco permitido
        if s_.get("c") and (s_.get("l") or "").lower() not in have:
            out.append((key + "|falta-" + sha((s_.get("l") or "").lower())[:4], "kit %s, %s: sin opciones para «%s»" % (e.get("hub"), e.get("modelText"), s_.get("l"))))
    return out


# ───────────────────────── tabla de comprobaciones ─────────────────────────
CHECKS = {  # id: (ámbito, origen)
    "telefono": ("tema", "independiente M2 · seo P0-1 · R27"),
    "correo": ("tema", "seo P0-3 · lógica 3 · R28"),
    "hora-corte": ("tema", "independiente M3 · analista M0 · R29"),
    "liquid": ("tema", "contenido P3"),
    "talleres": ("tema", "regla T2"),
    "noindex": ("tema", "seo S1"),
    "og-https": ("tema", "seo S9"),
    "page-2": ("tema", "seo S5"),
    "descuento": ("tema", "independiente m11 · analista M7"),
    "garantia-legal": ("tema", "seo L5"),
    "destinos": ("tema", "independiente m10 · seo L8"),
    "contacto": ("tema", "seo L10"),
    "menu-texto": ("tema", "lógica 4 · visual 17"),
    "cookies-enlace": ("tema", "visual 4"),
    "recargo-visible": ("tema", "lógica 1"),
    "tarjeta-agotado": ("tema", "visual 2"),
    "pais-24h": ("tema", "lógica 6 · seo S7"),
    "recomendaciones": ("tema", "independiente M4 · analista M6 · lógica 8"),
    "kit": ("kit", "independiente M1/M4/M5, m9"),
    "g1": ("datos", "contenido 4 · G1"),
    "vehiculo-accesorio": ("datos", "contenido 5 · lógica 12"),
    "descripcion": ("datos", "contenido 6"),
    "garantia-plazo": ("datos", "contenido 9"),
    "handle": ("datos", "independiente m12"),
    "precio-95": ("datos", "contenido P3"),
    "titulo-estilo": ("datos", "contenido 13"),
    "tipo-linea": ("datos", "contenido 12"),
    "texto-ajeno": ("datos", "contenido 8 · lógica 7"),
    "pack-mayorista": ("datos", "regla T16"),
    "cargador-voltaje": ("datos", "independiente M1"),
    "neumatico-medida": ("datos", "independiente M5"),
    "pastilla-generica": ("datos", "independiente M4 · lógica 14"),
    "etiquetas": ("datos", "contenido 10 · independiente m13 · lógica 11"),
    "modelos-duplicados": ("datos", "contenido 11 · lógica 10"),
    "titulo-traduccion": ("datos", "seo P0-2"),
    "tipo-traduccion": ("datos", "seo T1"),
    "articulo-enlaces": ("datos", "contenido 2"),
    "articulo-seguridad": ("datos", "contenido 3"),
    "articulo-estructura": ("datos", "contenido 1"),
    "articulo-ley-es": ("datos", "contenido 1/7 · T17"),
    "articulo-menu": ("datos", "lógica 4"),
    "articulo-24h": ("datos", "contenido 14"),
}

# ───────────────────────── red ─────────────────────────
_jar = http.cookiejar.CookieJar()
_op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(_jar))
_last = [0.0]
CACHE = None
NET_ERRORS = []
CACHE_HITS = [0]


def fetch(path, cache_ok=True, any_status=False, opener=None):
    """GET con pausa, reintento en 429/5xx y caché opcional. Devuelve (status, texto)."""
    url = path if path.startswith("http") else STORE + path
    key = None
    if CACHE and cache_ok and opener is None:
        key = os.path.join(CACHE, sha(url + "|" + PREVIEW)[:24])
        if os.path.exists(key) and time.time() - os.path.getmtime(key) < 6 * 3600:
            CACHE_HITS[0] += 1
            return 200, open(key, encoding="utf-8", errors="replace").read()
    for att in range(4):
        w = PAUSE - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        try:
            r = (opener or _op).open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es"}), timeout=40)
            body = r.read().decode("utf-8", "replace")
            if key:
                open(key, "w", encoding="utf-8").write(body)
            return r.status, body
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and att < 3:
                time.sleep(8 * (att + 1))
                continue
            if any_status:
                return e.code, e.read().decode("utf-8", "replace")
            return e.code, ""
        except Exception:
            if att < 3:
                time.sleep(5)
                continue
            return 0, ""
    return 0, ""


def pref(lang):
    return "" if lang == "es" else "/" + lang.lower()


def start_preview():
    if not PREVIEW:
        return
    st, body = fetch("/?preview_theme_id=" + PREVIEW, cache_ok=False)
    m = re.search(r"Shopify\.theme\s*=\s*\{[^}]*?\"id\":\s*(\d+)", body)
    if st != 200 or not m or m.group(1) != PREVIEW:
        raise SystemExit("SCRIPT CIEGO: la copia %s no se abre (HTTP %s, tema %s)" % (PREVIEW, st, m.group(1) if m else "?"))


def theme_seen(body):
    m = re.search(r"Shopify\.theme\s*=\s*\{[^}]*?\"id\":\s*(\d+)", body)
    return m.group(1) if m else ""


PAGES_LANG = ["/", "/pages/aviso-legal", "/pages/condiciones-de-venta", "/pages/politica-de-privacidad",
              "/pages/politica-de-envio", "/pages/politica-de-devoluciones", "/pages/politica-de-garantia",
              "/pages/envios", "/pages/contact", "/policies/terms-of-service", "/policies/refund-policy",
              "/policies/shipping-policy", "/policies/privacy-policy", "/policies/legal-notice",
              "/policies/contact-information", "/collections/cargadores", "/collections/frenos"]
PAGES_ES = ["/apps/withdrawal", "/pages/politica-de-cookies", "/collections/all", "/collections/cascos-chalecos",
            "/collections/xiaomi-m365", "/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi",
            "/blogs/blog/como-elegir-bateria-recambio-patinete-electrico", "/cart", "/collections/frenos?page=2", "/collections/patinetes-electricos", "/collections/baterias-bms",
            "/collections/ruedas", "/blogs/blog", "/search?q=cargador", "/collections"]
OPTIONAL = ("/policies/legal-notice", "/policies/contact-information", "/collections/baterias-bms", "/collections/ruedas",
            "/pages/politica-de-cookies", "/collections/cascos-chalecos", "/collections/xiaomi-m365", "/apps/withdrawal",
            "/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi", "/blogs/blog/como-elegir-bateria-recambio-patinete-electrico")


def run_tema(langs, found):
    n = 0
    for lang in langs:
        for path in PAGES_LANG + (PAGES_ES if lang == "es" else []):
            url = pref(lang) + path
            st, body = fetch(url)
            if st != 200:
                if st == 404 and path in OPTIONAL:
                    continue
                NET_ERRORS.append("%s: HTTP %s" % (url, st))
                continue
            n += 1
            if not theme_seen(body) or len(body) < 15000:
                NET_ERRORS.append("%s: SCRIPT CIEGO (no es una página de la tienda: %d bytes, sin Shopify.theme)" % (url, len(body)))
                continue
            if PREVIEW and theme_seen(body) != PREVIEW:
                NET_ERRORS.append("%s: SCRIPT CIEGO (tema %s en vez de %s)" % (url, theme_seen(body) or "?", PREVIEW))
                continue
            for cid, rule in PAGE_RULES.items():
                for key, msg in rule(url, lang, body):
                    found[cid].append(("%s|%s" % (url, key), "%s: %s" % (url, msg)))
    return n


def run_extra(found):
    """Comprobaciones de tema que necesitan varias peticiones: tarjetas agotadas, país ≠ ES, recomendaciones."""
    n = 0
    for path in ("/pagina-que-no-existe-regress", "/", "/collections/cargadores"):       # tarjetas «Agotado»
        st, body = fetch(path, any_status=True)
        if st not in (200, 404) or not theme_seen(body) or (PREVIEW and theme_seen(body) != PREVIEW):
            NET_ERRORS.append("%s: HTTP %s (tarjetas)" % (path, st))
            continue
        n += 1
        avail = {}
        for h in soldout_cards(body)[:12]:
            s2, js = fetch("/products/%s.js" % h)
            try:
                avail[h] = bool(json.loads(js).get("available")) if s2 == 200 else None
            except Exception:
                avail[h] = None
            if avail[h] is None:
                NET_ERRORS.append("/products/%s.js: HTTP %s (tarjetas)" % (h, s2))
        for key, msg in r_agotado(path, body, avail):
            found["tarjeta-agotado"].append(("%s|%s" % ("/404" if "no-existe" in path else path, key), "%s: %s" % (path, msg)))
    for cc in ("DE", "IT"):                                                                # país de envío ≠ ES
        jar = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        try:
            if PREVIEW:
                fetch("/?preview_theme_id=" + PREVIEW, cache_ok=False, opener=op)
            time.sleep(PAUSE)
            op.open(urllib.request.Request(STORE + "/localization", data=("_method=put&country_code=%s&return_to=/" % cc).encode(),
                                           headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"}), timeout=40).read()
        except Exception as e:
            NET_ERRORS.append("país %s: no se pudo cambiar el país (%s)" % (cc, str(e)[:60]))
            continue
        for path in ("/", "/collections/cargadores"):
            st, body = fetch(path, cache_ok=False, opener=op)
            m = re.search(r"Shopify\.country\s*=\s*\"([A-Z]{2})\"", body)
            if st != 200 or not m or m.group(1) != cc or (PREVIEW and theme_seen(body) != PREVIEW):
                NET_ERRORS.append("país %s %s: SCRIPT CIEGO (HTTP %s, país %s, tema %s)" % (cc, path, st, m.group(1) if m else "?", theme_seen(body) or "?"))
                continue
            n += 1
            for key, msg in r_pais_24h(path, cc, body):
                found["pais-24h"].append(("%s|%s" % (path, key), "%s: %s" % (path, msg)))
    ps = catalog("es")                                                                     # recomendaciones de la ficha
    if ps is None or len(ps) < 500:
        NET_ERRORS.append("recomendaciones: catálogo español incompleto")
        return n
    by = {p["handle"]: p for p in ps}
    seen_recs = 0
    for p in reco_sample(ps):
        st, body = fetch("/products/" + p["handle"])
        if st != 200 or (PREVIEW and theme_seen(body) != PREVIEW):
            NET_ERRORS.append("/products/%s: HTTP %s (recomendaciones)" % (p["handle"], st))
            continue
        n += 1
        recs = [by[h] for h in recs_of(body) if h in by and h != p["handle"]]
        seen_recs += len(recs)
        for key, msg in reco_issues(p, recs):
            found["recomendaciones"].append((key, msg))
    if not seen_recs:
        NET_ERRORS.append("recomendaciones: SCRIPT CIEGO (ninguna ficha de la muestra tiene bloque de recomendaciones)")
    return n


KIT_HUBS = {"frenos", "ruedas", "cargadores", "baterias-bms"}


def run_kit(path, found):
    """Lee kit.json (lo escribe kit.mjs en un navegador real) y aplica kit_issues a cada modelo de cada kit."""
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        NET_ERRORS.append("kit: no se puede leer %s (%s)" % (path, str(e)[:60]))
        return 0
    sims = data.get("sims") or []
    hubs = {e.get("hub") for e in sims}
    bad = data.get("error") or ("pocas simulaciones" if len(sims) < 6 else "") or \
        ("kit.json de «%s» y se pide «%s»" % (data.get("preview"), PREVIEW or "live") if str(data.get("preview")) != (PREVIEW or "live") else "") or \
        ("kit.json de hace más de 3 horas" if time.time() - float(data.get("at") or 0) > 3 * 3600 else "") or \
        ("%d modelos no cargaron" % sum(1 for e in sims if not e.get("loaded")) if any(not e.get("loaded") for e in sims) else "") or \
        ("faltan kits: %s" % ",".join(sorted(KIT_HUBS - hubs)) if KIT_HUBS - hubs else "") or \
        ("configuración del kit ilegible" if any(not e.get("slots") for e in sims) else "") or \
        ("kit.json sin recuento del proveedor (kit.mjs antiguo o colección del modelo ilegible)" if any(not isinstance(e.get("ew"), dict) for e in sims) else "")
    if bad:
        NET_ERRORS.append("kit: SCRIPT CIEGO (%s; %d simulaciones)" % (bad, len(sims)))
        return 0
    if not any(e.get("rows") for e in data["sims"]):
        NET_ERRORS.append("kit: SCRIPT CIEGO (ningún modelo devolvió piezas)")
    for e in data["sims"]:
        for key, msg in kit_issues(e):
            found["kit"].append((key, msg))
    return len(data["sims"])


_CAT = {}


def catalog(lang):
    if lang in _CAT:
        return _CAT[lang]
    out, page = [], 1
    while page <= 40:
        st, body = fetch("%s/products.json?limit=250&page=%d" % (pref(lang), page))
        if st != 200:
            NET_ERRORS.append("catálogo %s página %d: HTTP %s" % (lang, page, st))
            return None
        try:
            ps = json.loads(body).get("products", [])
        except Exception:
            NET_ERRORS.append("catálogo %s página %d: la respuesta no es JSON" % (lang, page))
            return None
        out += ps
        if len(ps) < 250:
            break
        page += 1
    _CAT[lang] = out
    return out


def feed(lang):
    st, body = fetch("%s/blogs/blog.atom" % pref(lang))
    if st != 200:
        NET_ERRORS.append("blog %s: HTTP %s" % (lang, st))
        return None
    return parse_atom(body)


def parse_atom(x):
    out = []
    for e in re.findall(r"(?s)<entry>(.*?)</entry>", x):
        link = re.search(r'<link[^>]*href="([^"]+)"', e)
        tt = re.search(r"(?s)<title>(.*?)</title>", e)
        cont = re.search(r"(?s)<content[^>]*>(.*?)</content>", e)
        c = cont.group(1) if cont else ""
        c = re.sub(r"(?s)<!\[CDATA\[(.*?)\]\]>", r"\1", c) if "<![CDATA[" in c else html.unescape(c)
        idm = re.search(r"<id>(.*?)</id>", e)
        out.append({"id": idm.group(1) if idm else "", "url": link.group(1) if link else "",
                    "title": html.unescape(tt.group(1)) if tt else "", "html": c})
    return out


def run_datos(langs, found, tlangs=()):
    ps = catalog("es")
    if ps is None or len(ps) < 500:
        NET_ERRORS.append("catálogo español incompleto (%s productos)" % (len(ps) if ps else 0))
        return 0
    for p in ps:
        for cid, rule in PRODUCT_RULES.items():
            for key, msg in rule(p):
                found[cid].append(("%s|%s" % (p["handle"], key), "/products/%s: %s" % (p["handle"], msg)))
    for cid, rule in CATALOG_RULES.items():
        for key, msg in rule(ps):
            found[cid].append((key, msg))
    by_id = {p["id"]: p for p in ps}
    for lang in tlangs:
        if lang == "es":
            continue
        tr = catalog(lang)
        if tr is None:
            continue
        if len(tr) < 0.9 * len(ps):
            NET_ERRORS.append("catálogo %s incompleto (%d de %d productos)" % (lang, len(tr), len(ps)))
            continue
        types = set()
        for p in tr:
            es = by_id.get(p["id"])
            if not es:
                continue
            for key, msg in t_titulo(es, p, lang):
                found["titulo-traduccion"].append(("%s|%s" % (lang, es["handle"]), "/products/%s: %s" % (es["handle"], msg)))
            for key, msg in t_tipo(es, p, lang):
                if (lang, es["product_type"]) not in types:
                    types.add((lang, es["product_type"]))
                    found["tipo-traduccion"].append(("%s|%s" % (lang, es["product_type"]), msg))
    handles = {p["handle"] for p in ps}
    es_feed = feed("es")
    if es_feed is not None and len(es_feed) < 5:
        NET_ERRORS.append("blog español: solo %d artículos en el feed (¿vacío?)" % len(es_feed))
        es_feed = None
    if es_feed:
        st, home = fetch("/")
        head = re.search(r"(?is)<header\b.*?</header>", home or "")
        menu_ok = bool(head and re.search(r">\s*Compatibles\s*<", head.group(0)))
        for lang in langs:
            f = es_feed if lang == "es" else feed(lang)
            if f is None:
                continue
            if len(f) != len(es_feed):
                found["articulo-estructura"].append(("%s|n" % lang, "[%s] el blog tiene %d artículos, el español %d" % (lang, len(f), len(es_feed))))
                continue
            for e, ee in zip(f, es_feed):
                slug = ee["url"].rstrip("/").rsplit("/", 1)[-1]
                rules = (("articulo-enlaces", b_links(e, lang, handles)), ("articulo-seguridad", b_seguridad(e, lang, ee)),
                         ("articulo-estructura", b_estructura(e, lang, ee)), ("articulo-ley-es", b_ley_es(e, lang)),
                         ("articulo-menu", b_menu(e, lang, menu_ok, ee)), ("articulo-24h", b_prioridad(e, lang, ee)))
                for cid, res in rules:
                    for key, msg in res:
                        found[cid].append(("%s|%s|%s" % (lang, slug, key), "%s %s" % (slug, msg)))
    return len(ps)


# ───────────────────────── autoprueba ─────────────────────────
def P(title="Disco de freno 140 mm", handle="disco-140", body="x" * 250, tags_=(), ptype="Disco", vendor="Xiaomi", price="12.95", id_=1):
    return {"id": id_, "title": title, "handle": handle, "body_html": "<p>%s</p>" % body, "tags": list(tags_),
            "product_type": ptype, "vendor": vendor, "variants": [{"price": price}]}


def E(html_, title="Guía"):
    return {"id": "x", "url": "https://t/blogs/blog/guia", "title": title, "html": html_}


def selftest():
    # el número y el correo reales no se escriben aquí: la autoprueba usa valores ficticios con su propia huella
    global H_PHONE, H_MAIL_OLD
    real = (H_PHONE, H_MAIL_OLD)
    H_PHONE, H_MAIL_OLD = sha("600111222"), sha("viejo.buzon" + "\x40" + "example.com")
    bad_phone = "<p>Tel. 600 111 222</p>"
    bad_mail = "<a>viejo.buzon" + "\x40" + "example.com</a>"
    T = [  # (id, función, args malos, args buenos)
        ("telefono", r_telefono, ("/p", "es", bad_phone), ("/p", "es", "<p>Tel. +34 644 04 08 88, ref 600111223</p>")),
        ("correo", r_correo, ("/p", "es", bad_mail), ("/p", "es", "<a>nuevo.buzon" + "\x40" + "example.com</a>")),
        ("hora-corte", r_hora_corte, ("/", "es", "<p>si pagas antes de las 17:00</p>"), ("/", "es", "<p>antes de las 12:00. Ref 117:001</p><script>'17:00'</script>")),
        ("liquid", r_liquid, ("/", "es", "<span>{{amount_with_comma_separator}} €</span>"), ("/", "es", "<script>x='{{amount}}'</script><p>12,95 €</p>")),
        ("talleres", r_talleres, ("/", "es", '<a href="https://wa.me/34600">w</a>'), ("/", "es", '<a href="https://tienda.mi-patin.es/x">t</a>')),
        ("noindex", r_noindex, ("/policies/refund-policy", "es", "<head></head>"), ("/policies/refund-policy", "es", '<meta name="robots" content="noindex, follow">')),
        ("og-https", r_og_https, ("/", "es", '<meta property="og:image" content="http://cdn/x.png">'), ("/", "es", '<meta property="og:image" content="https://cdn/x.png">')),
        ("page-2", r_page2, ("/collections/frenos?page=2", "es", "<title>Frenos – Page 2 – Mi</title>"), ("/collections/frenos?page=2", "es", "<title>Frenos – Página 2</title>")),
        ("descuento", r_descuento, ("/", "es", "<label>Código de descuento</label>"), ("/", "es", "<p>Precio solo online</p>")),
        ("garantia-legal", r_garantia_legal, ("/de/x", "de", '<meta name="description" content="3 Jahre gesetzliche Garantie">'), ("/de/x", "de", '<meta name="description" content="Bremsen mit 3 Jahre Garantie">')),
        ("destinos", r_destinos, ("/pages/envios", "es", "<table><tr><td>Canarias</td><td>12,00 €</td></tr></table>"), ("/pages/envios", "es", "<table><tr><td>Baleares</td><td>8 €</td></tr></table><p>Canarias: no disponible</p>")),
        ("menu-texto", r_menu_texto, ("/", "es", "<header><a>Mi patinete</a></header><p>Búscalo en el menú Compatibles</p>"), ("/", "es", "<header><a>Compatibles</a></header><p>Búscalo en el menú Compatibles</p>")),
        ("cookies-enlace", r_cookies, ("/pages/politica-de-cookies", "es", "<main>Pulsa Configurar cookies en el pie</main><footer><a>Aviso legal</a></footer>"), ("/pages/politica-de-cookies", "es", "<main>Pulsa Configurar cookies en el pie</main><footer><button>Configurar cookies</button></footer>")),
        ("contacto", r_contacto, ("/pages/contact", "es", "<form></form>"), ("/pages/contact", "es", '<a href="mailto:a@b.es">a</a> +34 644 04 08 88')),
        ("g1", p_g1, (P(body="mando para activar o desactivar la limitación al instante " * 5),), (P(body="respeta el límite de 25 km/h de tu país " * 8),)),
        ("g1", p_g1, (P(title="Controladora F40", body="velocidad máxima configurada 30 km/h " * 8),), (P(title="Patinete NIU KQi 300X", handle="patinete-niu", body="autonomía 60 km, 25 km/h " * 9),)),
        ("vehiculo-accesorio", p_vehiculo_accesorio, (P(title="Patinete NIU KQi 100P", handle="patinete-niu-kqi-100p", tags_=["tipo:accesorios"], ptype="NIU", vendor="NIU"),), (P(title="Patinete NIU KQi 100P", handle="patinete-niu-kqi-100p", tags_=["tipo:patinetes"], ptype="Patinete eléctrico", vendor="NIU"),)),
        ("descripcion", p_descripcion, (P(body=""),), (P(),)),
        ("garantia-plazo", p_garantia_plazo, (P(body="Garantía de 1 año. " + "x" * 200),), (P(body="3 años de garantía legal. " + "x" * 200),)),
        ("handle", p_handle, (P(handle="neumatico-mi-patin-tienda-rhino"),), (P(handle="neumatico-rhino"),)),
        ("precio-95", p_precio, (P(price="72.12"),), (P(price="1450.00", title="Bicicleta eléctrica Brave", handle="brave"),)),
        ("titulo-estilo", p_titulo, (P(title="SMG MAX2 BOTONERA"),), (P(title="Botonera SmartGyro Max 2"),)),
        ("titulo-estilo", p_titulo, (P(title="kit de potencia Navee N65"),), (P(title="Kit de potencia Navee N65"),)),
        ("tipo-linea", p_tipo_linea, (P(ptype="Urban"),), (P(ptype="Casco"),)),
        ("texto-ajeno", p_texto_ajeno, (P(body="para profesionales del sector náutico " + "x" * 200),), (P(body="para tu patinete eléctrico " + "x" * 200),)),
        ("pack-mayorista", p_pack, (P(title="Pastillas de freno 20 juegos"),), (P(title="Pastillas de freno (par) 2 uds"),)),
    ]
    C = [
        ("cargador-voltaje", c_cargador_voltaje,
         [P("Cargador 36v (salida 42v) 2A", "c1", tags_=["tipo:cargadores", "modelo:Ninebot MAX G30"]), P("Cargador premium 53,6v 3,9A", "c2", tags_=["tipo:cargadores", "modelo:Ninebot MAX G30"])],
         [P("Cargador 36v (salida 42v) 2A", "c1", tags_=["tipo:cargadores", "modelo:Ninebot MAX G30"]), P("Cargador Xiaomi 36V (salida 41,7V)", "c2", tags_=["tipo:cargadores", "modelo:Ninebot MAX G30"]), P("Cargador 48v (salida 54,6v) 2A", "c3", tags_=["tipo:cargadores", "modelo:Otro"])]),
        ("neumatico-medida", c_neumatico_medida,
         [P("Neumático 8,5x2", "n1", tags_=["sub:neumatico", "modelo:Xiaomi Pro 2"]), P("Cámara 10x2 VR", "n2", tags_=["sub:camara", "modelo:Xiaomi Pro 2"])],
         [P("Neumático 8,5x2", "n1", tags_=["sub:neumatico", "modelo:Xiaomi Pro 2"]), P("Neumático 8 1/2x2", "n2", tags_=["sub:neumatico", "modelo:Xiaomi Pro 2"]), P("Kit neumáticos de 10 pulgadas", "n3", tags_=["sub:neumatico", "modelo:Ninebot"])]),
        ("pastilla-generica", c_pastilla_generica,
         [P("Pastilla RT004", "p1", tags_=["sub:pastilla"] + ["modelo:M%d" % i for i in range(46)])],
         [P("Pastilla Ninebot", "p1", tags_=["sub:pastilla", "modelo:Ninebot MAX G30"])]),
        ("etiquetas", c_etiquetas, [P(tags_=["5 Phoenix", "modelo:X"])], [P(tags_=["nuevo", "modelo:X", "tipo:frenos", "color:negro"])]),
        ("etiquetas", c_etiquetas, [P(tags_=["ewheel"])], [P(tags_=["grupo:frenos"])]),
        ("modelos-duplicados", c_modelos_duplicados,
         [P(tags_=["modelo:Dualtron Achilles"]), P(tags_=["modelo:Dualtron Achilleus"])],
         [P(tags_=["modelo:Xiaomi Mi3"]), P(tags_=["modelo:Xiaomi Mi4"]), P(tags_=["modelo:Ninebot MAX G30"]), P(tags_=["modelo:Ninebot MAX G30D"]), P(tags_=["modelo:Kugoo Kirin M4 Pro"]), P(tags_=["modelo:Kugoo Kirin M4 Pros"])]),
        ("modelos-duplicados", c_modelos_duplicados,
         [P(tags_=["modelo:Cecotec Bongo Seria A"]), P(tags_=["modelo:Cecotec Bongo Serie A"])],
         [P(tags_=["modelo:Cecotec Bongo Serie A"]), P(tags_=["modelo:Cecotec Bongo Serie Z"])][:1]),
    ]
    es_art = E('<h2>a</h2><table></table><p>La batería y el cargador</p><div class="mp-safety">No abras la batería: acude a un técnico.</div>', "Batería")
    X = [
        ("titulo-traduccion", t_titulo(P("Neumático 10x2,125 (2 uds) CT009"), P("Tyre 10x2.5 (1 pc) CT009"), "en"), t_titulo(P("Neumático 10x2,125 (2 uds) CT009"), P("Tyre 10x2.125 (2 pcs) CT009"), "en")),
        ("tipo-traduccion", t_tipo(P(ptype="Pastilla"), P(ptype="Pastilla"), "de"), t_tipo(P(ptype="Pastilla"), P(ptype="Bremsbelag"), "de")),
        ("tipo-traduccion", [1], t_tipo(P(ptype="NIU"), P(ptype="NIU"), "de")),
        ("articulo-enlaces", b_links(E('<a href="/products/pack-frenos">p</a>'), "es", {"disco-140"}), b_links(E('<a href="/en/products/disco-140">p</a>'), "en", {"disco-140"})),
        ("articulo-seguridad", b_seguridad(E("<p>Akku</p>"), "de", es_art), b_seguridad(E("<div class='aviso mp-safety'>Akku nicht öffnen, zur Fachwerkstatt gehen.</div>"), "de", es_art)),
        ("articulo-seguridad", [1], b_seguridad(E("<p>Chaleco</p>"), "de", E("<p>Chaleco reflectante</p>", "Chaleco"))),
        ("articulo-estructura", b_estructura(E("<h2>a</h2><p>Was die DGT</p>"), "de", es_art), b_estructura(E("<h2>a</h2><table></table>"), "de", es_art)),
        ("articulo-ley-es", b_ley_es(E("<p>Was die DGT in Spanien vorschreibt</p>"), "de"), b_ley_es(E("<p>Regeln deines Landes</p>"), "de") + b_ley_es(E("<p>La DGT exige</p>"), "es")),
        ("articulo-menu", b_menu(E("<p>Usa el menú Compatibles</p>"), "es", False), b_menu(E("<p>Usa el menú Compatibles</p>"), "es", True) + b_menu(E("<p>Usa el buscador</p>"), "es", False)),
        ("articulo-24h", b_prioridad(E("<p>Los cargadores son lo que enviamos más rápido</p>"), "es"), b_prioridad(E("<p>Todo sale en 24 h</p>"), "es")),
    ]
    card = lambda h, cls: '<product-card><a href="/products/%s">x</a><span class="mp-stk %s">s</span></product-card>' % (h, cls)
    ch36 = P("Cargador 36v (salida 42v) 2A", "c36", tags_=["tipo:cargadores", "modelo:Xiaomi M365"])
    ch48 = P("Cargador 48v (salida 54,6v) 2A", "c48", tags_=["tipo:cargadores", "modelo:Xiaomi M365"])
    drum = P("Pastilla de freno de tambor Ninebot G30", "tambor", tags_=["sub:pastilla", "modelo:Ninebot MAX G30"])
    cal = P("Pinza de freno hidráulica", "pinza", tags_=["sub:pinza-y-soporte", "modelo:Ninebot MAX G30"])
    cable = P("Cable de freno Ninebot", "cable", tags_=["modelo:Ninebot MAX G30"])
    otra = P("Guardabarros Kukirin G2", "kuk", tags_=["modelo:Kukirin G2"])
    kit = lambda rows, slots=(): {"hub": "frenos", "model": "ninebot-max-g30", "modelText": "Ninebot MAX G30", "rows": rows, "slots": list(slots)}
    X += [
        ("recargo-visible", r_recargo("/pages/envios", "es", "<p>Envío 24 h. Gratis desde 60 €.</p>"), r_recargo("/pages/envios", "es", "<p>En compras por valor inferior a 6,05 € el transportista añade un coste adicional de 2,12 €.</p>") + r_recargo("/pages/envios", "es", "<p>Pedidos pequeños: recargo de 2,12 €.</p>")),
        ("tarjeta-agotado", r_agotado("/404", card("a", "mp-stk--out") + card("b", "mp-stk--in"), {"a": True, "b": True}), r_agotado("/404", card("a", "mp-stk--out") + card("b", "mp-stk--in"), {"a": False, "b": True})),
        ("pais-24h", r_pais_24h("/", "DE", "<p>Cargadores en 24 h</p>"), r_pais_24h("/", "DE", "<p>Entrega en 3-5 días. Ref 240 h24. Te respondemos en 24 h.</p>") + r_pais_24h("/", "ES", "<p>Cargadores en 24 h en la Península</p>")),
        ("recomendaciones", reco_issues(ch36, [ch48]), reco_issues(ch36, [ch36, P("Cable Xiaomi", "cx", tags_=["modelo:Xiaomi M365"]), P("Casco Urban", "casco")])),
        ("recomendaciones", reco_issues(drum, [cal]), reco_issues(drum, [cable])),
        ("recomendaciones", reco_issues(cable, [otra]), reco_issues(cable, [drum])),
        ("kit", kit_issues(kit([{"label": "Cargadores", "options": ["Cargador 36v (salida 42v) 2A · 17,95 €", "Cargador 48v (salida 54,6v) · 29,95 €"]}])), kit_issues(kit([{"label": "Cargadores", "options": ["Cargador 36v (salida 42v) 2A · 17,95 €", "Cargador Xiaomi 36V (salida 41,7V) · 19,95 €"]}]))),
        ("kit", kit_issues(kit([{"label": "Neumáticos", "options": ["Kit neumáticos de 10 pulgadas · 30 €", "Neumático 8,5x2 · 12 €"]}])), kit_issues(kit([{"label": "Neumáticos", "options": ["Neumático 8,5x2 · 12 €", "Neumático 8 1/2x2 CST · 15 €"]}]))),
        ("kit", kit_issues(kit([{"label": "Frenos de tambor", "options": ["Freno de tambor G30"]}, {"label": "Pastillas", "options": ["Pastilla RT004-R", "Pastilla de freno de tambor"]}])), kit_issues(kit([{"label": "Frenos de tambor", "options": ["Freno de tambor G30"]}, {"label": "Pastillas", "options": ["Pastilla de freno de tambor"]}]))),
        ("kit", kit_issues(kit([{"label": "Discos de freno", "options": ["Disco 120"]}], [{"l": "Pastillas", "c": 1}, {"l": "Discos de freno", "c": 1}])), kit_issues(kit([{"label": "Discos de freno", "options": ["Disco 120"]}, {"label": "Pastillas", "options": ["Pastilla Xiaomi"]}], [{"l": "Pastillas", "c": 1}, {"l": "Discos de freno", "c": 1}]))),
        ("kit", kit_issues(dict(kit([{"label": "Discos de freno", "options": ["Disco 120"]}], [{"l": "Pastillas", "c": 1}]), ew={"pastillas": 3})), kit_issues(dict(kit([{"label": "Discos de freno", "options": ["Disco 120"]}], [{"l": "Pastillas", "c": 1}]), ew={"pastillas": 0}))),
        ("kit", kit_issues(kit([{"label": "Cámaras", "sizes": ['8,5"'], "options": ["Cámara 8,5x2 · 5 €", "Cámara 10x2,5 · 6 €"]}])), kit_issues(kit([{"label": "Cámaras", "sizes": ['8,5"', '10"'], "options": ["Cámara 8,5x2 · 5 €", "Cámara 10x2,5 · 6 €"]}]))),
    ]
    assert soldout_cards(card("a", "mp-stk--out") + card("b", "mp-stk--in")) == ["a"]
    assert recs_of('<product-recommendations><a href="/products/x1">a</a><a href="/en/products/x2">b</a></product-recommendations>') == ["x1", "x2"]
    fails, seen = [], set()
    for cid, fn, bad, good in T + C:
        seen.add(cid)
        b = fn(*bad) if isinstance(bad, tuple) else fn(bad)
        g = fn(*good) if isinstance(good, tuple) else fn(good)
        if not b:
            fails.append("%s: NO detecta el ejemplo malo" % cid)
        if g:
            fails.append("%s: falso positivo en el ejemplo bueno: %s" % (cid, g))
    for cid, b, g in X:
        seen.add(cid)
        if not b:
            fails.append("%s: NO detecta el ejemplo malo" % cid)
        if g:
            fails.append("%s: falso positivo en el ejemplo bueno: %s" % (cid, g))
    for cid in CHECKS:
        if cid not in seen:
            fails.append("%s: sin autoprueba" % cid)
    assert volt_class("Cargador 36v (salida 42v) 2A") == 36 and volt_class("Cargador premium 53,6v 3,9A") == 48
    assert volt_class("Cargador 6S (salida 25,2V)") == 24 and volt_class("Cable alimentación AC") is None
    assert tyre_inch("Neumático 8,5x2") == 8.5 and tyre_inch("Kit neumáticos de 10 pulgadas") == 10 and tyre_inch("Válvula recta") is None
    H_PHONE, H_MAIL_OLD = real
    print("autoprueba: %d comprobaciones, %d fallos" % (len(seen), len(fails)))
    for f in fails:
        print(" -", f)
    return 1 if fails else 0


# ───────────────────────── principal ─────────────────────────
def main():
    global CACHE
    a = sys.argv[1:]
    if "--selftest" in a:
        sys.exit(selftest())

    def opt(name, default=None):
        return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default
    outdir = a[0] if a and not a[0].startswith("--") else "."
    scope = opt("--scope", "all")
    langs = [x for x in opt("--langs", ",".join(LANGS20)).split(",") if x]
    tlangs = [x for x in opt("--tlangs", "en,de").split(",") if x]
    kit_file = opt("--kit")
    if (scope == "kit" or "--kit" in a) and not kit_file:
        raise SystemExit("falta el archivo: --kit OUTDIR/kit.json")
    if scope not in ("tema", "datos", "all", "kit") or not langs or [x for x in langs + tlangs if x not in LANGS20]:
        raise SystemExit("uso: --scope tema|datos|all|kit [--kit kit.json] ; --langs/--tlangs solo de: " + ",".join(LANGS20))
    full = langs == LANGS20
    CACHE = opt("--cache")
    if CACHE:
        os.makedirs(CACHE, exist_ok=True)
    bl_path = opt("--baseline", os.path.join(os.path.dirname(os.path.abspath(__file__)), "regress_baseline.json"))
    os.makedirs(outdir, exist_ok=True)
    found = collections.defaultdict(list)
    info = []
    start_preview()
    if scope in ("tema", "all"):
        info.append("páginas: %d" % (run_tema(langs, found) + (run_extra(found) if "es" in langs else 0)))
    if scope in ("datos", "all"):
        info.append("productos: %d" % run_datos(langs, found, tlangs))
    if CACHE_HITS[0]:
        info.append("ATENCIÓN: %d respuestas salieron de la caché (<6 h), no del sitio" % CACHE_HITS[0])
    if kit_file:
        info.append("kits simulados: %d" % run_kit(kit_file, found))
    ran = [c for c, (sc, _) in CHECKS.items() if (sc == "kit" and kit_file) or (sc != "kit" and scope in ("all", sc))]
    base = json.load(open(bl_path, encoding="utf-8")) if os.path.exists(bl_path) else {}

    def covered(c, k):
        """¿Esta pasada miró el sitio donde estaba el pendiente k? (solo entonces se puede dar por arreglado)"""
        if c in ("titulo-traduccion", "tipo-traduccion"):
            return k.split("|")[0] in tlangs
        if c == "kit":
            return bool(kit_file)
        if c in ("tarjeta-agotado", "pais-24h", "recomendaciones"):
            return "es" in langs
        return full

    if "--init-baseline" in a:
        if NET_ERRORS or not full or PREVIEW:
            raise SystemExit("--init-baseline solo con pasada completa (20 idiomas), en vivo y sin errores de red: " + "; ".join(NET_ERRORS[:3]))
        for c in ran:
            keep = [k for k in base.get(c, []) if not covered(c, k)]
            base[c] = sorted(set(keep) | {k for k, _ in found[c]})
        json.dump(base, open(bl_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
        print("baseline creada: %s (%d elementos)" % (bl_path, sum(len(v) for v in base.values())))
    if "--add-known" in a:      # aceptar como pendientes conocidos los hallazgos actuales (p. ej. de la copia); nunca quita nada
        if NET_ERRORS:
            raise SystemExit("--add-known: hay errores de red: " + "; ".join(NET_ERRORS[:3]))
        add = 0
        for c in ran:
            cur = set(base.get(c, []))
            add += len({k for k, _ in found[c]} - cur)
            base[c] = sorted(cur | {k for k, _ in found[c]})
        json.dump(base, open(bl_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
        print("pendientes conocidos añadidos: %d" % add)
    new, known, fixed = [], collections.Counter(), collections.Counter()
    shrink = "--shrink" in a and not NET_ERRORS and not PREVIEW and "--init-baseline" not in a
    for c in ran:
        b = set(base.get(c, []))
        cur = {}
        for k, msg in found[c]:
            cur.setdefault(k, msg)
        for k, msg in sorted(cur.items()):
            if k in b:
                known[c] += 1
            else:
                new.append("[%s] %s  (origen: %s)" % (c, msg, CHECKS[c][1]))
        gone = {k for k in b - set(cur) if covered(c, k)}
        fixed[c] = len(gone)
        if shrink and gone:
            base[c] = sorted(b - gone)
    if shrink:
        json.dump(base, open(bl_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    probs = ["[red] " + e for e in NET_ERRORS] + new
    L = ["## Regresiones de auditorías (%d)" % len(probs), ""]
    L += ["- " + p for p in probs[:300]]
    if len(probs) > 300:
        L.append("- … y %d más" % (len(probs) - 300))
    L += ["", "### Pendientes conocidos (no bloquean; la lista solo puede encoger)"]
    for c in ran:
        if known[c] or fixed[c]:
            L.append("- %s: %d pendientes%s  (%s)" % (c, known[c], ", %d ya arreglados" % fixed[c] if fixed[c] else "", CHECKS[c][1]))
    L += ["", "Comprobaciones: %d (%s). %s. Idiomas: %s. %s" % (
        len(ran), scope, "; ".join(info), ",".join(langs), "Copia " + PREVIEW if PREVIEW else "Sitio en vivo")]
    open(os.path.join(outdir, "regress.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L[:60]))
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()

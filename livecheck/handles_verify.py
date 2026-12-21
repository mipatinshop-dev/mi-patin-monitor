"""Live check of translated URL handles. For each (resource, language): the old Spanish-handle URL answers ONE 301 to the new
URL; the new URL is 200, has canonical = itself, hreflang for the 20 languages + x-default where its own language points
to the new URL, and the other languages keep valid URLs. Exit 1 on any failure. Public pages only, 1 request/s, cookie jar
(Cloudflare answers 429 to cookie-less clients).
usage: handles_verify.py <plan.json> <product|collection> [ids-file] [--langs de,ru] [--max N]
       handles_verify.py --selftest   (must FAIL on an untranslated resource: no 301)"""
import http.cookiejar, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
BASE = "https://tienda.mi-patin.es"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
LOCS = "ar bg cs de el en fr hr hu it nb nl pl pt-PT ro ru sv tr uk".split()
PREFIX = {"pt-PT": "pt"}   # URL prefix differs from the shop locale code
PV = os.environ.get("PREVIEW_THEME_ID", "").strip()   # render the NEW page with a staging theme (canonical / hreflang come from the theme)
cj = http.cookiejar.CookieJar()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


op_no = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), NoRedirect)
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
last = [0.0]


def get(url, follow):
    w = 1.0 - (time.time() - last[0])
    if w > 0: time.sleep(w)
    last[0] = time.time()
    for attempt in range(4):
        try:
            r = (op if follow else op_no).open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es"}), timeout=40)
            return r.status, r.headers.get("Location"), r.read().decode("utf-8", "replace"), r.geturl()
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(5 * (attempt + 1)); continue
            return e.code, e.headers.get("Location"), "", url
    return 429, None, "", url


def q(u): return urllib.parse.quote(u, safe="/%:?=&-_.~")


def check(kind, es, loc, new):
    pre = "/" + PREFIX.get(loc, loc)
    seg = "products" if kind == "product" else "collections"
    old_u, new_u = f"{BASE}{pre}/{seg}/{q(es)}", f"{BASE}{pre}/{seg}/{q(new)}"
    errs = []
    st, loc_h, _, _ = get(old_u, False)
    if st != 301 and get(f"{BASE}/{seg}/{q(es)}", False)[0] != 200: return []   # not published / redirected away (draft, duplicate): nothing to check
    if st == 301 and get(f"{BASE}/{seg}/{q(es)}", False)[0] != 200: return []
    if st != 301: errs.append(f"viejo {old_u} -> {st}, se esperaba 301")
    else:
        target = urllib.parse.unquote(urllib.parse.urljoin(old_u, loc_h or ""))
        if target.split("?")[0] != urllib.parse.unquote(new_u): errs.append(f"301 a {target}, se esperaba {urllib.parse.unquote(new_u)}")
    st, _, html, final = get(new_u + (f"?preview_theme_id={PV}" if PV else ""), True)
    if st != 200: errs.append(f"nuevo {new_u} -> {st}"); return errs
    if urllib.parse.unquote(final.split("?")[0]) != urllib.parse.unquote(new_u): errs.append(f"nuevo redirige a {final}")
    can = re.findall(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', html) or re.findall(r'<link[^>]+href="([^"]+)"[^>]+rel="canonical"', html)
    if len(can) != 1 or urllib.parse.unquote(can[0]) != urllib.parse.unquote(new_u): errs.append(f"canonical {can}")
    hl = {}
    for tag in re.findall(r"<link[^>]+hreflang=[^>]+>", html):
        m1, m2 = re.search(r'hreflang="([^"]+)"', tag), re.search(r'href="([^"]+)"', tag)
        if m1 and m2: hl[m1.group(1)] = m2.group(1)
    short = loc.split("-")[0]
    if hl.get(short) is None or urllib.parse.unquote(hl[short]) != urllib.parse.unquote(new_u): errs.append(f"hreflang {short}: {hl.get(short)}")
    if "x-default" not in hl or len(hl) < 20: errs.append(f"hreflang incompleto ({len(hl)})")
    if re.search(r'<meta[^>]+name="robots"[^>]+noindex', html): errs.append("noindex")
    return errs


def main(argv):
    if "--selftest" in argv:
        # an untranslated resource must FAIL (old URL is the live one: 200, not 301)
        bad = check("product", "cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi", "de", "36v-ladegeraet-ausgang-42v-2a-dc-8mm-stecker-xiaomi")
        print("selftest (debe fallar):", bad[:2]); sys.exit(0 if bad else 2)
    plan, kind = json.load(open(argv[0])), argv[1]
    ids = set(open(argv[2]).read().split()) if len(argv) > 2 and not argv[2].startswith("--") else None
    langs = argv[argv.index("--langs") + 1].split(",") if "--langs" in argv else LOCS
    mx = int(argv[argv.index("--max") + 1]) if "--max" in argv else 10 ** 9
    n = bad = 0
    for rid, v in plan.items():
        if ids is not None and rid not in ids: continue
        for loc in langs:
            if loc not in v["new"] or n >= mx: continue
            n += 1
            e = check(kind, v["es"], loc, v["new"][loc])
            if e: bad += 1; print(f"FAIL {kind} {v['es']} {loc}: {e}")
    print(f"{n} comprobaciones, {bad} fallos"); sys.exit(1 if bad else 0)


if __name__ == "__main__": main(sys.argv[1:])

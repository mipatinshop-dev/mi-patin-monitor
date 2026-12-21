#!/usr/bin/env python3
"""Regression checks from the live Fable audit of «ag» (18.12.2026, R30). Usage: ag_checks.py [PREVIEW_THEME_ID] -> exit 1 on problems.
 1. charger picker (/collections/cargadores): data size of script[data-d] in de/fr/en/ru/ar must be >= 80 % of the es one (was 2 vs 61: type filter on translated p.type)
 2. hubs: CSS rule hiding .mp-hub__garb[hidden] present (empty black button «Ver solo sus piezas» always visible)
 3. no links to ewheel domains / drive.google.com on product pages (rule: eWheel only in legal texts)
Light: ~25 requests with pauses."""
import sys, re, time, json, subprocess, os, tempfile
PV = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PREVIEW_THEME_ID", "")).strip()
B = "https://tienda.mi-patin.es"
jar = tempfile.mktemp()
def get(path):
    sep = "&" if "?" in path else "?"
    url = B + path + (f"{sep}preview_theme_id={PV}" if PV else "")
    r = subprocess.run(["curl", "-s", "-L", "-c", jar, "-b", jar, "-w", "\n%{http_code}", url], capture_output=True, text=True)
    body, code = r.stdout.rsplit("\n", 1)
    time.sleep(0.8)
    return code, body
def forbidden_links(h):
    """Links to the supplier's domains / Google Drive in the page body. The GPSR block (section.mp-gpsr, the
    manufacturer's legal contact required by EU law) is a legal text and is allowed to name the manufacturer."""
    body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", h)
    body = re.sub(r'(?is)<section[^>]*class="[^"]*\bmp-gpsr\b[^"]*"[^>]*>.*?</section>', " ", body)
    return [m.group(1) for m in re.finditer(r'href="([^"]*(?:ewheel\.es|drive\.google\.com|docs\.google\.com)[^"]*)"', body)]
if os.environ.get("AG_SELFTEST"):
    g = '<section class="mp-gpsr" data-mp-gpsr><dd><a href="mailto:info@ewheel.es">x</a></dd></section>'
    cases = [("gpsr only", g, 0), ("description link", '<p><a href="https://ewheel.es/x">a</a></p>' + g, 1),
             ("mail outside gpsr", '<a href="mailto:info@ewheel.es">x</a>', 1), ("drive", '<a href="https://drive.google.com/f">m</a>', 1),
             ("in script", '<script>var a=\'<a href="https://ewheel.es">\'</script>', 0), ("clean", '<a href="/cart">c</a>', 0)]
    bad = [n for n, h, want in cases if len(forbidden_links(h)) != want]
    print("AG SELFTEST", "FALLO " + ", ".join(bad) if bad else f"OK {len(cases)} casos"); sys.exit(1 if bad else 0)
get("/")
probs = []
def size(html):
    m = re.search(r'<script[^>]*data-d[^>]*>(.*?)</script>', html, re.S)
    if not m: return -1
    try: return len(json.loads(m.group(1)).get("p", []))
    except Exception: return -2
c, h = get("/collections/cargadores"); base = size(h)
if c != "200" or base < 20: probs.append(f"picker es: HTTP {c}, {base} productos en data-d (se esperaban >= 20)")
for pre in ["/de", "/fr", "/en", "/ru", "/ar"]:
    c, h = get(pre + "/collections/cargadores"); n = size(h)
    if c != "200" or n < 0.8 * max(base, 1): probs.append(f"picker {pre}: {n} productos en data-d frente a {base} en es (filtro por tipo traducido?)")
for hub in ["/collections/ruedas", "/collections/frenos"]:
    c, h = get(hub)
    if "mp-hub__garb" in h and not re.search(r"\.mp-hub__garb\[hidden\]\s*\{\s*display\s*:\s*none", h):
        probs.append(f"{hub}: botón .mp-hub__garb[hidden] sin regla display:none (botón vacío visible)")
for p in ["/products/patinete-niu-kqi-100p-es-gy", "/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi", "/products/patinete-niu-kqi2-pro-eu-wt"]:
    c, h = get(p)
    if c != "200": probs.append(f"{p}: HTTP {c}"); continue
    for bad in forbidden_links(h):
        probs.append(f"{p}: enlace a dominio prohibido {bad[:90]}")
# 18.12 live audit of «ah»: home helmets row selected by translated title -> empty in de/ru/ar/en
for pre in ["", "/de", "/ru", "/en"]:
    c, h = get(pre + "/")
    if c != "200": probs.append(f"home {pre or '/es'}: HTTP {c}"); continue
    secs = re.findall(r'<section class="mp-h2-sec mp-hs">.*?</section>', h, re.S)
    for sec in secs:
        if "sub-cascos" in sec and len(re.findall(r"<li>", sec)) < 3:
            probs.append(f"home {pre or '/es'}: fila de cascos vacía ({len(re.findall(r'<li>', sec))} tarjetas): selección por título traducido")
# 18.12 live audit of «ah»: home links built with routes.root_url|remove_last gave «de/collections…» (no leading slash)
for pre in ["/de", "/ru", "/ar", "/en"]:
    c, h = get(pre + "/")
    if c != "200": continue
    bad = sorted(set(re.findall(r'href="([a-z]{2}/[^"]*)"', h)))
    if bad: probs.append(f"home {pre}: {len(bad)} enlaces internos sin «/» inicial, p. ej. {bad[0]}")
print("## Problemas" if probs else "## OK")
for x in probs: print("-", x)
print("ag_checks:", len(probs), "problemas")
sys.exit(1 if probs else 0)

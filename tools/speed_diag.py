"""Speed DIAGNOSIS with Lighthouse on the GitHub runner (free): not only the score, but WHY the page is slow.
For every URL (mobile): metrics, the LCP element and its 4 phases, render-blocking files, weight by resource type,
the heaviest requests, what loads before LCP, main-thread work, layout-shift culprits, unused JS/CSS, image advice.
Input: speed-diag/run.txt (or env ARG), lines:
    preview=<theme id>      also measure every URL on the unpublished theme copy (live vs copy table)
    desktop                 add a desktop run
    html                    also profile the HTML document (weight per section, inline svg/style/script)
    lang=xx-XX              browser language (default es-ES)
    nolh                    skip Lighthouse (only the HTML profile)
    /path                   page to measure (default: home, chargers collection, G65 product)
Output: out/speed-diag.md (+ out/<name>.json with the trimmed data). Branch out-speed-diag."""
import json, os, re, subprocess, sys

BASE = "https://tienda.mi-patin.es"
DEF = ["/", "/collections/cargadores", "/products/cargador-36v-3a-original-ninebot-g65"]
arg = os.environ.get("ARG", "").strip()
lines = [x.strip() for x in (arg.replace(",", "\n") if arg else open("speed-diag/run.txt").read()).splitlines()]
lines = [x for x in lines if x and not x.startswith("#")]
preview = next((x.split("=", 1)[1] for x in lines if x.startswith("preview=")), "")
LANG = next((x.split("=", 1)[1] for x in lines if x.startswith("lang=")), "es-ES")   # navigator.language: the shop redirects other languages to /en, /de…
forms = ["mobile"] + (["desktop"] if "desktop" in lines else [])
paths = [x for x in lines if x.startswith("/")] or DEF
os.makedirs("out", exist_ok=True)
md, table = [], []


def kb(n): return f"{(n or 0) / 1024:.0f} KB"
def short(u): return re.sub(r"\?.*", "", u.replace(BASE, ""))[-80:]


def run(url, form, name):
    cmd = ["npx", "--yes", "lighthouse@12", url, "--only-categories=performance", "--output=json", f"--output-path=out/{name}.full.json",
           "--quiet", f"--chrome-flags=--headless=new --no-sandbox --lang={LANG} --accept-lang={LANG},{LANG[:2]}"] + (["--preset=desktop"] if form == "desktop" else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    try:
        return json.load(open(f"out/{name}.full.json"))
    except Exception:
        md.append(f"## {name}: lighthouse falló\n```\n{r.stderr[-400:]}\n```"); return None


def items(a, key): return ((a.get(key) or {}).get("details") or {}).get("items") or []


def report(j, title, name):
    a = j["audits"]; num = lambda k: (a.get(k) or {}).get("numericValue") or 0
    sc = round((j["categories"]["performance"]["score"] or 0) * 100)
    m = {"score": sc, "FCP": num("first-contentful-paint") / 1000, "LCP": num("largest-contentful-paint") / 1000, "TBT": num("total-blocking-time"),
         "CLS": num("cumulative-layout-shift"), "SI": num("speed-index") / 1000, "TTFB": num("server-response-time"),
         "bytes": num("total-byte-weight"), "dom": num("dom-size")}
    ob = (items(a, "metrics") or [{}])[0]
    m["oFCP"] = (ob.get("observedFirstContentfulPaint") or 0) / 1000; m["oLCP"] = (ob.get("observedLargestContentfulPaint") or 0) / 1000
    m["oLoad"] = (ob.get("observedLoad") or 0) / 1000; m["oDCL"] = (ob.get("observedDomContentLoaded") or 0) / 1000
    table.append((title, m))
    o = [f"## {title}", f"final URL: {j.get('finalDisplayedUrl') or j.get('finalUrl')}",
         f"score **{sc}** · FCP {m['FCP']:.1f} s · LCP **{m['LCP']:.1f} s** · TBT {m['TBT']:.0f} ms · CLS {m['CLS']:.3f} · SI {m['SI']:.1f} s · TTFB {m['TTFB']:.0f} ms · {kb(m['bytes'])} · DOM {m['dom']:.0f}"]
    o.append(f"sin simular (red rápida del servidor de pruebas): FCP {m['oFCP']:.2f} s · LCP {m['oLCP']:.2f} s · DOMContentLoaded {m['oDCL']:.2f} s · load {m['oLoad']:.2f} s")
    w = j.get("runWarnings") or []
    if w: o.append("warnings: " + " | ".join(x[:160] for x in w))
    # LCP element + phases
    le = items(a, "largest-contentful-paint-element")
    for it in le:
        for x in it.get("items") or []:
            if x.get("node"): o.append(f"- LCP element: `{x['node'].get('snippet', '')[:300]}` ({x['node'].get('selector', '')[:120]})")
            if x.get("phase"): o.append(f"  - {x['phase']}: {x.get('timing', 0):.0f} ms ({x.get('percent', '')})")
    for k in ("lcp-lazy-loaded", "prioritize-lcp-image"):
        if a.get(k) and a[k].get("score") not in (1, None): o.append(f"- {k}: FALLA {a[k].get('displayValue') or ''}")
    # render blocking
    rb = items(a, "render-blocking-resources")
    o.append(f"### Bloquean el primer pintado ({len(rb)})")
    o += [f"- {short(x['url'])} · {kb(x.get('totalBytes'))} · {x.get('wastedMs', 0):.0f} ms" for x in rb[:15]]
    # network
    net = items(a, "network-requests"); lcp_ms = num("largest-contentful-paint")
    by = {}
    for x in net:
        t = x.get("resourceType") or "?"; b = by.setdefault(t, [0, 0]); b[0] += 1; b[1] += x.get("transferSize") or 0
    o.append(f"### Red: {len(net)} peticiones, {kb(sum(x.get('transferSize') or 0 for x in net))}")
    o += [f"- {t}: {n} · {kb(s)}" for t, (n, s) in sorted(by.items(), key=lambda z: -z[1][1])]
    hosts = {}
    for x in net:
        h = re.sub(r"^https?://([^/]+).*", r"\1", x.get("url", "")); b = hosts.setdefault(h, [0, 0]); b[0] += 1; b[1] += x.get("transferSize") or 0
    o.append("hosts: " + ", ".join(f"{h} {n}/{kb(s)}" for h, (n, s) in sorted(hosts.items(), key=lambda z: -z[1][1])[:10]))
    o.append("### 15 más pesadas")
    o += [f"- {x.get('resourceType')} {kb(x.get('transferSize'))} · {x.get('priority')} · inicio {x.get('networkRequestTime', 0) - net[0].get('networkRequestTime', 0):.0f} ms · {short(x.get('url', ''))}" for x in sorted(net, key=lambda z: -(z.get("transferSize") or 0))[:15]]
    t0 = net[0].get("networkRequestTime", 0) if net else 0
    pre = [x for x in net if x.get("networkEndTime", 0) - t0 <= max(lcp_ms, 1) * 0.9 and x.get("priority") in ("VeryHigh", "High")]
    o.append(f"### Alta prioridad antes del LCP ({len(pre)}, {kb(sum(x.get('transferSize') or 0 for x in pre))})")
    o += [f"- {x.get('resourceType')} {kb(x.get('transferSize'))} · {x.get('priority')} · {x.get('networkRequestTime', 0) - t0:.0f}→{x.get('networkEndTime', 0) - t0:.0f} ms · {short(x.get('url', ''))}" for x in pre[:40]]
    doc = net[0] if net else {}
    o.append(f"documento HTML: {kb(doc.get('transferSize'))} transferido, {kb(doc.get('resourceSize'))} descomprimido")
    # CPU
    o.append("### Hilo principal")
    o += [f"- {x.get('groupLabel')}: {x.get('duration', 0):.0f} ms" for x in items(a, "mainthread-work-breakdown")[:8]]
    o.append("### JS por archivo (CPU)")
    o += [f"- {short(x.get('url', ''))}: total {x.get('total', 0):.0f} ms, script {x.get('scripting', 0):.0f} ms" for x in items(a, "bootup-time")[:10]]
    tp = items(a, "third-party-summary")
    if tp:
        o.append("### Terceros")
        o += [f"- {(x.get('entity') if isinstance(x.get('entity'), str) else (x.get('entity') or {}).get('text', '?'))}: {kb(x.get('transferSize'))}, bloqueo {x.get('blockingTime', 0):.0f} ms" for x in tp[:8]]
    # CLS
    ls = items(a, "layout-shifts")
    if ls:
        o.append("### Saltos de maquetación")
        o += [f"- {x.get('score', 0):.3f} · `{(x.get('node') or {}).get('snippet', '')[:200]}`" for x in ls[:8]]
    for k, lab in (("unsized-images", "Imágenes sin tamaño"), ("uses-responsive-images", "Imágenes demasiado grandes"), ("offscreen-images", "Imágenes fuera de pantalla sin lazy"),
                   ("modern-image-formats", "Formato de imagen"), ("unused-javascript", "JS sin usar"), ("unused-css-rules", "CSS sin usar"), ("font-display", "font-display"),
                   ("uses-rel-preconnect", "preconnect"), ("long-tasks", "Tareas largas")):
        it = items(a, k)
        if it:
            o.append(f"### {lab} ({len(it)}) {a[k].get('displayValue') or ''}")
            o += [f"- {short(x.get('url') or (x.get('node') or {}).get('snippet', '') or '')[:160]} · {kb(x.get('wastedBytes') or x.get('totalBytes'))}" + (f" · {x.get('duration', 0):.0f} ms" if x.get("duration") else "") for x in it[:8]]
    md.append("\n".join(o))
    json.dump({"metrics": m, "lcp": le, "render_blocking": rb, "network": [{k: x.get(k) for k in ("url", "resourceType", "transferSize", "resourceSize", "priority", "networkRequestTime", "networkEndTime", "mimeType")} for x in net]},
              open(f"out/{name}.json", "w"))
    os.remove(f"out/{name}.full.json")


for p in ([] if "nolh" in lines else paths):
    slug = re.sub(r"[^a-z0-9]+", "-", p.strip("/").lower())[-40:] or "home"
    for form in forms:
        variants = [("vivo", BASE + p)] + ([("copia " + preview, BASE + p + ("&" if "?" in p else "?") + f"preview_theme_id={preview}&pb=0")] if preview else [])
        for lab, url in variants:
            name = f"{slug}-{form}-{'copia' if lab != 'vivo' else 'vivo'}"
            j = run(url, form, name)
            if j: report(j, f"{p} · {form} · {lab}", name)


def html_profile(path, url, lab):
    """Where the HTML weight is: per Shopify section, inline svg / style / script / json, repeated blocks."""
    import gzip, urllib.request
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; mp-speed-diag/1.0)", "Accept-Language": "es"}), timeout=60).read()
    except Exception as e:
        md.append(f"## HTML {path} · {lab}: no se pudo descargar ({e})"); return
    h = raw.decode("utf-8", "replace"); gz = lambda t: len(gzip.compress(t.encode()))
    o = [f"## HTML {path} · {lab}: {kb(len(raw))} ({kb(gz(h))} gzip), etiquetas {len(re.findall(r'<[a-zA-Z]', h))}"]
    def tot(pat): 
        xs = re.findall(pat, h); return len(xs), sum(len(x) for x in xs), gz("".join(xs))
    for lab2, pat in (("svg en línea", r"(?s)<svg\b.*?</svg>"), ("<style> en línea", r"(?s)<style\b.*?</style>"), ("<script> en línea (sin json)", r"(?s)<script(?![^>]*(?:src=|json))[^>]*>.*?</script>"),
                      ("json en línea", r"(?s)<script[^>]*json[^>]*>.*?</script>"), ("<template>", r"(?s)<template\b.*?</template>")):
        n, b, g = tot(pat); o.append(f"- {lab2}: {n} · {kb(b)} · {kb(g)} gzip")
    # sections
    marks = [(m.start(), m.group(1)) for m in re.finditer(r'<(?:div|section|header|footer|aside)[^>]*\bid="shopify-section-([^"]+)"', h)]
    marks.append((len(h), "END")); secs = []
    if marks[0][0] > 0: secs.append(("(head + antes de la 1ª sección)", h[:marks[0][0]]))
    for (st, name), (en, _) in zip(marks, marks[1:]): secs.append((name, h[st:en]))
    o.append("### Por sección (incluye lo anidado hasta la siguiente)")
    for name, t in sorted(secs, key=lambda z: -len(z[1]))[:14]:
        o.append(f"- {name[-60:]}: {kb(len(t))} · {kb(gz(t))} gzip · etiquetas {len(re.findall(r'<[a-zA-Z]', t))} · svg {kb(sum(len(x) for x in re.findall(r'(?s)<svg.*?</svg>', t)))}")
    # most repeated svg bodies
    from collections import Counter
    c = Counter(re.findall(r"(?s)<svg\b.*?</svg>", h))
    o.append("### SVG repetidos (veces × tamaño)")
    for x, n in sorted(c.items(), key=lambda z: -z[1] * len(z[0]))[:8]:
        o.append(f"- {n} × {len(x)} B = {kb(n * len(x))} · `{re.sub(r'\s+', ' ', x)[:110]}`")
    cls = Counter(re.findall(r'<([a-z-]+)[^>]*class="([^" ]+)', h))
    o.append("### Elementos más repetidos: " + ", ".join(f"{t}.{k} ×{n}" for (t, k), n in cls.most_common(18)))
    md.append("\n".join(o))
    open(f"out/html-{re.sub(r'[^a-z0-9]+', '-', path.strip('/').lower())[-40:] or 'home'}-{'copia' if 'copia' in lab else 'vivo'}.html", "w").write(h)


if "html" in lines:
    for p in paths:
        html_profile(p, BASE + p, "vivo")
        if preview: html_profile(p, BASE + p + ("&" if "?" in p else "?") + f"preview_theme_id={preview}", "copia " + preview)
head = ["# speed-diag " + os.popen("date -u +%FT%TZ").read().strip(), "", "| página | score | FCP | LCP | TBT | CLS | peso | DOM | LCP real sin simular |", "|---|---|---|---|---|---|---|---|---|"]
head += [f"| {t} | {m['score']} | {m['FCP']:.1f} | {m['LCP']:.1f} | {m['TBT']:.0f} | {m['CLS']:.3f} | {kb(m['bytes'])} | {m['dom']:.0f} | {m['oLCP']:.2f} |" for t, m in table]
open("out/speed-diag.md", "w").write("\n".join(head) + "\n\n" + "\n\n".join(md) + "\n")
print("\n".join(head))

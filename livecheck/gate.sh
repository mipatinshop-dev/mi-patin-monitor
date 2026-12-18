#!/usr/bin/env bash
# GATE «0 problemas en la copia» (17.12.2026): run ALL scripted checks against an UNPUBLISHED theme copy
# before any «publicar» card to Alex. Read-only.  Rule: card only if this prints «GATE OK».
#   bash gate.sh <preview_theme_id> [fast] [only=step,step]
#   fast = languages es,en,ru,ar + 10 model+type pages; default = all 20 languages.
#   only=align,layout_qa = re-run just these steps while fixing (summary says PARCIAL: never enough for a publish card).
# Speed (17.12): the browser lane starts at once (it used to wait 13-16 min for check.py, only layout.mjs needs it),
#   link check by HEAD + 4 h cache of good links in fast mode (fewer requests, not faster ones), node packages installed
#   once per container, time of every step in summary.md.
# Shopify's 429 limit is SHARED by all threads (17.12: six crawlers at ~1 request/s each + one burst = 429 for minutes,
#   blog pages first). So the default stays 1 HTTP lane + 1 browser. GATE_LANES=2 (two browsers) only when the queue
#   shows nobody else is crawling, e.g. at night. Never load-test the live shop: buyers get the 429 too.
# Queue: tools/lock/crawl_lock.py, one heavy crawl at a time for ALL project threads (waits for its turn, CRAWL_LOCK=0 to skip).
# Output: /mnt/project-files/mi-patin/audit/gate/<id>-<UTC time>/summary.md (+ reports, screenshots *_cmp.png).
# Problems = errors of: check.py, structure.py (livecheck), layout.mjs, align.mjs, layout_qa.js, verstka/check.js,
#   visual.mjs (load errors, «SCRIPT CIEGO», height jumps), console.mjs (JS errors, all page types), i18n.mjs (20 languages
#   390 px: raw keys, Spanish UI, overflow; screenshots i18n/*.jpg), speed.mjs (Lighthouse mobile copy vs live, −10 pts = stop),
#   seo_guard.py + seo_ref_audit.py (SEO of the copy = SEO of the live theme, SEO standard),
#   seo.py (title, description, canonical, hreflang, JSON-LD Product/Offer, H1; Spanish product names = notes),
#   pais.py (T17: home law block of every shipping country = normativa.json, no Spain-bound words outside Spain, Spain keeps DGT in other languages, product/collection data),
#   journey.mjs (add to cart in 6 languages, 4 checkouts: countries + shipping price, EU scooter in Spain, minimum order, forms unsent). Visual differences are NOT errors: list «Cambios a revisar»,
#   the publishing thread looks at those *_cmp.png and confirms every change is intended.
set -u
ID="${1:?uso: gate.sh <preview_theme_id> [fast] [only=paso,paso]}"; MODE=full; ONLY=""
for a in "${@:2}"; do case "$a" in fast|full) MODE=$a;; only=*) ONLY="${a#only=}";; *) echo "argumento desconocido: $a"; exit 2;; esac; done
case ",$ONLY," in *,layout,*) case ",$ONLY," in *,check,*) ;; *) ONLY="$ONLY,check";; esac;; esac   # layout.mjs reads check.py's language list
case ",$ONLY," in *,kitreg,*) case ",$ONLY," in *,kit,*) ;; *) ONLY="$ONLY,kit";; esac;; esac
HERE="$(cd "$(dirname "$0")" && pwd)"; TOOLS="${GATE_TOOLS:-/mnt/project-files/mi-patin/tools}"
OUT="${GATE_OUT_ROOT:-/mnt/project-files/mi-patin/audit/gate}/$ID-$(date -u +%m%d-%H%M)"; mkdir -p "$OUT"
T_START=$(date +%s)
W=/tmp/gate-work-$ID; rm -rf "$W"; mkdir -p "$W/livecheck-out"
# node packages: once per container (was: npm install of lighthouse & co. on every run)
G=$(npm root -g); NM=/tmp/gate-node
if [ ! -d "$NM/node_modules/lighthouse" ] || [ ! -d "$NM/node_modules/pixelmatch" ] || [ ! -d "$NM/node_modules/pngjs" ]; then
  mkdir -p "$NM/node_modules"; (cd "$NM" && npm i --no-save --no-package-lock --silent pixelmatch@6 pngjs@7 lighthouse@12 >/dev/null 2>&1)
fi
ln -sfn "$G/playwright" "$NM/node_modules/playwright"   # after npm i (npm removes unknown links)
ln -sfn "$NM/node_modules" "$W/node_modules"
cp "$HERE"/check.py "$HERE"/structure.py "$HERE"/layout.mjs "$HERE"/align.mjs "$HERE"/visual.mjs "$HERE"/console.mjs "$HERE"/i18n.mjs "$HERE"/speed.mjs "$HERE"/seo.py "$HERE"/journey.mjs "$HERE"/pais.py "$HERE"/normativa.json "$HERE"/regress.py "$HERE"/seo_guard.py "$HERE"/seo_guard_pins.json "$HERE"/kit.mjs "$HERE"/vacios.mjs "$HERE"/menu.py "$HERE"/menu_aprobado.json "$HERE"/familias.py "$HERE"/falsos_amigos.json "$HERE"/reviews.mjs "$HERE"/spacing.mjs "$HERE"/liquid_errors.mjs "$HERE"/chg_langs.mjs "$W/"
export PREVIEW_THEME_ID="$ID" PREVIEW="$ID" NODE_PATH="$NM/node_modules:$G"
if [ "$MODE" = fast ]; then export LANGS=es,en,ru,ar SAMPLE=10; VL=es,ar; QL=es,ar; RL="--langs es,en,de,ru,ar"
  export LINK_CACHE=/mnt/project-files/mi-patin/audit/gate/.cache/links-ok.json   # full mode asks every link again
else RL=""; unset LANGS; export SAMPLE=30 FAM_SAMPLE=0; VL=es,en,ar,ru; QL=es,de,ru,ar; fi
cd "$W"
# one heavy crawl at a time for all threads (containers share Shopify's limit, not a filesystem lock)
LOCK="$HERE/crawl_lock.py"; [ -f "$LOCK" ] || LOCK="$TOOLS/lock/crawl_lock.py"; LOCKPID=""
if [ "${CRAWL_LOCK:-1}" != 0 ] && [ -f "$LOCK" ]; then
  rm -f "$W.turno"; python3 "$LOCK" hold "gate $ID $MODE${ONLY:+ only=$ONLY}" $$ "$W.turno" & LOCKPID=$!
  trap '[ -n "$LOCKPID" ] && kill "$LOCKPID" 2>/dev/null' EXIT
  while [ ! -f "$W.turno" ] && kill -0 "$LOCKPID" 2>/dev/null; do sleep 3; done
  echo "cola: $(cat "$W.turno" 2>/dev/null) (segundos de espera, estado)" > "$OUT/lock.txt"
fi
T_RUN=$(date +%s)
echo "GATE copia $ID ($MODE${ONLY:+, solo $ONLY}) → $OUT"
step() {   # step <name> <command...>: output -> <name>.txt, exit code -> <name>.rc, seconds -> timing.txt
  local n=$1; shift
  if [ -n "$ONLY" ]; then case ",$ONLY," in *,"$n",*) ;; *) return 0;; esac; fi
  local t; t=$(date +%s)
  "$@" > "$OUT/$n.txt" 2>&1; echo $? > "$OUT/$n.rc"
  echo "$n $(( $(date +%s) - t ))" >> "$OUT/timing.txt"
}
want() { [ -z "$ONLY" ] && return 0; case ",$ONLY," in *,"$1",*) return 0;; esac; return 1; }
# HTTP lane (python, one script at a time, ≤2 requests/s as before)
( step check python3 check.py
  step structure python3 structure.py; cp livecheck-out/structure.md "$OUT/" 2>/dev/null
  step seo python3 seo.py "$OUT"
  step pais python3 pais.py   # T17: country drives content, language only translates
  # R30: regresiones de auditorías en las páginas de la copia (teléfono, correo, 17:00, noindex…); pendientes conocidos = notas
  step regress python3 regress.py "$OUT" --scope tema $RL --baseline "$HERE/regress_baseline.json"
  # GUARDIA SEO (17.12, Alex): la copia no puede perder ni cambiar nada de SEO respecto al vivo (cambios a propósito: seo_aprobado.json)
  step seo_guard python3 -I seo_guard.py "$OUT/seo_guard" --aprobado "$HERE/seo_aprobado.json"
  # estándar SEO (etalon-seo.md, A11): 0 errores E en 18 tipos de página
  step seo_ref python3 -I "$TOOLS/seo_ref_audit.py" "$OUT/seo_ref"
  # 18.12 (Alex): products of one model in several sizes/colours must let the buyer switch; eWheel false friends per language
  step familias python3 -I familias.py "$OUT" ) &
# browser lane(s): starts at once; one browser at a time unless GATE_LANES=2
lane_a() {
  step visual node visual.mjs "$OUT/visual" 390,1280,1920 es
  step console node console.mjs "$OUT"
  step i18n node i18n.mjs "$OUT"
  # R30: constructor de kits en un navegador real (voltaje, medidas, tambor/disco, piezas que faltan) + reglas en regress.py
  if [ "${GATE_KIT:-0}" = 1 ]; then   # kit builders were removed from the hubs on «ag» 18.12 (Alex 10:34): only for older themes
    step kit node kit.mjs "$OUT"
    step kitreg python3 regress.py "$OUT/kit-regress" --scope kit --kit "$OUT/kit.json" --baseline "$HERE/regress_baseline.json"
  fi
  # 18.12 (Alex «вычистить всё»): empty buttons/blocks/menu groups, pickers that must work, cut rows, gaps, contrast,
  #   price without «Precio solo online», blocks wider than the phone; then the menu: links to pages with products,
  #   translated labels, approved menu (menu_aprobado.json)
  step vacios node vacios.mjs "$OUT"
  step menu python3 -I menu.py "$OUT"
  step chg node chg_langs.mjs "$OUT/chg"   # charger picker gives the same data in every language (no filtering by translated fields)
  step liquid node liquid_errors.mjs "$OUT/liquid"   # «Liquid error» in the HTML that theme_screenshot does not show (category thread 18.12)
  step spacing node spacing.mjs "$OUT/spacing"   # R38 category thread: overflow, cut rows, uneven gaps, stuck elements
  step reviews node reviews.mjs "$OUT/reviews"   # Judge.me widget/badge/translations (category thread, R38)
}
lane_b() {
  step align env ALIGN_LANGS=$VL node align.mjs
  step layout_qa node "$TOOLS/monitor/layout_qa.js" "$OUT/layout_qa" "$QL"
  step verstka node "$TOOLS/verstka/check.js" "$OUT/verstka" "$QL" 390,1280
  if want layout; then while [ ! -f "$OUT/check.rc" ]; do sleep 5; done; fi   # layout.mjs needs the locale list from check.py
  step layout node layout.mjs
  step journey node journey.mjs "$OUT"   # 4 checkouts max (Cloudflare)
}
if [ "${GATE_LANES:-1}" = 2 ]; then lane_a & lane_b & else ( lane_b; lane_a ) & fi
wait $(jobs -p | grep -vx "${LOCKPID:-x}")
step speed node speed.mjs "$OUT"   # alone: Lighthouse needs a quiet line
cp livecheck-out/report.md "$OUT/check-report.md" 2>/dev/null
echo "TOTAL $(( $(date +%s) - T_RUN ))" >> "$OUT/timing.txt"; echo "COLA $(( T_RUN - T_START ))" >> "$OUT/timing.txt"
export GATE_ONLY="$ONLY" GATE_MODE="$MODE"
python3 - "$OUT" "$ID" <<'PY'
import json, os, re, sys
out, pid = sys.argv[1], sys.argv[2]
only = [x for x in os.environ.get("GATE_ONLY", "").split(",") if x]
probs, notes = [], []
def lines(f, pat):
    p = os.path.join(out, f)
    return [l.rstrip() for l in open(p, errors="replace")] if os.path.exists(p) else [f"{f}: no se ejecutó"]
def section(f, head="## Errores"):
    L = lines(f, None); take = False; r = []
    for l in L:
        if l.startswith("#"): take = l.startswith(head)
        elif take and l.startswith("- "): r.append(l[2:])
    return r
probs += [f"check: {x}" for x in section("check.txt")]
probs += [f"structure: {x}" for x in section("structure.txt")]
probs += [f"layout: {x}" for x in section("layout.txt", "## Maquetación")]
probs += [f"align: {x}" for x in section("align.txt", "## Alineación")]
probs += [f"visual: {x}" for x in section("visual.txt")]
probs += [f"consola: {x}" for x in section("console.txt", "## Consola")]
probs += [f"idiomas: {x}" for x in section("i18n.txt", "## 20 idiomas")]
probs += [f"velocidad: {x}" for x in section("speed.txt", "### Errores")]
probs += [f"seo: {x}" for x in section("seo.txt", "## SEO")]
notes += [f"seo: {x}" for x in section("seo.txt", "### Avisos")]
notes += [f"textos: {x}" for x in section("seo.txt", "### Nombres")]
probs += [f"país: {x}" for x in section("pais.txt")]
probs += [f"regresión: {x}" for x in section("regress.txt", "## Regresiones")]
probs += [f"guardia SEO: {x}" for x in section("seo_guard.txt", "## Guardia SEO")]
notes += [f"guardia SEO (aprobado): {x}" for x in section("seo_guard.txt", "### Cambios aprobados")]
notes += [f"guardia SEO (mejora): {x}" for x in section("seo_guard.txt", "### Mejoras")]
_ref = os.path.join(out, "seo_ref", "seo-ref.md")
probs += [f"estándar SEO: {l.strip()}" for l in (open(_ref, errors="replace") if os.path.exists(_ref) else []) if l.startswith("| E |")]
notes += [f"regresión: {x}" for x in section("regress.txt", "### Pendientes")]
probs += [f"kit: {x}" for x in section("kitreg.txt", "## Regresiones")]
notes += [f"kit: {x}" for x in section("kitreg.txt", "### Pendientes")]
notes += [f"país: {x}" for x in section("pais.txt", "## Avisos")]
probs += [f"compra: {x}" for x in section("journey.txt", "## Compra")]
probs += [f"vacíos: {x}" for x in section("vacios.txt", "## Vacíos")]
notes += [f"vacíos: {x}" for x in section("vacios.txt", "## Avisos vacíos")]
probs += [f"menú: {x}" for x in section("menu.txt", "## Menú")]
notes += [f"menú: {x}" for x in section("menu.txt", "## Avisos menú")]
probs += [f"liquid: {l.strip()}" for l in lines("liquid.txt", None) if "Liquid" in l and "error" in l.lower()]
probs += [f"selector: {l.strip()}" for l in lines("chg.txt", None) if l.strip() and not l.startswith("CARGADORES OK") and not l.startswith("chg:")]
_sp = lines("spacing.txt", None)
probs += [f"espacios: {l.strip()}" for l in _sp if re.match(r"^\d+px /", l.strip())]
if _sp and not any(l.startswith(("ESPACIADO OK", "ESPACIADO:")) for l in _sp): probs.append("espacios: el script no terminó o quedó ciego: " + " ".join(_sp[:2])[:160])
probs += [f"familias: {x}" for x in section("familias.txt", "## Familias")]
notes += [f"familias: {x}" for x in section("familias.txt", "## Avisos familias")]
probs += [f"reseñas: {l.strip()}" for l in lines("reviews.txt", None)[1:] if l.strip() and not l.startswith("RESEÑAS OK")]
notes += [f"compra: {x}" for x in section("journey.txt", "## Notas")]
notes += [f"velocidad: {x}" for x in section("speed.txt", "### Medidas")]
probs += [f"layout_qa: {l}" for l in lines("layout_qa.txt", None) if re.match(r"^P[0-2] ", l)]
rj = os.path.join(out, "verstka", "results.json")
if os.path.exists(rj):
    norm = lambda x: re.sub(r'#[\w-]*__|#product-card[\w-]*|#shopify-block-[\w-]*', '', x or '')
    grp = {}
    for r in json.load(open(rj)):
        if r.get("error"): probs.append(f"verstka: {r['type']} {r['lang']} {r['width']}: {r['error']}")
        s2 = r.get("res") or {}
        if (s2.get("hscroll") or 0) > 1: probs.append(f"verstka: {r['type']} {r['lang']} {r['width']}: desplazamiento horizontal {s2['hscroll']}px")
        for k in ("offscreen", "edge", "overlap", "clipped", "empty", "brokenImg", "screenEdge", "innerScroll"):
            for e in s2.get(k) or []:
                sel = norm(e.get("box") or e.get("sel") or e.get("a"))
                # errors: things a visitor sees broken; the rest (text near screen edge, inner scrollers, empty wrappers,
                # text inside a closed <details>) = notes, they were mostly by design on 17.12
                hard = k in ("offscreen", "overlap", "brokenImg") or (k == "clipped" and "details" not in sel)
                key = (hard, k, r["type"], r["width"], sel[-90:])
                g = grp.setdefault(key, [0, f"{r['lang']}: {str(e.get('text') or e.get('at') or e.get('src') or '')[:60]}"]); g[0] += 1
    for (hard, k, t, w, sel), (n, ex) in sorted(grp.items()):
        (probs if hard else notes).append(f"verstka: {k} {t} {w}px ×{n}: {sel} ({ex})")
elif not only or "verstka" in only:
    probs.append("verstka: no se ejecutó")
for f in ("check", "structure", "align", "layout_qa", "visual", "verstka", "layout", "console", "i18n", "speed", "seo", "journey", "pais", "regress", "seo_guard", "seo_ref", "vacios", "menu", "familias", "reviews", "spacing", "liquid", "chg") + (("kit", "kitreg") if os.environ.get("GATE_KIT") == "1" else ()):
    if only and f not in only: continue
    rc = os.path.join(out, f + ".rc")
    if not os.path.exists(rc): probs.append(f"{f}: no terminó"); continue
    # Fable 17.12: exit code != 0 without any problem line of that script = the script itself broke (17.12 12:48: «Cannot find
    # package playwright» in align.mjs was counted as 0 problems); layout_qa / verstka always exit 0 -> require their last line.
    code = open(rc).read().strip()
    pref = {"console": "consola", "i18n": "idiomas", "speed": "velocidad", "journey": "compra", "regress": "regresión", "pais": "país", "seo_guard": "guardia SEO", "seo_ref": "estándar SEO", "kitreg": "kit", "vacios": "vacíos", "menu": "menú", "reviews": "reseñas", "spacing": "espacios", "liquid": "liquid", "chg": "selector"}.get(f, f) + ":"
    if code != "0" and not any(x.startswith(pref) for x in probs):
        probs.append(f"{f}: terminó con código {code} sin informe de problemas: el script se rompió, ver {f}.txt")
    end = {"layout_qa": "PROBLEMS layout_qa:", "verstka": "done ", "vacios": "done vacios"}.get(f)
    if end and not any(l.startswith(end) for l in lines(f + ".txt", None)):
        probs.append(f"{f}: no llegó al final (falta «{end.strip()}» en {f}.txt): resultado incompleto")
chg = section("visual.txt", "## Cambios")
# 18.12: one defect seen in 20 languages × 2 widths was 40 lines (390 lines on 18.12, the real empty button got lost).
# Group by the defect itself: «[es 390px] /ar/collections/x: …» → «/collections/x: … ×N (es,ar · 390,1280)».
LOC = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
def _key(p):
    src, _, rest = p.partition(": ")
    tags = []
    m = re.match(r"\[(?:país [A-Z]+ · )?([a-z]{2})(?: (\d+)px)?\] ?", rest)
    if m:
        tags = [m.group(1), m.group(2) or ""]; rest = rest[m.end():]
    rest = re.sub(r"(^|\s)/(%s)(/|\b)" % "|".join(LOC), r"\1/", rest)
    rest = re.sub(r" \(\d+×\d+px\)", "", rest)   # same button at another screen width
    rest = re.sub(r"[\u0600-\u06ff][^«»]*", "…", rest) if tags and tags[0] == "ar" else rest   # Arabic label text varies
    return f"{src}: {rest}", tags
groups = {}
for p in probs:
    k, t = _key(p); g = groups.setdefault(k, [0, set(), set()]); g[0] += 1
    if t: g[1].add(t[0]); t[1] and g[2].add(t[1])
probs_raw = probs
probs = [k + (f"  ×{n} ({','.join(sorted(l))}{' · ' + ','.join(sorted(w)) if w else ''})" if n > 1 or l else "") for k, (n, l, w) in groups.items()]
ok = not probs
tm = dict(l.split() for l in lines("timing.txt", None) if len(l.split()) == 2 and l.split()[1].isdigit())
mins = lambda k: f"{int(tm.get(k, 0)) // 60}:{int(tm.get(k, 0)) % 60:02d}"
# 429 seen by any script (they retry; many of them = another crawl ran at the same time, or use GATE_LANES=1)
n429 = {f[:-4]: sum(l.count("429") for l in lines(f, None)) for f in sorted(os.listdir(out)) if f.endswith(".txt") and f not in ("timing.txt", "lock.txt")}
n429 = {k: v for k, v in n429.items() if v}
verdict = ('GATE OK — 0 problemas' if ok else f'NO PASA — {len(probs)} problemas distintos ({len(probs_raw)} líneas)')
if ok and os.environ.get("GATE_MODE") == "fast":   # 18.12 (Alex: links + translations ALWAYS on all languages)
    verdict = "RÁPIDO OK — 0 problemas en es,en,ru,ar (NO vale para publicar: para la tarjeta hace falta el gate completo, 20 idiomas)"
if only:  # partial re-run while fixing: never a reason for a publish card
    verdict = f"PARCIAL (solo {', '.join(only)}; NO vale para publicar, falta el gate completo) — " + ('0 problemas en estos pasos' if ok else f'{len(probs)} problemas')
notes.insert(0, f"tiempos ({os.environ.get('GATE_MODE', '')}): total {mins('TOTAL')} + cola {mins('COLA')} · " + ", ".join(f"{k} {mins(k)}" for k in tm if k not in ("TOTAL", "COLA")))
if n429: notes.append("menciones de 429 en las salidas: " + ", ".join(f"{k} {v}" for k, v in n429.items()))
s = [f"# GATE copia {pid}: {verdict}",
     f"Cambios visuales a revisar (no son errores, confirmar que son intencionados): {len(chg)} → visual/<página>_cmp.png", ""]
s += ["## Problemas"] + [f"- {p}" for p in probs[:300]] + ["", "## Cambios visuales"] + [f"- {c}" for c in chg]
s += ["", f"## Notas (no bloquean, {len(notes)})"] + [f"- {n}" for n in notes[:150]]
open(os.path.join(out, "summary.md"), "w").write("\n".join(s) + "\n")
open(os.path.join(out, "problemas-todos.txt"), "w").write("\n".join(probs_raw) + "\n")   # every line before grouping
print("\n".join(s[:2] + s[3:40]))
sys.exit((0 if ok else 1) if not only else (3 if ok else 1))
PY

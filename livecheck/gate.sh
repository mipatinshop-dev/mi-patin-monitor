#!/usr/bin/env bash
# GATE «0 problemas en la copia» (17.12.2026): run ALL scripted checks against an UNPUBLISHED theme copy
# before any «publicar» card to Alex. Read-only.  Rule: card only if this prints «GATE OK».
#   bash gate.sh <preview_theme_id> [fast]
#   fast = languages es,en,ru,ar + 10 model+type pages (≈15 min); default = all 20 languages (≈45 min).
# Output: /mnt/project-files/mi-patin/audit/gate/<id>-<UTC time>/summary.md (+ reports, screenshots *_cmp.png).
# Problems = errors of: check.py, structure.py (livecheck), layout.mjs, align.mjs, layout_qa.js, verstka/check.js,
#   visual.mjs (load errors, «SCRIPT CIEGO», height jumps), console.mjs (JS errors, all page types), i18n.mjs (20 languages
#   390 px: raw keys, Spanish UI, overflow; screenshots i18n/*.jpg), speed.mjs (Lighthouse mobile copy vs live, −10 pts = stop),
#   seo.py (title, description, canonical, hreflang, JSON-LD Product/Offer, H1; Spanish product names = notes),
#   pais.py (T17: home law block of every shipping country = normativa.json, no Spain-bound words outside Spain, Spain keeps DGT in other languages, product/collection data),
#   journey.mjs (add to cart in 6 languages, 4 checkouts: countries + shipping price, EU scooter in Spain, minimum order, forms unsent). Visual differences are NOT errors: list «Cambios a revisar»,
#   the publishing thread looks at those *_cmp.png and confirms every change is intended.
set -u
ID="${1:?uso: gate.sh <preview_theme_id> [fast]}"; MODE="${2:-full}"
HERE="$(cd "$(dirname "$0")" && pwd)"; TOOLS=/mnt/project-files/mi-patin/tools
OUT=/mnt/project-files/mi-patin/audit/gate/$ID-$(date -u +%m%d-%H%M); mkdir -p "$OUT"
W=/tmp/gate-work-$ID; rm -rf "$W"; mkdir -p "$W/node_modules" "$W/livecheck-out"
G=$(npm root -g)
(cd "$W" && npm i --no-save --no-package-lock --silent pixelmatch@6 pngjs@7 lighthouse@12 >/dev/null 2>&1)
ln -sfn "$G/playwright" "$W/node_modules/playwright"   # after npm i (npm removes unknown links)
cp "$HERE"/check.py "$HERE"/structure.py "$HERE"/layout.mjs "$HERE"/align.mjs "$HERE"/visual.mjs "$HERE"/console.mjs "$HERE"/i18n.mjs "$HERE"/speed.mjs "$HERE"/seo.py "$HERE"/journey.mjs "$HERE"/pais.py "$HERE"/normativa.json "$HERE"/regress.py "$HERE"/seo_guard.py "$HERE"/seo_guard_pins.json "$HERE"/kit.mjs "$W/"
export PREVIEW_THEME_ID="$ID" PREVIEW="$ID" NODE_PATH="$W/node_modules:$G"
if [ "$MODE" = fast ]; then export LANGS=es,en,ru,ar SAMPLE=10; VL=es,ar; QL=es,ar; RL="--langs es,en,de,ru,ar"; else RL=""; unset LANGS; export SAMPLE=30; VL=es,en,ar,ru; QL=es,de,ru,ar; fi
cd "$W"
echo "GATE copia $ID ($MODE) → $OUT"
# lane 1: HTTP checks (python)  |  lane 2: browser checks (one browser at a time: Shopify answers 429 to parallel loads)
( python3 check.py > "$OUT/check.txt" 2>&1; echo $? > "$OUT/check.rc"
  python3 structure.py > "$OUT/structure.txt" 2>&1; echo $? > "$OUT/structure.rc"
  cp livecheck-out/structure.md "$OUT/" 2>/dev/null
  python3 seo.py "$OUT" > "$OUT/seo.txt" 2>&1; echo $? > "$OUT/seo.rc"
  python3 pais.py > "$OUT/pais.txt" 2>&1; echo $? > "$OUT/pais.rc"
  # R30: regresiones de auditorías en las páginas de la copia (teléfono, correo, 17:00, noindex…); pendientes conocidos = notas
  python3 regress.py "$OUT" --scope tema $RL --baseline "$HERE/regress_baseline.json" > "$OUT/regress.txt" 2>&1; echo $? > "$OUT/regress.rc"
  # GUARDIA SEO (17.12, Alex): la copia no puede perder ni cambiar nada de SEO respecto al vivo (cambios a propósito: seo_aprobado.json)
  python3 -I seo_guard.py "$OUT/seo_guard" --aprobado "$HERE/seo_aprobado.json" > "$OUT/seo_guard.txt" 2>&1; echo $? > "$OUT/seo_guard.rc"
  # estándar SEO (etalon-seo.md, A11): 0 errores E en 18 tipos de página
  python3 -I "$TOOLS/seo_ref_audit.py" "$OUT/seo_ref" > "$OUT/seo_ref.txt" 2>&1; echo $? > "$OUT/seo_ref.rc" ) &   # T17: country drives content, language only translates
( while [ ! -f livecheck-out/issues.json ]; do sleep 10; done   # layout.mjs needs the locale list from check.py
  ALIGN_LANGS=$VL node align.mjs > "$OUT/align.txt" 2>&1; echo $? > "$OUT/align.rc"
  node "$TOOLS/monitor/layout_qa.js" "$OUT/layout_qa" "$QL" > "$OUT/layout_qa.txt" 2>&1; echo $? > "$OUT/layout_qa.rc"
  node visual.mjs "$OUT/visual" 390,1280,1920 es > "$OUT/visual.txt" 2>&1; echo $? > "$OUT/visual.rc"
  node "$TOOLS/verstka/check.js" "$OUT/verstka" "$QL" 390,1280 > "$OUT/verstka.txt" 2>&1; echo $? > "$OUT/verstka.rc"
  node layout.mjs > "$OUT/layout.txt" 2>&1; echo $? > "$OUT/layout.rc"
  node console.mjs "$OUT" > "$OUT/console.txt" 2>&1; echo $? > "$OUT/console.rc"
  node i18n.mjs "$OUT" > "$OUT/i18n.txt" 2>&1; echo $? > "$OUT/i18n.rc"
  node journey.mjs "$OUT" > "$OUT/journey.txt" 2>&1; echo $? > "$OUT/journey.rc" ) &   # 4 checkouts max (Cloudflare)
wait
# R30: constructor de kits en un navegador real (voltaje, medidas, tambor/disco, piezas que faltan) + reglas en regress.py
node kit.mjs "$OUT" > "$OUT/kit.txt" 2>&1; echo $? > "$OUT/kit.rc"
python3 regress.py "$OUT/kit-regress" --scope kit --kit "$OUT/kit.json" --baseline "$HERE/regress_baseline.json" > "$OUT/kitreg.txt" 2>&1; echo $? > "$OUT/kitreg.rc"
node speed.mjs "$OUT" > "$OUT/speed.txt" 2>&1; echo $? > "$OUT/speed.rc"   # alone: Lighthouse needs a quiet line
cp livecheck-out/report.md "$OUT/check-report.md" 2>/dev/null
python3 - "$OUT" "$ID" <<'PY'
import json, os, re, sys
out, pid = sys.argv[1], sys.argv[2]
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
else:
    probs.append("verstka: no se ejecutó")
for f in ("check", "structure", "align", "layout_qa", "visual", "verstka", "layout", "console", "i18n", "speed", "seo", "journey", "pais", "regress", "seo_guard", "seo_ref", "kit", "kitreg"):
    rc = os.path.join(out, f + ".rc")
    if not os.path.exists(rc): probs.append(f"{f}: no terminó"); continue
    # Fable 17.12: exit code != 0 without any problem line of that script = the script itself broke (17.12 12:48: «Cannot find
    # package playwright» in align.mjs was counted as 0 problems); layout_qa / verstka always exit 0 -> require their last line.
    code = open(rc).read().strip()
    pref = {"console": "consola", "i18n": "idiomas", "speed": "velocidad", "journey": "compra", "regress": "regresión", "pais": "país", "seo_guard": "guardia SEO", "seo_ref": "estándar SEO", "kitreg": "kit"}.get(f, f) + ":"
    if code != "0" and not any(x.startswith(pref) for x in probs):
        probs.append(f"{f}: terminó con código {code} sin informe de problemas: el script se rompió, ver {f}.txt")
    end = {"layout_qa": "PROBLEMS layout_qa:", "verstka": "done "}.get(f)
    if end and not any(l.startswith(end) for l in lines(f + ".txt", None)):
        probs.append(f"{f}: no llegó al final (falta «{end.strip()}» en {f}.txt): resultado incompleto")
chg = section("visual.txt", "## Cambios")
ok = not probs
s = [f"# GATE copia {pid}: {'GATE OK — 0 problemas' if ok else f'NO PASA — {len(probs)} problemas'}",
     f"Cambios visuales a revisar (no son errores, confirmar que son intencionados): {len(chg)} → visual/<página>_cmp.png", ""]
s += ["## Problemas"] + [f"- {p}" for p in probs[:300]] + ["", "## Cambios visuales"] + [f"- {c}" for c in chg]
s += ["", f"## Notas (no bloquean, {len(notes)})"] + [f"- {n}" for n in notes[:150]]
open(os.path.join(out, "summary.md"), "w").write("\n".join(s) + "\n")
print("\n".join(s[:2] + s[3:40]))
sys.exit(0 if ok else 1)
PY

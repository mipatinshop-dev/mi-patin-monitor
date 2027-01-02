#!/usr/bin/env bash
# GATE «0 problemas en la copia» (17.12.2026): run ALL scripted checks against an UNPUBLISHED theme copy
# before any «publicar» card to Alex. Read-only.  Rule: card only if this prints «GATE OK».
#   bash gate.sh <preview_theme_id> [fast] [only=step,step]
# Verdict since 28.12 (Alex): «GATE OK — 0 problemas nuevos» = nothing that the last FULL gate of the published theme does not
#   also have (gate_base.py; blind or broken steps always block). After every publish run the full gate on the published
#   theme: it is the reference of the next version. No reference -> every line blocks, as before. GATE_BASELINE=0 = old rule.
#   fast = languages es,en,ru,uk + 10 model+type pages; default = all 20 languages.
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
# 21.12: the repository mi-patin-monitor (livecheck/) is the source of these scripts, this folder is an installed copy.
# Before anything runs: take newer repo versions of untouched files, then start again so bash reads the fresh gate.sh.
# Edits made here and not yet in the repo are kept and listed in the summary as notes (publish them: PR to mi-patin-monitor).
if [ -z "${GATE_SYNCED:-}" ] && [ -f "$TOOLS/gate_sync.py" ] && [ "${GATE_SYNC:-1}" = 1 ]; then
  python3 -I "$TOOLS/gate_sync.py" --dir "$HERE" > "/tmp/gate-sync-$ID.txt" 2>&1; tail -1 "/tmp/gate-sync-$ID.txt"
  GATE_SYNCED=1 exec bash "$0" "$@"
fi
OUT="${GATE_OUT_ROOT:-/mnt/project-files/mi-patin/audit/gate}/$ID-$(date -u +%m%d-%H%M)"; mkdir -p "$OUT"
T_START=$(date +%s)
cp "/tmp/gate-sync-$ID.txt" "$OUT/gate_sync.txt" 2>/dev/null
W=/tmp/gate-work-$ID; rm -rf "$W"; mkdir -p "$W/livecheck-out"
# node packages: once per container (was: npm install of lighthouse & co. on every run)
G=$(npm root -g); NM=/tmp/gate-node
if [ ! -d "$NM/node_modules/lighthouse" ] || [ ! -d "$NM/node_modules/pixelmatch" ] || [ ! -d "$NM/node_modules/pngjs" ]; then
  mkdir -p "$NM/node_modules"; (cd "$NM" && npm i --no-save --no-package-lock --silent pixelmatch@6 pngjs@7 lighthouse@12 >/dev/null 2>&1)
fi
ln -sfn "$G/playwright" "$NM/node_modules/playwright"   # after npm i (npm removes unknown links)
ln -sfn "$NM/node_modules" "$W/node_modules"
cp "$HERE"/check.py "$HERE"/structure.py "$HERE"/layout.mjs "$HERE"/align.mjs "$HERE"/visual.mjs "$HERE"/console.mjs "$HERE"/i18n.mjs "$HERE"/speed.mjs "$HERE"/seo.py "$HERE"/journey.mjs "$HERE"/pais.py "$HERE"/limites_envio.py "$HERE"/normativa.json "$HERE"/regress.py "$HERE"/seo_guard.py "$HERE"/seo_guard_pins.json "$HERE"/kit.mjs "$HERE"/lcp_check.mjs "$HERE"/logo_tag.mjs "$HERE"/gpsr_check.py "$HERE"/catalog_i18n.py "$HERE"/catalog_titles.py "$HERE"/collections_check.py "$HERE"/model_titles.py "$HERE"/catalog_terms.py "$HERE"/catalog_terms_tfix.py "$HERE"/gloss_check.py "$HERE"/gloss_keep.json "$HERE"/gloss_all.json "$HERE"/gloss_ok.json "$HERE"/phone_check.py "$HERE"/laborables_check.py "$HERE"/aj_fixes.mjs "$HERE"/spec_es_check.py "$HERE"/search_voltage_check.py "$HERE"/an_checks.mjs "$HERE"/logo_min.mjs "$HERE"/ao_checks.mjs "$HERE"/ar_equip_check.py "$HERE"/at_merchant_check.py "$HERE"/garantia_check.py "$HERE"/address_check.py "$HERE"/units_check.py "$HERE"/wide_check.mjs "$HERE"/pagination_check.mjs "$HERE"/phone_pattern_check.mjs "$HERE"/search_modelo_check.mjs "$HERE"/search_neg_check.mjs "$HERE"/bing_check.py "$HERE"/gx_kit_check.mjs "$HERE"/home_volt_check.mjs "$HERE"/cart_pag_check.mjs "$HERE"/drawer_sync_check.mjs "$HERE"/alt_cover_check.py "$HERE"/menu_301_check.py "$HERE"/cartlabel_check.mjs "$HERE"/prevpage_check.mjs "$HERE"/precheck_check.mjs "$HERE"/modellinks_check.mjs "$HERE"/empty_pages_check.py "$HERE"/verstka_base.py "$HERE"/vacios.mjs "$HERE"/menu.py "$HERE"/menu_aprobado.json "$HERE"/familias.py "$HERE"/ag_checks.py "$HERE"/falsos_amigos.json "$HERE"/familias_palabras.json "$HERE"/familias_muestras.json "$HERE"/reviews.mjs "$HERE"/mp_net.mjs "$HERE"/spacing.mjs "$HERE"/liquid_errors.mjs "$HERE"/chg_langs.mjs "$HERE"/handles_logic.py "$HERE"/handles_gate.py "$HERE"/handles_verify.py "$HERE"/compra.mjs "$HERE"/envio_paises.py "$HERE"/filtros.py "$HERE"/gx_volt_check.py "$HERE"/gx_pre_check.mjs "$HERE"/garage_find_check.mjs "$HERE"/hdr_sticky_check.mjs "$HERE"/hdr_overlap_check.mjs "$HERE"/model_fields_check.mjs "$HERE"/recs_check.mjs "$HERE"/home_rows_check.mjs "$HERE"/menu_hover_check.mjs "$HERE"/menu_panel_inside_check.mjs "$HERE"/country_sort_check.mjs "$HERE"/blog_dates_check.mjs "$HERE"/es_only_spain_check.mjs "$HERE"/cart_est_check.mjs "$HERE"/links_lang_check.mjs "$HERE"/cart_mixed_check.mjs "$HERE"/home_cert_check.mjs "$HERE"/title_len_check.mjs "$HERE"/intro_check.mjs "$HERE"/menu_typo_check.py "$HERE"/search_pm_check.py "$HERE"/cart_totals_check.mjs "$HERE"/sticky_bar_check.mjs "$HERE"/search_scooter_check.mjs "$HERE"/jsonld_entities_check.mjs "$W/"
export PREVIEW_THEME_ID="$ID" PREVIEW="$ID" NODE_PATH="$NM/node_modules:$G"
# 21.12: every browser script gets its shop pages through mp_net.mjs (Node fetches them, paced and with retries): headless
# Chromium asking the shop directly is answered with Cloudflare's challenge / HTTP 429 after a few pages, which made about
# half of the 200+ «problems» of every gate since 18.12 (SCRIPT CIEGO, HTTP 429, sin Shopify.theme). MP_NET=0 switches it off.
if [ "${MP_NET:-1}" != 0 ]; then export NODE_OPTIONS="${NODE_OPTIONS:+$NODE_OPTIONS }--import $W/mp_net.mjs" MP_NET_LOG="$OUT/mp_net.log"; fi
if [ "$MODE" = fast ]; then export LANGS=es,en,ru,uk SAMPLE=10; VL=es,uk; QL=es,uk; RL="--langs es,en,de,ru,uk"
  export LINK_CACHE=/mnt/project-files/mi-patin/audit/gate/.cache/links-ok.json   # full mode asks every link again
else RL=""; unset LANGS; export SAMPLE=30 FAM_SAMPLE=0; VL=es,en,uk,ru; QL=es,de,ru,uk; fi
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
# 25.12: align («NO VERIFICADO (429 tras 3 intentos)») and gx_kit («BLIND, Cloudflare challenge», «returned 429») word their
# blindness differently; in the full gate of 24.12 their 25 lines were counted as problems and the steps were not repeated.
BLIND_RX='SCRIPT CIEGO|HTTP 429|Just a moment|Too Many Requests|sin Shopify\.theme|NO VERIFICADO \(429|BLIND, Cloudflare|returned 429'
step() {   # step <name> <command...>: output -> <name>.txt, exit code -> <name>.rc, seconds -> timing.txt
  local n=$1; shift
  if [ -n "$ONLY" ]; then case ",$ONLY," in *,"$n",*) ;; *) return 0;; esac; fi
  local t; t=$(date +%s)
  "$@" > "$OUT/$n.txt" 2>&1; echo $? > "$OUT/$n.rc"
  # 21.12: a script that saw the rate limit or a challenge instead of the shop is BLIND, its lines are not findings.
  # Wait and run it once more; if it is blind again the lines stay and block (a blind check is never «0 problems»).
  # journey is not repeated: 4 more checkouts in a row would pass the limit of 5 and close the shop for this address.
  if [ "$n" != journey ] && grep -qE "$BLIND_RX" "$OUT/$n.txt" 2>/dev/null; then
    cp "$OUT/$n.txt" "$OUT/$n.ciego1.txt"; echo "$n CIEGO: repetido tras ${BLIND_WAIT:-120} s" >> "$OUT/reintentos.txt"; sleep "${BLIND_WAIT:-120}"
    "$@" > "$OUT/$n.txt" 2>&1; echo $? > "$OUT/$n.rc"
  fi
  echo "$n $(( $(date +%s) - t ))" >> "$OUT/timing.txt"
}
want() { [ -z "$ONLY" ] && return 0; case ",$ONLY," in *,"$1",*) return 0;; esac; return 1; }
# HTTP lane (python, one script at a time, ≤2 requests/s as before)
( step check python3 check.py
  step structure python3 structure.py; cp livecheck-out/structure.md "$OUT/" 2>/dev/null
  step seo python3 seo.py "$OUT"
  step pais python3 pais.py   # T17: country drives content, language only translates
  # 21.12: real carts per destination (Storefront API): closed countries/regions get no shipping, minimum order MT/CY/TR, free-shipping thresholds
  if [ "$MODE" = fast ]; then step envio_paises env DESTINOS=ES,ES-PM,ES-GC,PT,FR,DE,IT,MT,CY,TR,MA,US,GB,AD python3 -I envio_paises.py "$OUT"; else step envio_paises python3 -I envio_paises.py "$OUT"; fi
  step limites_envio python3 -I limites_envio.py "$OUT"   # 24.12 (auditoría 5): umbral gratis, pedido mínimo y recargo al céntimo, Ceuta/Melilla, vehículo + recambio, código falso
  step filtros python3 -I filtros.py "$OUT"   # 23.12: category filters really filter (availability, type, price), counters add up
  # R30: regresiones de auditorías en las páginas de la copia (teléfono, correo, 17:00, noindex…); pendientes conocidos = notas
  step regress python3 regress.py "$OUT" --scope tema $RL --baseline "$HERE/regress_baseline.json"
  # GUARDIA SEO (17.12, Alex): la copia no puede perder ni cambiar nada de SEO respecto al vivo (cambios a propósito: seo_aprobado.json)
  step seo_guard python3 -I seo_guard.py "$OUT/seo_guard" --aprobado "$HERE/seo_aprobado.json"
  # estándar SEO (etalon-seo.md, A11): 0 errores E en 18 tipos de página
  step seo_ref python3 -I "$TOOLS/seo_ref_audit.py" "$OUT/seo_ref"
  # 18.12 (Alex): products of one model in several sizes/colours must let the buyer switch; eWheel false friends per language
  step familias python3 -I familias.py "$OUT"
  # 18.12 R30: regressions of the live Fable audit of «ag» (charger picker in all languages, empty hub button, forbidden links)
  step ag_checks python3 -I ag_checks.py "$PREVIEW_THEME_ID"
  # 18.12 R30: DGT/EU-version logic must work through TRANSLATED handles (de/ru/ar/en/fr x country ES/DE)
  step handles_logic python3 -I handles_logic.py "$PREVIEW_THEME_ID"
  # 18.12 R30 (Alex: translated URLs): old URL = one 301 to the new, canonical, hreflang x20 on a sample of translated resources
  step handles_urls python3 -I handles_gate.py /mnt/project-files/mi-patin/indexacion/handles-2026-12-18 ) &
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
  step liquid_errors node liquid_errors.mjs "$OUT/le"   # 18.12 R30: visible «Liquid error» in storefront HTML
  step logo_tag node logo_tag.mjs "$PREVIEW_THEME_ID"   # 19.12 Alex: «online shop» pill by the logo, 19 langs x phone/PC
  step gpsr python3 -I gpsr_check.py "$PREVIEW_THEME_ID"   # 19.12 GPSR manufacturer block on EWHEEL products, 20 langs
  step catalog_i18n python3 -I catalog_i18n.py --fetch "$W/catalog"   # 20.12 translation quality of the live catalog, 20 langs (audit 2-6)
  step model_titles python3 -I model_titles.py   # 27.12 model collection names (VMAX R40 raserati) untranslated, 17 langs, <=1 req/s
  step catalog_terms python3 -I catalog_terms.py "$W/catalog"   # 22.12 testers+glossary: fixed terms, one form of address (nl je, pt formal, it tu, fr vous, de du), unambiguous glossary false friends, 20 langs
  step catalog_titles python3 -I catalog_titles.py "$W/catalog"   # 21.12 titles: numbers = ES, sides, false friends, Spanish words, dups, tails (audits 1+2), 20 langs
  step phone python3 -I phone_check.py "$PREVIEW_THEME_ID"   # R27 personal phone nowhere public, 20 langs
  step laborables python3 -I laborables_check.py "$PREVIEW_THEME_ID"   # 18.12 ES «24 h laborables»
  step aj_fixes node aj_fixes.mjs "$PREVIEW_THEME_ID"   # 20.12 Fable aj I-1..I-4
  step spec_es python3 -I spec_es_check.py "$PREVIEW_THEME_ID"   # 21.12 ES spec chips without English Left/Right
  step pagination node pagination_check.mjs "$PREVIEW_THEME_ID"   # 23.12 ?page=N keeps N, shows page N first (infinite scroll did not)
  step phone_pattern node phone_pattern_check.mjs "$PREVIEW_THEME_ID"   # 23.12 contact phone field rejects "abc", accepts +34 numbers
  step search_modelo node search_modelo_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 audit MP-01: «part + model» shows only parts tagged modelo:<model>, 20 langs
  step search_neg node search_neg_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 audit NEG-01: empty search = own heading + model hint translated, 20 langs x phone/PC
  step bing python3 -I bing_check.py https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 Bing site scan: meta description 70-160, title, images with alt, 20 langs
  step gx_kit node gx_kit_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 GX16 kit: no Liquid error, tiles whole, kit products exist (not draft), button adds the chosen pair, 20 langs x phone/PC
  step home_volt node home_volt_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 MP-03: home charger rail «Ver todos» keeps chosen voltage filter
  step cart_pag node cart_pag_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 ES-13 out-of-range page redirect + ES-19 no «€ EUR» in cart
  step drawer_sync node drawer_sync_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 side cart count/total = cart.js after custom Añadir
  step alt_cover python3 -I alt_cover_check.py "$PREVIEW_THEME_ID" 2   # 26.12 blog cover alt = H1 on 19 non-ES langs (template renders blocks/image.liquid)
  step menu_301 python3 -I menu_301_check.py "$PREVIEW_THEME_ID" 90   # 26.12 menu links go straight to the language handle (no 301 hop)
  step gx_volt python3 -I gx_volt_check.py "$PREVIEW_THEME_ID" 400   # 26.12 finding 84: GX16 connector block only on 36/48/60 V chargers, with that voltage
  step gx_pre node gx_pre_check.mjs "$PREVIEW_THEME_ID"   # 26.12 finding 88: GX16 block: adapter not preselected, add-all hidden until chosen, none on NIU
  step garage_find node garage_find_check.mjs "$PREVIEW_THEME_ID"   # 26.12 findings 90/91: «Mi patinete» search ignores spaces; empty result shows notice + search link
  step hdr_sticky node hdr_sticky_check.mjs "$PREVIEW_THEME_ID"   # 26.12 T81/T82: hidden sticky bar not focusable; header icons fit at 320 px (17 langs)
  step hdr_overlap node hdr_overlap_check.mjs "$PREVIEW_THEME_ID"   # 28.12 header icons never overlap (phone 320–430, tablet, PC) and the account button holds one svg
  step model_fields node model_fields_check.mjs "$PREVIEW_THEME_ID"   # 28.12 finding 95: every model search field ignores spaces/dashes
  step recs node recs_check.mjs "$PREVIEW_THEME_ID"   # 28.12 «También te puede interesar» never offers workshop supplies
  step home_rows node home_rows_check.mjs "$PREVIEW_THEME_ID"   # 28.12 home «Estilo y accesorios»: rows of 5 without gaps, Ver todo links, real count, 17 languages
  step menu_hover node menu_hover_check.mjs "$PREVIEW_THEME_ID"   # 28.12 top menu: header and items do not move 1 px on hover
  step menu_panel node menu_panel_inside_check.mjs "$PREVIEW_THEME_ID"   # 28.12 mega panels stay inside the window at zoom 80-125%
  step es_only_spain node es_only_spain_check.mjs "$PREVIEW_THEME_ID"   # 28.12 ES-version scooters only for delivery country ES (note + no buy form elsewhere, mirror in Spain)
  step cart_mixed node cart_mixed_check.mjs "$PREVIEW_THEME_ID"   # 1.01 finding 104: mixed cart (vehicle + other items) shows no single shipping price, only «calculated at checkout», 17 langs phone + PC
  step cart_totals node cart_totals_check.mjs "$PREVIEW_THEME_ID"   # 2.01 auditors: ONE total in cart page and side cart, no «shipping calculated later» caption next to shown shipping
  step sticky_bar node sticky_bar_check.mjs "$PREVIEW_THEME_ID"   # 2.01 auditors: phone buy bar visible while the buy button is off screen, off picker/check block/tab bar, no add without variant
  step search_scooter node search_scooter_check.mjs "$PREVIEW_THEME_ID"   # 2.01 auditors: «scooter word + part type» shows parts, «scooter + brand» still shows scooters, 17 langs
  step jsonld_entities node jsonld_entities_check.mjs "$PREVIEW_THEME_ID"   # 2.01 general audit: no HTML entities (\u0026amp;) in product JSON-LD description
  step cart_est node cart_est_check.mjs "$PREVIEW_THEME_ID"   # 1.01 audit MP06-02: cart preliminary total equals real checkout (ES, FR; small-order surcharge, free threshold)
  step links_lang node links_lang_check.mjs "$PREVIEW_THEME_ID"   # 1.01 audit MP06-05: related-product link blocks in the page language (16 langs)
  step home_cert node home_cert_check.mjs "$PREVIEW_THEME_ID"   # 1.01 audit MP06-06/07 + 200P: DGT badge only confirmed SKUs, empty search <=6 neutral, home row no gap
  step title_len node title_len_check.mjs "$PREVIEW_THEME_ID"   # 1.01 SEO: title <=70, returnFees customer responsibility
  step intro node intro_check.mjs "$PREVIEW_THEME_ID"   # 1.01 contract: mp_text.intro under H1 + tipos intro/description
  step search_pm python3 search_pm_check.py "$PREVIEW_THEME_ID"   # 1.01 search «model + part»: no part of another model, own part first (30 queries)
  step country_sort node country_sort_check.mjs "$PREVIEW_THEME_ID"   # 27.12: country lists sorted by name in the page language (17 langs, PC + phone)
  step blog_dates node blog_dates_check.mjs "$PREVIEW_THEME_ID"   # 27.12 F2: blog dates with genitive month (ru uk pl cs hr el)
  step cartlabel node cartlabel_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 25.12 remove icon in cart has a visible label (20 langs, 390+1280)
  step prevpage node prevpage_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 25.12 finding 77: previous page loads on PC and phone after landing on ?page=N
  step precheck node precheck_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 25.12 PDP block «Comprueba antes de pedir»: present on chargers/batteries/tyres/parts above buy button, absent on scooters/helmets/accessories; output never compared with battery nominal
  step modellinks node modellinks_check.mjs https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 25.12 internal links model+type: PDP 1-3, category 12, targets 200 and indexable
  step empty_pages python3 -I empty_pages_check.py https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 24.12 finding 75: pager must not lead to an empty last page
  step menu_typo python3 -I menu_typo_check.py https://tienda.mi-patin.es "$PREVIEW_THEME_ID"   # 29.12 no known typos («Seria A+») and no empty items in menu/model lists, 17 langs
  step wide node wide_check.mjs "$PREVIEW_THEME_ID"   # 21.12 nothing wider than 390 px, 20 langs
  step search_voltage python3 -I search_voltage_check.py "$PREVIEW_THEME_ID"   # 21.12 search with explicit voltage shows no other voltage
  step an_checks node an_checks.mjs "$PREVIEW_THEME_ID"   # 21.12 scooter row filled, sticky bar vs footer, online-shop pill on phone, RU/UK day plural
  step logo_min node logo_min.mjs "$PREVIEW_THEME_ID"   # 21.12 ao: logo width >=70 px on phone, 20 langs
  step ao_checks node ao_checks.mjs "$PREVIEW_THEME_ID"   # 21.12 audit 3: favicon, whole photos in grids, sold-out badge
  step ar_equip python3 -I ar_equip_check.py "$PREVIEW_THEME_ID"   # 22.12 «Nuestra selección» helmet+vest on vehicle/helmet/vest pages, 20 langs
  step at_merchant python3 -I at_merchant_check.py "$PREVIEW_THEME_ID"   # 22.12 return-cost line, JSON-LD vehicle transit + restockingFee, envios Canarias/Ceuta note, 20 langs
  step garantia python3 -I garantia_check.py "$PREVIEW_THEME_ID"   # 22.12 «3 años de garantía» without «legal» (home, PDP, category, cart; 20 langs)
  step address python3 -I address_check.py "$PREVIEW_THEME_ID"   # 25.12 one form of address per language (tu: de nl pl it sv nb; vous: the rest); 18 langs, home/PDP/category/cart/search
  step units python3 -I units_check.py "$PREVIEW_THEME_ID"   # 23.12 unit after a number in ru/uk/ar spec chips must be Latin
  step lcp node lcp_check.mjs "$PREVIEW_THEME_ID"   # 20.12 LCP/HTML-size/blocking-script regression guard (lab, phone emulation)
  step chg_langs node chg_langs.mjs "$OUT/chg"          # 18.12 R30: charger picker equal in all languages
  step reviews node reviews.mjs "$OUT/reviews"   # Judge.me widget/badge/translations (category thread, R38)
  # R38 (Alex 18.12 «отступы»): overflow, cut rows, uneven gaps, stuck elements. The step was lost 18-21.12 when a second copy of
  # gate.sh overwrote this one in the shared folder; back since the two copies were merged (21.12, weekly optimisation).
  step spacing node spacing.mjs "$OUT/spacing"
}
lane_b() {
  step align env ALIGN_LANGS=$VL node align.mjs
  step layout_qa node "$TOOLS/monitor/layout_qa.js" "$OUT/layout_qa" "$QL"
  step verstka node "$TOOLS/verstka/check.js" "$OUT/verstka" "$QL" 390,1280
  if want layout; then while [ ! -f "$OUT/check.rc" ]; do sleep 5; done; fi   # layout.mjs needs the locale list from check.py
  step layout node layout.mjs
}
if [ "${GATE_LANES:-1}" = 2 ]; then lane_a & lane_b & else ( lane_b; lane_a ) & fi
wait $(jobs -p | grep -vx "${LOCKPID:-x}")
# 21.12 (Alex «запусти тестирование»): buyer journey in a real browser: search -> card -> cart + / − / remove, double click, long name,
# sold-out, colour/size tiles, RTL, country selector, account redirect, contact/newsletter validation. No checkout here (journey has 4).
if [ "$MODE" = fast ]; then step compra env LANGS=es,uk VIEWS=390,1280 CHECKOUT=0 node compra.mjs "$OUT"; else step compra env LANGS=es,de,ru,uk VIEWS=390,1280 CHECKOUT=0 node compra.mjs "$OUT"; fi
step speed node speed.mjs "$OUT"   # alone: Lighthouse needs a quiet line
# 21.12: the 4 test checkouts are the LAST thing of the gate. After them the shop answers 429 for some minutes; when journey
# ran in the middle, the next step (visual) was blind and had to be repeated (+23 min).
step journey node journey.mjs "$OUT"   # 4 checkouts max (Cloudflare)
cp livecheck-out/report.md "$OUT/check-report.md" 2>/dev/null
echo "TOTAL $(( $(date +%s) - T_RUN ))" >> "$OUT/timing.txt"; echo "COLA $(( T_RUN - T_START ))" >> "$OUT/timing.txt"
export GATE_ONLY="$ONLY" GATE_MODE="$MODE"
# 28.12 (Alex, card «блокирует только новое»): verdict by regression against the last full gate of the published theme, see gate_base.py
GATE_MAIN=$(curl -s -m 30 -A 'mp-livecheck/1.1' https://tienda.mi-patin.es/ | grep -o 'Shopify\.theme = {[^}]*"role":"main"' | grep -o '"id":[0-9]*' | head -1 | cut -d: -f2)
export GATE_MAIN GATE_HERE="$HERE" GATE_ROOT="$(dirname "$OUT")"
python3 - "$OUT" "$ID" <<'PY'
import json, os, re, sys
out, pid = sys.argv[1], sys.argv[2]
only = [x for x in os.environ.get("GATE_ONLY", "").split(",") if x]
probs, notes = [], []
def lines(f, pat):
    p = os.path.join(out, f)
    # 21.12: with only=<steps> the reports of the other steps do not exist on purpose; they used to be listed as
    # «no se ejecutó» problems (a run with only=spacing showed 10 false problems)
    if only and not os.path.exists(p) and os.path.splitext(f)[0] not in only: return []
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
notes += [f"scripts: {l[5:].strip()}" for l in (lines("gate_sync.txt", None) if os.path.exists(os.path.join(out, "gate_sync.txt")) else []) if l.startswith(("SYNC SIN PUBLICAR", "SYNC CONFLICTO", "SYNC NO COMPROBADO"))]
notes += [f"red: {l}" for l in (lines("mp_net.log", None) if os.path.exists(os.path.join(out, "mp_net.log")) else []) if " FALLO " in l][:20]
notes += [f"repetido: {l}" for l in (lines("reintentos.txt", None) if os.path.exists(os.path.join(out, "reintentos.txt")) else [])]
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
probs += [f"recorrido: {x}" for x in section("compra.txt", "## Compra")]
notes += [f"recorrido: {x}" for x in section("compra.txt", "## Notas")]
probs += [f"envío por país: {x}" for x in section("envio_paises.txt", "## Problemas")]
probs += [f"límites de envío: {x}" for x in section("limites_envio.txt", "## Problemas")]
notes += [f"límites de envío: {x}" for x in section("limites_envio.txt", "## Notas")]
probs += [f"filtros: {x}" for x in section("filtros.txt", "## Problemas")]
notes += [f"filtros: {x}" for x in section("filtros.txt", "## Notas")]
notes += [f"envío por país: {x}" for x in section("envio_paises.txt", "## Notas")]
probs += [f"vacíos: {x}" for x in section("vacios.txt", "## Vacíos")]
notes += [f"vacíos: {x}" for x in section("vacios.txt", "## Avisos vacíos")]
probs += [f"menú: {x}" for x in section("menu.txt", "## Menú")]
notes += [f"menú: {x}" for x in section("menu.txt", "## Avisos menú")]
probs += [f"familias: {x}" for x in section("familias.txt", "## Familias")]
probs += [f"liquid_errors: {l.strip()}" for l in lines("liquid_errors.txt", None) if l.strip() and not l.startswith("LIQUID OK")]
probs += [f"logo_tag: {l.strip()}" for l in lines("logo_tag.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"catalog_i18n: {l.strip()}" for l in lines("catalog_i18n.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"model_titles: {l.strip()}" for l in lines("model_titles.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"catalog_terms: {l.strip()}" for l in lines("catalog_terms.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"catalog_titles: {l.strip()}" for l in lines("catalog_titles.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"phone: {l.strip()}" for l in lines("phone.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"laborables: {l.strip()}" for l in lines("laborables.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"aj_fixes: {l.strip()}" for l in lines("aj_fixes.txt", None) if l.strip() and "0 problems" not in l and not l.startswith("[agent-proxy]") and " — connect_rejected" not in l and not l.startswith(("If a host", "Use the Read"))]
probs += [f"spec_es: {l.strip()}" for l in lines("spec_es.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"search_voltage: {l.strip()}" for l in lines("search_voltage.txt", None) if l.strip() and l.startswith("BAD")]
probs += [f"an_checks: {l.strip()}" for l in lines("an_checks.txt", None) if l.strip() and re.match(r"(home:|product PC:|pill |ru:|uk:)", l.strip())]
probs += [f"logo_min: {l.strip()}" for l in lines("logo_min.txt", None) if l.strip().endswith("BAD")]
probs += [f"ao_checks: {l.strip()}" for l in lines("ao_checks.txt", None) if "BAD" in l]
probs += [f"ar_equip: {l[2:].strip()}" for l in lines("ar_equip.txt", None) if l.startswith("- ")]
probs += [f"at_merchant: {l[2:].strip()}" for l in lines("at_merchant.txt", None) if l.startswith("- ")]
probs += [f"garantia: {l[2:].strip()}" for l in lines("garantia.txt", None) if l.startswith("- ")]
probs += [f"address: {l[2:].strip()}" for l in lines("address.txt", None) if l.startswith("- ")]
probs += [f"units: {l[2:].strip()}" for l in lines("units.txt", None) if l.startswith("- ")]
probs += [f"wide: {l.strip()}" for l in lines("wide.txt", None) if l.strip() and "0 problems" not in l and not l.startswith(("[agent-proxy]", "If a host", "Use the Read")) and " — connect_rejected" not in l]
probs += [f"pagination: {l.strip()}" for l in lines("pagination.txt", None) if l.strip() and "0 problems" not in l and not l.startswith(("[agent-proxy]", "If a host", "Use the Read")) and " — connect_rejected" not in l]
probs += [f"phone_pattern: {l.strip()}" for l in lines("phone_pattern.txt", None) if l.strip() and "0 problems" not in l and not l.startswith(("[agent-proxy]", "If a host", "Use the Read")) and " — connect_rejected" not in l]
probs += [f"search_modelo: {l.strip()}" for l in lines("search_modelo.txt", None) if l.startswith("  ")]
probs += [f"search_neg: {l.strip()}" for l in lines("search_neg.txt", None) if l.startswith("  ")]
probs += [f"bing: {l.strip()}" for l in lines("bing.txt", None) if l.startswith("  ")]
probs += [f"gx_kit: {l.strip()}" for l in lines("gx_kit.txt", None) if l.startswith("  ")]
probs += [f"home_volt: {l.strip()}" for l in lines("home_volt.txt", None) if l.startswith("  ")]
probs += [f"cart_pag: {l.strip()}" for l in lines("cart_pag.txt", None) if l.startswith("  ")]
probs += [f"drawer_sync: {l.strip()}" for l in lines("drawer_sync.txt", None) if l.startswith("  ")]
probs += [f"alt_cover: {l.strip()}" for l in lines("alt_cover.txt", None) if l.startswith("  ")]
probs += [f"gx_volt: {l.strip()}" for l in lines("gx_volt.txt", None) if l.startswith("  ")]
probs += [f"gx_pre: {l.strip()}" for l in lines("gx_pre.txt", None) if l.startswith("  ")]
probs += [f"garage_find: {l.strip()}" for l in lines("garage_find.txt", None) if l.startswith("  ")]
probs += [f"hdr_sticky: {l.strip()}" for l in lines("hdr_sticky.txt", None) if l.startswith("  ")]
probs += [f"hdr_overlap: {l.strip()}" for l in lines("hdr_overlap.txt", None) if l.startswith("  ")]
probs += [f"model_fields: {l.strip()}" for l in lines("model_fields.txt", None) if l.startswith("  ")]
probs += [f"recs: {l.strip()}" for l in lines("recs.txt", None) if "<<BAD" in l or l.startswith("  ")]
probs += [f"home_rows: {l.strip()}" for l in lines("home_rows.txt", None) if l.startswith("  ")]
probs += [f"menu_hover: {l.strip()}" for l in lines("menu_hover.txt", None) if l.startswith("  ")]
probs += [f"menu_panel: {l.strip()}" for l in lines("menu_panel.txt", None) if l.startswith("  ")]
probs += [f"country_sort: {l.strip()}" for l in lines("country_sort.txt", None) if l.startswith("  ")]
probs += [f"blog_dates: {l.strip()}" for l in lines("blog_dates.txt", None) if l.startswith("  ")]
probs += [f"menu_301: {l.strip()}" for l in lines("menu_301.txt", None) if l.startswith("  ")]
probs += [f"cartlabel: {l.strip()}" for l in lines("cartlabel.txt", None) if l.startswith("  ")]
probs += [f"prevpage: {l.strip()}" for l in lines("prevpage.txt", None) if l.startswith("  ")]
probs += [f"precheck: {l.strip()}" for l in lines("precheck.txt", None) if l.startswith("  ")]
probs += [f"modellinks: {l.strip()}" for l in lines("modellinks.txt", None) if l.startswith("  ")]
probs += [f"empty_pages: {l.strip()}" for l in lines("empty_pages.txt", None) if l.startswith("  ")]
probs += [f"menu_typo: {l.strip()}" for l in lines("menu_typo.txt", None) if l.startswith("  ")]
probs += [f"gpsr: {l.strip()}" for l in lines("gpsr.txt", None) if l.strip() and "0 problems" not in l]
probs += [f"lcp: {l.strip()}" for l in lines("lcp.txt", None) if l.strip() and ": LCP " not in l.split("ms")[0][-12:] and ("> " in l or "error" in l)]
probs += [f"chg_langs: {l.strip()}" for l in lines("chg_langs.txt", None) if l.strip() and not l.startswith("CARGADORES OK")]
probs += [f"handles_logic: {x}" for x in section("handles_logic.txt", "## Problemas")]
probs += [f"handles_urls: {x}" for x in section("handles_urls.txt", "## Problemas")]
probs += [f"ag_checks: {x}" for x in section("ag_checks.txt", "## Problemas")]
notes += [f"familias: {x}" for x in section("familias.txt", "## Avisos familias")]
_sp = lines("spacing.txt", None)
probs += [f"spacing: {l.strip()}" for l in _sp if re.match(r"^\d+px /", l.strip())]
if _sp and not any(l.startswith(("ESPACIADO OK", "ESPACIADO:")) for l in _sp): probs.append("spacing: el script no terminó o quedó ciego: " + " ".join(_sp[:2])[:160])
probs += [f"reseñas: {l.strip()}" for l in lines("reviews.txt", None)[1:] if l.strip() and not l.startswith("RESEÑAS OK")]
notes += [f"compra: {x}" for x in section("journey.txt", "## Notas")]
notes += [f"velocidad: {x}" for x in section("speed.txt", "### Medidas")]
probs += [f"layout_qa: {l}" for l in lines("layout_qa.txt", None) if re.match(r"^P[0-2] ", l)]
rj = os.path.join(out, "verstka", "results.json")
if os.path.exists(rj):
    norm = lambda x: re.sub(r'#[\w-]*__|#product-card[\w-]*|#shopify-block-[\w-]*', '', x or '')
    sys.path.insert(0, os.getcwd()); import verstka_base
    for r in json.load(open(rj)):
        if r.get("error"): probs.append(f"verstka: {r['type']} {r['lang']} {r['width']}: {r['error']}")
        s2 = r.get("res") or {}
        if (s2.get("hscroll") or 0) > 1: probs.append(f"verstka: {r['type']} {r['lang']} {r['width']}: desplazamiento horizontal {s2['hscroll']}px")
    # errors: things a visitor sees broken; the rest (text near screen edge, inner scrollers, empty wrappers, text inside a
    # closed <details>) = notes. 24.12: what the LIVE theme shows identically (baseline run VERSTKA_BASE=<gate dir of the live
    # theme>) is a note «igual que en vivo», not a problem of this copy; anything the baseline does not have stays a problem.
    grp = verstka_base.collect(rj); bj = os.path.join(os.environ.get("VERSTKA_BASE", ""), "verstka", "results.json")
    base = verstka_base.collect(bj) if os.environ.get("VERSTKA_BASE") and os.path.exists(bj) else None
    new, same = verstka_base.split(grp, base)
    for (hard, k, t, w, sel), (n, ex) in sorted(new.items()):
        (probs if hard else notes).append(f"verstka: {k} {t} {w}px ×{n}: {sel} ({ex})")
    for (hard, k, t, w, sel), (n, ex) in sorted(same.items()):
        notes.append(f"verstka (igual que en vivo): {k} {t} {w}px ×{n}: {sel} ({ex})")
elif not only or "verstka" in only:
    probs.append("verstka: no se ejecutó")
for f in ("check", "structure", "align", "layout_qa", "visual", "verstka", "layout", "console", "i18n", "speed", "seo", "journey", "pais", "limites_envio", "regress", "seo_guard", "seo_ref", "vacios", "pagination", "phone_pattern", "search_modelo", "search_neg", "bing", "gx_kit", "home_volt", "cart_pag", "drawer_sync", "alt_cover", "menu_301", "gx_volt", "gx_pre", "garage_find", "hdr_sticky", "hdr_overlap", "model_fields", "recs", "home_rows", "menu_hover", "menu_panel", "country_sort", "blog_dates", "cartlabel", "prevpage", "precheck", "modellinks", "empty_pages", "menu_typo", "menu", "familias", "reviews", "spacing", "ag_checks", "liquid_errors", "chg_langs", "handles_logic", "handles_urls", "logo_tag", "gpsr", "catalog_i18n", "catalog_titles", "catalog_terms", "model_titles", "phone", "laborables", "aj_fixes", "spec_es", "search_voltage", "an_checks", "logo_min", "ao_checks", "ar_equip", "at_merchant", "garantia", "address", "units", "wide", "lcp", "compra", "envio_paises", "filtros") + (("kit", "kitreg") if os.environ.get("GATE_KIT") == "1" else ()):
    if only and f not in only: continue
    rc = os.path.join(out, f + ".rc")
    if not os.path.exists(rc): probs.append(f"{f}: no terminó"); continue
    # Fable 17.12: exit code != 0 without any problem line of that script = the script itself broke (17.12 12:48: «Cannot find
    # package playwright» in align.mjs was counted as 0 problems); layout_qa / verstka always exit 0 -> require their last line.
    code = open(rc).read().strip()
    pref = {"console": "consola", "i18n": "idiomas", "speed": "velocidad", "journey": "compra", "compra": "recorrido", "envio_paises": "envío por país", "limites_envio": "límites de envío", "regress": "regresión", "pais": "país", "seo_guard": "guardia SEO", "seo_ref": "estándar SEO", "kitreg": "kit", "vacios": "vacíos", "menu": "menú", "reviews": "reseñas"}.get(f, f) + ":"
    if code != "0" and not any(x.startswith(pref) for x in probs):
        probs.append(f"{f}: terminó con código {code} sin informe de problemas: el script se rompió, ver {f}.txt")
    end = {"layout_qa": "PROBLEMS layout_qa:", "verstka": "done ", "vacios": "done vacios"}.get(f)
    if end and not any(l.startswith(end) for l in lines(f + ".txt", None)):
        probs.append(f"{f}: no llegó al final (falta «{end.strip()}» en {f}.txt): resultado incompleto")
chg = section("visual.txt", "## Cambios")
# 18.12: one defect seen in 20 languages × 2 widths was 40 lines (390 lines on 18.12, the real empty button got lost).
# Group by the defect itself: «[es 390px] /ar/collections/x: …» → «/collections/x: … ×N (es,ar · 390,1280)».
LOC = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk".split()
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
# 28.12: problems that the last full gate of the published theme also has do not block this version (gate_base.py)
sys.path.insert(0, os.environ.get("GATE_HERE", "."))
known, base_dir, base_why = [], "", "módulo gate_base no disponible"
try:
    import gate_base
    base_dir, base_why = ("", "pasada parcial") if only else gate_base.find(os.environ.get("GATE_ROOT", ""), os.environ.get("GATE_MAIN", ""), pid, os.environ.get("GATE_BASELINE", ""))
    if base_dir:
        bg = {}
        for bl in open(os.path.join(base_dir, "problemas-todos.txt"), encoding="utf-8").read().splitlines():
            if bl.strip(): bg[_key(bl)[0]] = 1
        by_key = dict(zip(groups.keys(), probs))
        new_k, known_k = gate_base.split(list(groups.keys()), list(bg))
        probs, known = [by_key[k] for k in new_k], [by_key[k] for k in known_k]
except Exception as e:
    base_dir, base_why = "", f"referencia no usada ({type(e).__name__}: {e})"
ok = not probs
tm = dict(l.split() for l in lines("timing.txt", None) if len(l.split()) == 2 and l.split()[1].isdigit())
mins = lambda k: f"{int(tm.get(k, 0)) // 60}:{int(tm.get(k, 0)) % 60:02d}"
# 429 seen by any script (they retry; many of them = another crawl ran at the same time, or use GATE_LANES=1)
n429 = {f[:-4]: sum(l.count("429") for l in lines(f, None)) for f in sorted(os.listdir(out)) if f.endswith(".txt") and f not in ("timing.txt", "lock.txt")}
n429 = {k: v for k, v in n429.items() if v}
verdict = ('GATE OK — 0 problemas' if ok else f'NO PASA — {len(probs)} problemas distintos ({len(probs_raw)} líneas)')
if base_dir:
    ref = f"{len(known)} ya están en el tema publicado {os.environ.get('GATE_MAIN', '')}, referencia {os.path.basename(base_dir)}"
    verdict = (f"GATE OK — 0 problemas nuevos ({ref})" if ok else f"NO PASA — {len(probs)} problemas nuevos ({ref})")
else:
    notes.insert(0, f"sin referencia del tema publicado, bloquean todas las líneas: {base_why}")
if ok and os.environ.get("GATE_MODE") == "fast":   # 18.12 (Alex: links + translations ALWAYS on all languages)
    verdict = "RÁPIDO OK — 0 problemas en es,en,ru,uk (NO vale para publicar: para la tarjeta hace falta el gate completo, 17 idiomas)"
if only:  # partial re-run while fixing: never a reason for a publish card
    verdict = f"PARCIAL (solo {', '.join(only)}; NO vale para publicar, falta el gate completo) — " + ('0 problemas en estos pasos' if ok else f'{len(probs)} problemas')
notes.insert(0, f"tiempos ({os.environ.get('GATE_MODE', '')}): total {mins('TOTAL')} + cola {mins('COLA')} · " + ", ".join(f"{k} {mins(k)}" for k in tm if k not in ("TOTAL", "COLA")))
if n429: notes.append("menciones de 429 en las salidas: " + ", ".join(f"{k} {v}" for k, v in n429.items()))
s = [f"# GATE copia {pid}: {verdict}",
     f"Cambios visuales a revisar (no son errores, confirmar que son intencionados): {len(chg)} → visual/<página>_cmp.png", ""]
s += ["## Problemas"] + [f"- {p}" for p in probs[:300]]
if known: s += ["", f"## Ya en el tema publicado (no bloquean esta versión, hay que arreglarlos; {len(known)})"] + [f"- {p}" for p in known[:300]]
s += ["", "## Cambios visuales"] + [f"- {c}" for c in chg]
s += ["", f"## Notas (no bloquean, {len(notes)})"] + [f"- {n}" for n in notes[:150]]
open(os.path.join(out, "summary.md"), "w").write("\n".join(s) + "\n")
open(os.path.join(out, "problemas-todos.txt"), "w").write("\n".join(probs_raw) + "\n")   # every line before grouping
print("\n".join(s[:2] + s[3:40]))
sys.exit((0 if ok else 1) if not only else (3 if ok else 1))
PY

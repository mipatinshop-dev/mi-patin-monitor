#!/usr/bin/env python3
"""MENÚ (18.12, Alex: empty «Iluminación» / «Guardabarros» groups, «Patinetes/Bicicletas» first in Recambios, odd tabs).
Reads the menu trees that vacios.mjs wrote (OUT/menu-<lang>.json, real desktop mega-menu after hover) and checks:
1. every menu link opens a page WITH products (collection / sub-filter pages: ≥1 product card) or a normal page (HTTP 200);
2. labels are translated: in a non-Spanish language a label equal to the Spanish one is an error, unless it is a brand /
   model name (menu_aprobado.json «sin_traducir»: words that stay the same everywhere);
3. the Spanish menu equals the APPROVED menu (menu_aprobado.json «arbol»): any tab / group / link added, removed, renamed or
   moved = error «menú distinto del aprobado». Intended change → `python3 menu.py OUT --aprobar` after Alex / the menu
   thread agreed, commit the json. Hard rules («reglas»): links that may never appear under a tab (vehicles in Recambios…).
Usage: [PREVIEW_THEME_ID=<id>] python3 menu.py OUT [--aprobar]
"""
import json, os, re, sys, time, urllib.request

BASE = os.environ.get("STORE", "https://tienda.mi-patin.es")
PV = os.environ.get("PREVIEW_THEME_ID", "").strip()
UA = "Mozilla/5.0 (compatible; mp-livecheck/1.1)"
HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, "menu_aprobado.json")
# palabras idénticas al español que son correctas en ese idioma (pt/it comparten raíz); NO ampliar sin comprobarlo en la tienda
IGUAL = {"pt": {"adaptadores", "azul", "básicos", "conector", "estilo", "multicolor", "por problema", "verde", "violeta"}, "it": {"verde"}, "ro": {"conector", "multicolor", "verde"}}


def get(path, tries=4):
    url = BASE + path + (("&" if "?" in path else "?") + "preview_theme_id=" + PV if PV else "")
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40)
            b = r.read().decode("utf-8", "replace"); time.sleep(1); return 200, b
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                time.sleep(20 * (i + 1)); continue
            return e.code, ""
        except Exception:
            time.sleep(5)
    return 0, ""


def flat(tree):
    """[(path, label, href)] in menu order: path = «Tab» / «Tab > Group» / «Tab > Group > Link»."""
    out = []
    for t in tree:
        out.append((t["label"], t["label"], t.get("href")))
        for g in t.get("groups") or []:
            out.append((f"{t['label']} > {g['label']}", g["label"], g.get("href")))
            for k in g.get("kids") or []:
                out.append((f"{t['label']} > {g['label']} > {k['label']}", k["label"], k.get("href")))
    return out


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "livecheck-out"
    p_es = os.path.join(out, "menu-es.json")
    if not os.path.exists(p_es):
        print("## Menú\n- SCRIPT CIEGO: falta menu-es.json (vacios.mjs no leyó el menú del ordenador)"); sys.exit(1)
    es = json.load(open(p_es))
    if "--aprobar" in sys.argv:
        spec = json.load(open(SPEC)) if os.path.exists(SPEC) else {}
        spec["arbol"] = [[a, h] for a, _, h in flat(es)]
        spec["aprobado"] = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
        json.dump(spec, open(SPEC, "w"), ensure_ascii=False, indent=1)
        print(f"menu_aprobado.json: {len(spec['arbol'])} entradas aprobadas"); return
    spec = json.load(open(SPEC)) if os.path.exists(SPEC) else {}
    errs, notes = [], []
    F = flat(es)
    if not F:
        errs.append("SCRIPT CIEGO: menú es vacío")
    # 1. links → page with products
    seen = set()
    for path, label, href in F:
        if not href or href in seen or not href.startswith("/"):
            continue
        seen.add(href)
        st, html = get(href)
        if st != 200:
            errs.append(f"enlace del menú «{path}» → {href}: HTTP {st}"); continue
        if href.startswith("/collections/") and href.count("/") >= 2:
            n = html.count("<product-card")
            if n == 0 and "mp-hub" not in html and "mp-sell" not in html:
                errs.append(f"enlace del menú «{path}» → {href}: página sin productos")
    # 2. translations
    keep = set(w.lower() for w in spec.get("sin_traducir", []))
    for f in sorted(os.listdir(out)):
        m = re.match(r"menu-([a-z]{2})\.json$", f)
        if not m or m.group(1) == "es":
            continue
        lang = m.group(1); T = flat(json.load(open(os.path.join(out, f))))
        # a long language (el, ...) can push the last top tabs (Blog, Ayuda) into the theme's overflow tab «More» (no href, no children): not a missing item
        if len(T) < len(F) and T and not T[-1][2] and " > " not in T[-1][0]:
            notes.append(f"[{lang}] menú PC: las últimas pestañas ({len(F) - len(T) + 1}) caben en la pestaña desplegable «{T[-1][1]}» (ancho 1280 px)")
            F2 = F[:len(T) - 1]; T2 = T[:-1]
        else:
            F2, T2 = F, T
        if len(T2) != len(F2):
            errs.append(f"[{lang}] el menú tiene {len(T)} entradas y el español {len(F)}: falta o sobra algo"); continue
        for (pe, le, he), (pt, lt, ht) in zip(F2, T2):
            if le.strip().lower() in IGUAL.get(lang, ()):
                continue   # palabra que se escribe igual en ese idioma (comprobado en el sitio vivo 18.12)
            if lt.strip().lower() == le.strip().lower() and re.search(r"[a-záéíóúñ]{3}", le.lower()) and le.lower() not in keep \
                    and not any(w in le.lower() for w in keep if len(w) >= 3):
                errs.append(f"[{lang}] menú sin traducir: «{pe}»")
            hn = re.sub(r"^/[a-z]{2}(?=/)", "", ht or "");
            # los handles de colección van traducidos (menu_301_check comprueba que resuelven): solo se exige que sigan siendo /collections/<handle>
            loc_ok = he.startswith("/collections/") and hn.startswith("/collections/") and hn.count("/") == he.count("/") and not he.count("/") > 2 if False else (he.startswith("/collections/") and hn.startswith("/collections/") and hn.count("/") == he.count("/"))
            if (he or "") != hn and he and hn and not loc_ok:
                errs.append(f"[{lang}] menú «{pe}» enlaza a {ht} y en español a {he}")
    # 3. approved menu + hard rules
    for tab_href, banned in (spec.get("reglas", {}).get("prohibido_bajo") or {}).items():
        for t in es:
            if t.get("href") == tab_href:
                for g in t.get("groups") or []:
                    for h in [g.get("href")] + [k.get("href") for k in g.get("kids") or []]:
                        if h in banned:
                            errs.append(f"menú: «{t['label']}» contiene {h} (regla: no va bajo esta pestaña)")
    if spec.get("arbol"):
        ap = [tuple(x) for x in spec["arbol"]]; now = [(a, h) for a, _, h in F]
        if ap != now:
            gone = [a for a in ap if a not in now]; new = [a for a in now if a not in ap]
            moved = [a for a in now if a in ap and now.index(a) != ap.index(a)] if not gone and not new else []
            for a, h in gone[:15]: errs.append(f"menú distinto del aprobado: falta «{a}» ({h})")
            for a, h in new[:15]: errs.append(f"menú distinto del aprobado: nuevo «{a}» ({h})")
            if moved: errs.append(f"menú distinto del aprobado: orden cambiado (p. ej. «{moved[0][0]}»)")
            notes.append("si el cambio es intencionado y aprobado: python3 menu.py OUT --aprobar y subir menu_aprobado.json")
    else:
        notes.append("no hay menú aprobado (menu_aprobado.json sin «arbol»): orden y entradas no se comparan")
    md = [f"## Menú ({len(errs)})"] + [f"- {e}" for e in errs] + [f"## Avisos menú ({len(notes)})"] + [f"- {n}" for n in notes]
    open(os.path.join(out, "menu.md"), "w").write("\n".join(md) + "\n"); print("\n".join(md))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()

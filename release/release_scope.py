#!/usr/bin/env python3
"""VÍA DE LANZAMIENTO «SOLO LO CAMBIADO» (Alex 18.12: no re-publicar ni re-comprobar todo cada vez; lo ya verificado no puede romperse).
Idea: los scripts GRATIS comprueban SIEMPRE todo (gate.sh, 20 idiomas, enlaces, traducciones, menú, vacíos). La IA DE PAGO
(Sonnet/Fable) mira SOLO lo que cambió respecto a lo publicado. Y un cambio fuera de lo declarado = bloqueo.
Pasos de un lanzamiento:
 1. Copia = duplicado del tema PUBLICADO + SOLO los archivos declarados en release.json (nada más se toca).
 2. gate.sh <copia> (todo gratis, todos los idiomas). Debe dar «GATE OK».
 3. python3 release_scope.py <carpeta del gate> release.json
      · lee visual/visual.json del gate (copia contra publicado, 14 tipos de página × anchos): qué páginas cambiaron;
      · compara con las páginas declaradas en release.json («paginas_esperadas»: claves de visual.mjs);
      · imprime BLOQUEO si cambió una página NO declarada (algo ya verificado se rompió), y la lista «IA_MIRA» = páginas
        cambiadas y declaradas con sus *_cmp.png: solo eso se manda a la revisión de IA (barata). Páginas iguales = sin IA.
      · con «sin_cambios_visuales»: true y 0 cambios → no hace falta IA.
 4. Tras publicar: monitor externo (theme_watch) lanza vacios + livecheck en la tema nueva (gratis).
release.json: {"id": "<copia>", "archivos": ["snippets/mp-x.liquid", ...], "paginas_esperadas": ["home", "coleccion"], "motivo": "..."}
Salida: GATE_DIR/release-scope.md (+ código 0 = nada inesperado, 1 = bloqueo, 2 = ciego).
"""
import json, os, sys

ALL = ["home", "coleccion", "modelo", "modelo_tipo", "bicis", "producto", "agotado", "patinete", "buscar", "carrito", "blog", "articulo", "envios", "todas"]


def main():
    gd, rj = sys.argv[1], sys.argv[2]
    rel = json.load(open(rj))
    vj = os.path.join(gd, "visual", "visual.json")
    if not os.path.exists(vj):
        print("CIEGO: falta visual/visual.json en el gate (¿se ejecutó visual?)"); sys.exit(2)
    v = json.load(open(vj))
    rows = v.get("res") or []
    if not rows or len(v.get("errors") or []) > len(rows) // 2:
        print("CIEGO: visual.json sin comparaciones suficientes (errores: %d)" % len(v.get("errors") or [])); sys.exit(2)
    # key = <página>_<ancho>: a page is changed if it changed at any width
    changed = sorted({r["key"].rsplit("_", 1)[0] for r in rows if (r.get("pct") or 0) > 0.3})
    exp = set(rel.get("paginas_esperadas") or [])
    unexpected = [c for c in changed if c not in exp]
    ia = [c for c in changed if c in exp]
    same = [p for p in ALL if p not in changed]
    md = [f"# Lanzamiento solo lo cambiado — copia {rel.get('id')} — {rel.get('motivo', '')}",
          f"Archivos declarados: {len(rel.get('archivos') or [])}", f"Páginas cambiadas: {', '.join(changed) or 'ninguna'}",
          f"Páginas SIN cambio (no necesitan IA): {', '.join(same)}"]
    code = 0
    if unexpected:
        code = 1
        md.append("## BLOQUEO: cambió algo que NO estaba declarado (ya verificado y ahora distinto)")
        md += [f"- {u}: ver visual/{u}_*_cmp.png" for u in unexpected]
    md.append("## IA_MIRA (solo esto va a la revisión de pago)")
    md += [f"- {c}: visual/{c}_*_cmp.png" for c in ia] or ["- nada: sin cambios visuales"]
    open(os.path.join(gd, "release-scope.md"), "w").write("\n".join(md) + "\n"); print("\n".join(md)); sys.exit(code)


if __name__ == "__main__":
    main()

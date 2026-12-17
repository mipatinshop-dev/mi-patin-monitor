#!/usr/bin/env python3
"""Idempotente: añade a gate.sh la GUARDIA SEO (seo_guard.py: copia contra el sitio en vivo, nada de SEO se pierde ni se
cambia sin estar en seo_aprobado.json) y la auditoría contra el estándar (tools/seo_ref_audit.py, punto A11 de acciones.md:
0 errores E).  uso: gate_seo_guard_patch.py gate.sh   — aplicar solo cuando no hay ningún gate en marcha."""
import sys
f = sys.argv[1]; s = open(f).read()
if "seo_guard.py" in s:
    print("ya aplicado"); sys.exit(0)
R = [
 ('"$HERE"/pais.py "$HERE"/normativa.json "$HERE"/regress.py', '"$HERE"/pais.py "$HERE"/normativa.json "$HERE"/regress.py "$HERE"/seo_guard.py "$HERE"/seo_guard_pins.json'),
 ('''> "$OUT/regress.txt" 2>&1; echo $? > "$OUT/regress.rc" ) &''',
  '''> "$OUT/regress.txt" 2>&1; echo $? > "$OUT/regress.rc"
  # GUARDIA SEO (17.12, Alex): la copia no puede perder ni cambiar nada de SEO respecto al vivo (cambios a propósito: seo_aprobado.json)
  python3 -I seo_guard.py "$OUT/seo_guard" --aprobado "$HERE/seo_aprobado.json" > "$OUT/seo_guard.txt" 2>&1; echo $? > "$OUT/seo_guard.rc"
  # estándar SEO (etalon-seo.md, A11): 0 errores E en 18 tipos de página
  python3 -I "$TOOLS/seo_ref_audit.py" "$OUT/seo_ref" > "$OUT/seo_ref.txt" 2>&1; echo $? > "$OUT/seo_ref.rc" ) &'''),
 ('''probs += [f"regresión: {x}" for x in section("regress.txt", "## Regresiones")]''',
  '''probs += [f"regresión: {x}" for x in section("regress.txt", "## Regresiones")]
probs += [f"guardia SEO: {x}" for x in section("seo_guard.txt", "## Guardia SEO")]
notes += [f"guardia SEO (aprobado): {x}" for x in section("seo_guard.txt", "### Cambios aprobados")]
notes += [f"guardia SEO (mejora): {x}" for x in section("seo_guard.txt", "### Mejoras")]
_ref = os.path.join(out, "seo_ref", "seo-ref.md")
probs += [f"estándar SEO: {l.strip()}" for l in (open(_ref, errors="replace") if os.path.exists(_ref) else []) if l.startswith("| E |")]'''),
 ('"journey", "pais", "regress"', '"journey", "pais", "regress", "seo_guard", "seo_ref"'),
 ('"regress": "regresión", "pais": "país"', '"regress": "regresión", "pais": "país", "seo_guard": "guardia SEO", "seo_ref": "estándar SEO"'),
]
for a, b in R:
    if a not in s:
        sys.exit("no encuentro: " + a[:70])
for a, b in R:
    s = s.replace(a, b, 1)
open(f, "w").write(s); print("aplicado")

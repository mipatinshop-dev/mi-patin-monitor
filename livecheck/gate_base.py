#!/usr/bin/env python3
"""Verdict of the gate by REGRESSION (Alex 28.12.2026, card «блокирует только новое»).

A full gate never printed «0 problemas» (18–28.12): it always carries lines that the same checks also give on the theme
that is already published (product data, translations, known noise), so every release was decided by reading 30–500
lines by hand. Rule since 28.12: a problem that the last full gate of the PUBLISHED theme also has does not block the
new version; it is listed apart («ya en el tema publicado») and still has to be fixed. Everything else blocks as before.
Never excused, even if the reference has the same line: a blind or broken step (rate limit, challenge, crash,
unfinished), because such a line says «not checked», not «same defect».

Reference = newest full gate folder of the published theme (<root>/<main id>-*/ with problemas-todos.txt, summary not
PARCIAL/RÁPIDO), at most MAX_AGE_DAYS old; GATE_BASELINE=<folder> forces one, GATE_BASELINE=0 switches the rule off.
The gate of the published theme itself has no reference: it is the run that makes one (run it after every publish).
  python3 gate_base.py --selftest
"""
import os, re, sys, time

MAX_AGE_DAYS = 10
BLIND = re.compile(r"SCRIPT CIEGO|HTTP 429|Just a moment|Too Many Requests|sin Shopify\.theme|NO VERIFICADO|BLIND|returned 429|"
                   r"\b429\b|terminó con código|no llegó al final|no se ejecutó|INCOMPLET|TIEMPO AGOTADO|Timeout \d+ ?ms|Lighthouse falló", re.I)


def norm(key):
    """Same defect on two themes = same text once theme ids are taken out."""
    return re.sub(r"\b2\d{11}\b", "<tema>", key).strip()


def is_blind(key):
    return bool(BLIND.search(key))


def split(keys, base_keys):
    """keys: grouped problem keys of this run; base_keys: the same of the reference run.
    -> (new, known): known = also in the reference and not blind."""
    base = {norm(k) for k in base_keys if not is_blind(k)}
    new, known = [], []
    for k in keys:
        (known if (norm(k) in base and not is_blind(k)) else new).append(k)
    return new, known


def find(root, main_id, this_id, forced="", now=None):
    """-> (folder, reason). folder '' when there is no usable reference."""
    if forced == "0":
        return "", "regla desactivada (GATE_BASELINE=0)"
    if forced:
        return (forced, "") if os.path.exists(os.path.join(forced, "problemas-todos.txt")) else ("", f"GATE_BASELINE={forced} sin problemas-todos.txt")
    if not main_id:
        return "", "no se pudo leer el id del tema publicado"
    if main_id == this_id:
        return "", "este gate ES el del tema publicado: sirve de referencia para la próxima versión"
    now = now or time.time(); best = ("", 0)
    try: names = os.listdir(root)
    except OSError: names = []
    for n in names:
        d = os.path.join(root, n); s = os.path.join(d, "summary.md"); p = os.path.join(d, "problemas-todos.txt")
        if not n.startswith(main_id + "-") or not os.path.exists(s) or not os.path.exists(p): continue
        try: head = open(s, encoding="utf-8").readline()
        except OSError: continue
        if "PARCIAL" in head or "RÁPIDO" in head: continue
        m = os.path.getmtime(s)
        if now - m <= MAX_AGE_DAYS * 86400 and m > best[1]: best = (d, m)
    return (best[0], "") if best[0] else ("", f"no hay gate completo del tema publicado {main_id} de los últimos {MAX_AGE_DAYS} días: ejecutarlo tras cada publicación")


def selftest():
    import tempfile
    bad = []
    def t(name, ok):
        if not ok: bad.append(name)
    base = ["catalog_terms: «cámara» en it ×9", "verstka: overlap footer 214753149273", "align: /: NO VERIFICADO (429 tras 3 intentos)"]
    new, known = split(["catalog_terms: «cámara» en it ×9", "wide: header > 390 px", "verstka: overlap footer 214906798425",
                        "align: /: NO VERIFICADO (429 tras 3 intentos)", "gx_kit: terminó con código 1 sin informe"], base)
    t("old defect does not block", "catalog_terms: «cámara» en it ×9" in known)
    t("same defect, other theme id", "verstka: overlap footer 214906798425" in known)
    t("new defect blocks", "wide: header > 390 px" in new)
    t("blind line blocks even if the reference has it", "align: /: NO VERIFICADO (429 tras 3 intentos)" in new)
    t("broken step blocks", "gx_kit: terminó con código 1 sin informe" in new)
    t("no reference -> everything blocks", split(["a: x"], []) == (["a: x"], []))
    with tempfile.TemporaryDirectory() as r:
        def mk(name, head, age_d, probs=True):
            d = os.path.join(r, name); os.makedirs(d)
            open(os.path.join(d, "summary.md"), "w", encoding="utf-8").write(head + "\n")
            if probs: open(os.path.join(d, "problemas-todos.txt"), "w").write("a: x\n")
            ts = time.time() - age_d * 86400; os.utime(os.path.join(d, "summary.md"), (ts, ts)); return d
        mk("111-1220-0900", "# GATE copia 111: NO PASA — 3", 3)
        good = mk("111-1227-0900", "# GATE copia 111: NO PASA — 2", 1)
        mk("111-1228-0900", "# GATE copia 111: PARCIAL (solo x)", 0)
        mk("222-1228-0900", "# GATE copia 222: NO PASA — 1", 0)
        t("newest full gate of the published theme", find(r, "111", "222")[0] == good)
        t("partial runs are not a reference", "1228" not in find(r, "111", "222")[0])
        t("gate of the published theme has none", find(r, "111", "111")[0] == "")
        t("unknown main id", find(r, "", "222")[0] == "")
        t("too old", find(r, "111", "222", now=time.time() + 30 * 86400)[0] == "")
        t("switched off", find(r, "111", "222", forced="0")[0] == "")
        t("forced folder", find(r, "111", "222", forced=good)[0] == good)
    print("gate_base selftest", "FALLO: " + ", ".join(bad) if bad else "ok (13 casos)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else 0)

"""24.12: verstka issues that are IDENTICAL on the live theme are not caused by the copy under test.
collect(results.json) -> {(hard, kind, page type, width, selector tail): [count, example]}   (same grouping gate.sh always used)
split(cur, base) -> (new, same): `same` = keys that also exist in the baseline run of the live theme (reported as notes),
`new` = keys the baseline does not have (stay problems). Without a baseline everything stays `new`.
Selftest: python3 verstka_base.py --selftest"""
import json, os, re, sys

NORM = lambda x: re.sub(r'#[\w-]*__|#product-card[\w-]*|#shopify-block-[\w-]*', '', x or '')

def collect(path):
    grp = {}
    for r in json.load(open(path)):
        s2 = r.get("res") or {}
        for k in ("offscreen", "edge", "overlap", "clipped", "empty", "brokenImg", "screenEdge", "innerScroll"):
            for e in s2.get(k) or []:
                sel = NORM(e.get("box") or e.get("sel") or e.get("a"))
                hard = k in ("offscreen", "overlap", "brokenImg") or (k == "clipped" and "details" not in sel)
                key = (hard, k, r["type"], r["width"], sel[-90:])
                g = grp.setdefault(key, [0, f"{r['lang']}: {str(e.get('text') or e.get('at') or e.get('src') or '')[:60]}"]); g[0] += 1
    return grp

def split(cur, base):
    base = base or {}
    new = {k: v for k, v in cur.items() if k not in base}
    same = {k: v for k, v in cur.items() if k in base}
    return new, same

def _mk(path, items):
    json.dump([{"type": t, "lang": "es", "width": w, "res": {k: [{"box": sel, "text": "x"}]}} for (t, w, k, sel) in items], open(path, "w"))

if __name__ == "__main__" and "--selftest" in sys.argv:
    import tempfile
    d = tempfile.mkdtemp(); a, b = os.path.join(d, "a.json"), os.path.join(d, "b.json")
    foot = ("home", 1280, "overlap", "footer li a")
    _mk(b, [foot]); _mk(a, [foot, ("home", 1280, "overlap", "div.new-defect")])
    new, same = split(collect(a), collect(b))
    ok = len(same) == 1 and len(new) == 1 and "div.new-defect" in list(new)[0][4]
    new2, same2 = split(collect(a), None)
    ok = ok and len(new2) == 2 and not same2   # no baseline: nothing is excused
    print("selftest ok" if ok else "selftest FAILED"); sys.exit(0 if ok else 1)

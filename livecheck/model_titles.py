#!/usr/bin/env python3
"""27.12 gate step: model collection titles («VMAX R40 raserati») must not be translated, 17 languages.
Fetches /{lang}/collections.json itself (<=1 request/s, 429 retry), then collections_check.check kind model_translated.
Usage: python3 -I model_titles.py [--selftest]"""
import json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collections_check as cc
BASE = "https://tienda.mi-patin.es"
UA = "mp-livecheck/1.1"
_last = [0.0]
def jget(path):
    for i in range(4):
        w = 1.0 - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        _last[0] = time.time()
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(BASE + path, headers={"User-Agent": UA}), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
        time.sleep(10 * (i + 1))
    raise RuntimeError("SCRIPT CIEGO: HTTP 429 " + path)
def fetch(lang, get=jget):
    pre = "" if lang == "es" else "/" + lang
    out, pg = [], 1
    while True:
        d = get(f"{pre}/collections.json?limit=250&page={pg}").get("collections", [])
        if not d: return out
        out += d; pg += 1
def problems(es, per_lang):
    E = {c["id"]: c for c in es}; P = []
    for l, cols in per_lang.items():
        for c in cols:
            e = E.get(c["id"])
            if e:
                for k, m in cc.check(e, c, l):
                    if k == "model_translated": P.append(f"[{l}] {e['handle']}: {m}")
    return P
def selftest():
    es = [dict(id=1, handle="vmax", title="VMAX R40 raserati", products_count=5), dict(id=2, handle="frenos", title="Frenos", products_count=5)]
    good = {"de": [dict(es[0]), dict(es[1], title="Bremsen")]}
    bad = {"de": [dict(es[0], title="VMAX R40 Rasierer"), dict(es[1], title="Bremsen")]}
    assert not problems(es, good) and len(problems(es, bad)) == 1
    pages = {"/collections.json?limit=250&page=1": {"collections": [1]}}
    assert fetch("es", lambda p: pages.get(p, {"collections": []})) == [1]
    print("selftest OK (bad sample fails, good passes)")
if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest(); sys.exit(0)
    es = fetch("es"); per = {l: fetch(l) for l in cc.LANGS}
    P = problems(es, per)
    print("\n".join(P) if P else "0 problems", f"({len(es)} collections, {len(per)} langs)")

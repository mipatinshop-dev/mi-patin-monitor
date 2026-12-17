#!/usr/bin/env python3
"""Speed via the free PageSpeed Insights API (no key, few calls): home, a collection, a product x mobile/desktop.
Fails: LCP > 2.5 s, CLS > 0.1, score down >10 points vs the 7-day median. Usage: python3 -I psi.py SNAPDIR OUTDIR"""
import statistics, sys, os, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
snap, out = sys.argv[1], sys.argv[2]; R = Report("psi")
URLS = ["https://tienda.mi-patin.es/", "https://tienda.mi-patin.es/collections/cargadores", "https://tienda.mi-patin.es/products/cargador-36v-3a-original-ninebot-g65"]
hist = load(f"{snap}/psi.json", {})
for u in URLS:
    for strat in ("mobile", "desktop"):
        c, t, _ = get("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?" + urllib.parse.urlencode({"url": u, "strategy": strat, "category": "performance"}))
        if c != 200: R.i(f"{strat} {u}: API HTTP {c} {t[:120]}"); time.sleep(5); continue
        j = json.loads(t); a = j["lighthouseResult"]["audits"]; sc = round(j["lighthouseResult"]["categories"]["performance"]["score"] * 100)
        lcp = a["largest-contentful-paint"]["numericValue"] / 1000; cls = a["cumulative-layout-shift"]["numericValue"]
        k = f"{strat} {u}"; h = hist.setdefault(k, [])
        R.i(f"{k}: score {sc}, LCP {lcp:.1f} s, CLS {cls:.2f}")
        if lcp > 2.5: R.p("P2", f"{k}: LCP {lcp:.1f} s (> 2,5 s)")
        if cls > 0.1: R.p("P2", f"{k}: CLS {cls:.2f} (> 0,1)")
        if len(h) >= 3 and sc < statistics.median(h[-7:]) - 10: R.p("P1", f"{k}: velocidad cae a {sc} (mediana {statistics.median(h[-7:])})")
        h.append(sc); hist[k] = h[-14:]
save(f"{snap}/psi.json", hist); R.write(out)

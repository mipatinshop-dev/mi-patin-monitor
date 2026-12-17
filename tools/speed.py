"""Daily speed with Lighthouse CLI on the GitHub runner (free, no API key): 3 pages x mobile/desktop.
Problems: LCP > 2.5 s, CLS > 0.1, performance score < 50. Writes out/speed.md."""
import json, os, subprocess
URLS = ["https://tienda.mi-patin.es/", "https://tienda.mi-patin.es/collections/cargadores", "https://tienda.mi-patin.es/products/cargador-36v-3a-original-ninebot-g65"]
P, I = [], []
os.makedirs("out", exist_ok=True)
for u in URLS:
    for form in ("mobile", "desktop"):
        cmd = ["npx", "--yes", "lighthouse@12", u, "--only-categories=performance", "--output=json", "--output-path=out/lh.json", "--quiet",
               "--chrome-flags=--headless=new --no-sandbox"] + (["--preset=desktop"] if form == "desktop" else [])
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        try: j = json.load(open("out/lh.json"))
        except Exception: I.append(f"{form} {u}: lighthouse falló {r.stderr[-200:]}"); continue
        a = j["audits"]; sc = round((j["categories"]["performance"]["score"] or 0) * 100)
        lcp = a["largest-contentful-paint"]["numericValue"] / 1000; cls = a["cumulative-layout-shift"]["numericValue"]
        I.append(f"{form} {u}: score {sc}, LCP {lcp:.1f} s, CLS {cls:.2f}")
        if lcp > 2.5: P.append(f"P2 {form} {u}: LCP {lcp:.1f} s (> 2,5 s)")
        if cls > 0.1: P.append(f"P2 {form} {u}: CLS {cls:.2f} (> 0,1)")
        if sc < 50: P.append(f"P1 {form} {u}: puntuación de velocidad {sc}")
open("out/speed.md", "w").write("# speed\n\n" + "\n".join("- " + x for x in P) + "\n\n## Info\n" + "\n".join("- " + x for x in I) + "\n")
print(open("out/speed.md").read())

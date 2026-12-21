"""19.12 gate step (Alex/GPSR art.19): EWHEEL-brand product pages show the manufacturer block (name, address, e-mail) in all 20 languages;
other brands must NOT show it (their data comes from eWheel later). Usage: python3 gpsr_check.py <themeId|live>"""
import sys, time, urllib.request, http.cookiejar, re
tid = sys.argv[1] if len(sys.argv) > 1 else "live"
q = "" if tid == "live" else f"?preview_theme_id={tid}"
EW = "botonera-bsk321-con-intermitentes-luz-y-claxon-con-conector-sm-1-5m"; OTHER = "display-mi4"
LANGS = ["", "en", "de", "fr", "it", "pt", "nl", "pl", "cs", "hu", "ro", "sv", "nb", "el", "hr", "bg", "ru", "uk", "tr", "ar"]
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u):
    for i in range(3):
        try: return op.open(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode("utf8", "ignore")
        except Exception as e:
            if i == 2: return f"ERR {e}"
            time.sleep(4)
probs = []
for l in LANGS:
    pre = f"https://tienda.mi-patin.es/{l + '/' if l else ''}products/"
    a = get(pre + EW + q); time.sleep(1.2); b = get(pre + OTHER + q); time.sleep(1.2)
    L = l or "es"
    if a.startswith("ERR"): probs.append(f"{L}: load error {a[:50]}"); continue
    if "data-mp-gpsr" not in a: probs.append(f"{L}: manufacturer block missing on EWHEEL product"); continue
    blk = a[a.index("data-mp-gpsr"):][:1500]
    for need in ("EWHEEL MOBILITY S.L.", "Molina de Segura", "info@ewheel.es"):
        if need not in blk: probs.append(f"{L}: block lacks «{need}»")
    if re.search(r"<h3>\s*</h3>|<dt>\s*</dt>", blk): probs.append(f"{L}: empty label")
    if "data-mp-gpsr" in b: probs.append(f"{L}: block must NOT show on non-EWHEEL product")
print("\n".join(probs) if probs else "gpsr: 0 problems"); sys.exit(1 if probs else 0)

"""Снимок ключевых страниц живого магазина (20 языков): тема, title, meta description, canonical, hreflang, JSON-LD, текст.
python3 pagesnap.py <outdir> ; сравнение: python3 pagesnap.py --cmp <before> <after>"""
import sys, os, re, json, time, hashlib, subprocess
B = "https://tienda.mi-patin.es"
LANGS = "es ar bg cs de el en fr hr hu it nb nl pl pt ro ru sv tr uk".split()
PATHS = ["/", "/policies/shipping-policy", "/policies/refund-policy", "/policies/terms-of-service", "/policies/privacy-policy", "/policies/legal-notice",
         "/pages/envios", "/pages/garantia", "/pages/contacto", "/cart", "/collections/all", "/collections/patinetes-electricos-adultos"]
h = lambda s: hashlib.sha1(s.encode()).hexdigest()[:12]
def get(url, jar):
    for a in range(4):
        r = subprocess.run(["curl","-s","-L","-c",jar,"-b",jar,"-H","User-Agent: mp-livecheck/1.1","--max-time","60","-w","\n%{http_code}",url],capture_output=True)
        t = r.stdout.decode("utf8","replace"); body, _, code = t.rpartition("\n")
        if code in ("200","404"): return code, body
        time.sleep(10*(a+1))
    return code, ""
def one(body):
    g = lambda rx: (re.search(rx, body, re.S|re.I) or [None,""])[1].strip()
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", body, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text); text = re.sub(r"\s+", " ", text)
    return {"theme": g(r'Shopify\.theme\s*=\s*\{[^}]*"id":(\d+)'), "title": g(r"<title>(.*?)</title>"),
            "desc": g(r'<meta name="description" content="(.*?)"'), "canon": g(r'<link rel="canonical" href="(.*?)"'),
            "hreflang": h("".join(sorted(re.findall(r'hreflang="[^"]+" href="[^"]+"', body)))),
            "jsonld": h("".join(re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S))),
            "text": h(text), "len": len(text), "text_s": text[:100000]}
def snap(out):
    os.makedirs(out, exist_ok=True); jar = out + "/jar"; res = {}
    for l in LANGS:
        for p in PATHS:
            url = B + ("" if l == "es" else "/" + l) + p
            code, body = get(url, jar); d = one(body) if body else {}
            d["code"] = code; res[url] = d; time.sleep(3)
        print(l, flush=True)
    json.dump(res, open(out + "/pages.json", "w"), ensure_ascii=False)
def cmp(a, b):
    A = json.load(open(a + "/pages.json")); Bn = json.load(open(b + "/pages.json")); n = 0
    for u in A:
        for k in ("code","theme","title","desc","canon","hreflang","jsonld","text"):
            if A[u].get(k) != Bn.get(u, {}).get(k): print("CHANGED", u, k); n += 1
    print("diffs:", n)
if sys.argv[1] == "--cmp": cmp(sys.argv[2], sys.argv[3])
else: snap(sys.argv[1])

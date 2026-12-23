"""Снимок витрины (публичные данные, без API): python3 snap.py <outdir> [full|order|langs]   (order = только порядок коллекций ES; langs = только 20 языков)
products.json на 20 языках (title, body, type, tags, vendor, price, available), collections.json на 20 языках,
при full — порядок товаров в каждой коллекции (ES). Сравнение: cmp.py <before> <after>."""
import json, sys, time, subprocess, os, hashlib
B = "https://tienda.mi-patin.es"
LANGS = "es ar bg cs de el en fr hr hu it nb nl pl pt ro ru sv tr uk".split()
out = sys.argv[1]; os.makedirs(out, exist_ok=True); jar = os.path.join(out, "jar")
def get(path):
    for a in range(10):
        r = subprocess.run(["curl", "-s", "-L", "-c", jar, "-b", jar, "-H", "User-Agent: Mozilla/5.0", "--max-time", "60", B + path], capture_output=True)
        try: return json.loads(r.stdout)
        except Exception: time.sleep(20 * (a + 1))
    raise SystemExit("no JSON: " + path)
def pages(path, key):
    res, p = [], 1
    while True:
        d = get(f"{path}{'&' if '?' in path else '?'}limit=250&page={p}")[key]
        res += d
        if len(d) < 250: return res
        p += 1; time.sleep(0.6)
h = lambda s: hashlib.sha1((s or "").encode()).hexdigest()[:12]
MODE = sys.argv[2] if len(sys.argv) > 2 else "langs"
if MODE == "order":
    cols = json.load(open(f"{out}/es.json"))["collections"]; of = f"{out}/order-es.json"
    order = json.load(open(of)) if os.path.exists(of) else {}   # можно запускать повторно: продолжает с места остановки
    for i, c in enumerate(cols):
        if c in order: continue
        order[c] = [p["handle"] for p in pages(f"/collections/{c}/products.json", "products")]; time.sleep(0.2)
        if i % 40 == 0: json.dump(order, open(of, "w"))
    json.dump(order, open(of, "w")); print("order", len(order), "of", len(cols), flush=True); sys.exit()
for l in LANGS:
    if os.path.exists(f"{out}/{l}.json"): continue
    pre = "" if l == "es" else "/" + l
    prods = {p["handle"]: {"id": p["id"], "title": p["title"], "body": h(p["body_html"]), "body_len": len(p["body_html"] or ""), "type": p["product_type"],
             "vendor": p["vendor"], "tags": sorted(p["tags"]), "sku": p["variants"][0]["sku"], "price": p["variants"][0]["price"],
             "avail": p["variants"][0]["available"], "imgs": len(p["images"])} for p in pages(pre + "/products.json", "products")}
    cols = {c["handle"]: {"title": c["title"], "desc": h(c.get("description")), "n": c.get("products_count")} for c in pages(pre + "/collections.json", "collections")}
    json.dump({"products": prods, "collections": cols}, open(f"{out}/{l}.json", "w"), ensure_ascii=False)
    print(l, len(prods), len(cols), flush=True)
    if l == "es" and MODE == "full":
        order = {}
        for c in cols:
            order[c] = [p["handle"] for p in pages(f"/collections/{c}/products.json", "products")]; time.sleep(0.4)
        json.dump(order, open(f"{out}/order-es.json", "w")); print("order", len(order), flush=True)

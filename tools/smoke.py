"""External hourly smoke of tienda.mi-patin.es from GitHub (independent of the shop's own sync and of the
Claude container's proxy). No secrets. <=1 request/s. Exit 1 + problems in smoke.md when something is broken."""
import datetime, http.cookiejar, json, re, socket, ssl, sys, time, urllib.error, urllib.request
S = "https://tienda.mi-patin.es"; UA = "Mozilla/5.0 (compatible; MiPatinMonitor/1.0; +github.com/mipatinshop-dev/mi-patin-monitor)"
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())); last = [0.0]; P = []
def get(path, data=None):
    w = 1.05 - (time.time() - last[0]); time.sleep(max(0, w)); last[0] = time.time()
    h = {"User-Agent": UA}; h.update({"Content-Type": "application/json"} if data else {})
    try:
        with op.open(urllib.request.Request(S + path, data=data, headers=h), timeout=30) as r: return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, S + path, e.read().decode("utf-8", "replace")
    except Exception as e: return 0, S + path, repr(e)
def blocked(c, t): return c in (403, 429, 503) and ("Just a moment" in t or "challenge" in t.lower() or c == 429)
def ssl_days(host):
    with socket.create_connection((host, 443), timeout=20) as s, ssl.create_default_context().wrap_socket(s, server_hostname=host) as t:
        return (datetime.datetime.strptime(t.getpeercert()["notAfter"], "%b %d %H:%M:%S %Y %Z") - datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)).days
c, url, home = get("/")
if blocked(c, home): print("Cloudflare challenge: inconclusive"); sys.exit(0)
m = re.search(r'Shopify\.theme\s*=\s*\{[^}]*"id":(\d+)', home)
if m: open("theme.txt", "w").write(m.group(1))   # 18.12: theme_watch.py reacts to a new published theme
if c != 200: P.append(f"portada responde {c}")
elif "/password" in url: P.append("la tienda está cerrada con contraseña")
else:
    for b in ("Liquid error", "translation missing"):
        if b in home: P.append(f"portada contiene «{b}»")
    c, _, js = get("/products.json?limit=50")
    var = next((v for p in json.loads(js).get("products", []) for v in p["variants"] if v.get("available")), None) if c == 200 else None
    if not var: P.append(f"/products.json sin productos disponibles (HTTP {c})")
    else:
        c, _, r = get("/cart/add.js", json.dumps({"items": [{"id": var["id"], "quantity": 1}]}).encode())
        if c != 200 and not blocked(c, r): P.append(f"/cart/add.js responde {c}")
for host in ("tienda.mi-patin.es", "mi-patin.es"):
    try:
        d = ssl_days(host)
        if d < 21: P.append(f"certificado SSL de {host} caduca en {d} días")
    except Exception as e: P.append(f"SSL {host}: {e!r}"[:200])
open("smoke.md", "w").write("\n".join(f"- {p}" for p in P) or "OK")
print("\n".join(P) or "OK"); sys.exit(1 if P else 0)

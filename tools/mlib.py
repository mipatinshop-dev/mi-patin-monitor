"""Shared helpers for the daily monitor scripts (run by the Sonnet audit in the container, not on GitHub).
Polite fetch: at most 1 request per second to the shop (Cloudflare blocks faster clients), retries on 429/5xx."""
import hashlib, html, json, os, re, time, urllib.error, urllib.request
STORE = "https://tienda.mi-patin.es"
LOCS = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
UA = "Mozilla/5.0 (compatible; MiPatinMonitor/1.0)"
_last = [0.0]
def get(url, tries=4, raw=False):
    if url.startswith("/"): url = STORE + url
    for a in range(tries):
        w = 1.05 - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                b = r.read(); return r.status, (b if raw else b.decode("utf-8", "replace")), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and a < tries - 1: time.sleep(5 * (a + 1)); continue
            return e.code, e.read().decode("utf-8", "replace"), dict(e.headers or {})
        except Exception as e:
            if a < tries - 1: time.sleep(5); continue
            return 0, repr(e), {}
def pre(loc): return "" if loc == "es" else "/" + loc
def text(h):
    h = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()
def sha(s): return hashlib.sha1(s.encode()).hexdigest()[:12]
def load(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def save(p, x):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    json.dump(x, open(p, "w", encoding="utf-8"), ensure_ascii=False)
class Report:
    def __init__(self, name): self.name, self.prob, self.info = name, [], []
    def p(self, sev, msg): self.prob.append((sev, msg))
    def i(self, msg): self.info.append(msg)
    def write(self, out):
        os.makedirs(out, exist_ok=True)
        L = [f"# {self.name}", "", f"Problemas: {len(self.prob)}"] + [f"- {s} {m}" for s, m in self.prob] + ["", "## Info"] + [f"- {m}" for m in self.info]
        open(os.path.join(out, self.name + ".md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
        print("\n".join(L[:60])); print(f"PROBLEMS {self.name}: {len(self.prob)}")

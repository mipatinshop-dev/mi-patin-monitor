"""18.12 (Alex: «мне самостоятельно приходится искать такие вещи»): when the PUBLISHED theme of tienda.mi-patin.es changes,
say so in the alert channel (PR «Canal de alertas») and start the full free checks on the new theme at once
(checks.yml tool=vacios: empty buttons/menus/blocks, pickers, cut rows, gaps, contrast, families, false friends;
and tool=livecheck: links, 20 languages, structure, SEO, country texts). Last seen theme id is kept in the PR body."""
import json, os, re, urllib.request
R = os.environ["GITHUB_REPOSITORY"]; T = os.environ["GH_TOKEN"]
def api(m, p, b=None):
    q = urllib.request.Request(f"https://api.github.com/repos/{R}{p}", method=m, data=json.dumps(b).encode() if b else None,
        headers={"Authorization": f"Bearer {T}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(q, timeout=30) as r: return json.loads(r.read() or "null")
if not os.path.exists("theme.txt"): print("sin id de tema (Cloudflare o portada caída)"); raise SystemExit
now = open("theme.txt").read().strip()
prs = [p for p in api("GET", "/pulls?state=open&per_page=50") if p["title"].startswith("Canal de alertas")]
if not prs: print("sin canal"); raise SystemExit
pr = prs[0]; body = pr.get("body") or ""
m = re.search(r"<!-- theme:(\d+) -->", body); was = m.group(1) if m else ""
if was == now: print("tema sin cambios", now); raise SystemExit
body = re.sub(r"<!-- theme:\d+ -->", "", body) + f"<!-- theme:{now} -->"
api("PATCH", f"/pulls/{pr['number']}", {"body": body})
if not was: print("primer registro del tema", now); raise SystemExit
for tool in ("vacios", "livecheck"):
    try: api("POST", "/actions/workflows/checks.yml/dispatches", {"ref": "main", "inputs": {"tool": tool}})
    except Exception as e: print("dispatch", tool, e)
api("POST", f"/issues/{pr['number']}/comments", {"body": f"🟠 **Tema publicado cambió**: {was} → {now}. Lanzadas las comprobaciones completas "
    f"(vacios + livecheck, 20 idiomas). Resultado aquí si hay problemas; informes en las ramas out-vacios / out-livecheck."})
print("tema cambió", was, "->", now)

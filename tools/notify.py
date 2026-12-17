"""Posts to the open PR titled «Canal de alertas» only when the state changes (OK -> fallo, fallo -> OK).
State kept in the PR body. The project's Claude session is subscribed to that PR and relays to the owner's phone."""
import json, os, re, urllib.request
R = os.environ["GITHUB_REPOSITORY"]; T = os.environ["GH_TOKEN"]
def api(m, p, b=None):
    q = urllib.request.Request(f"https://api.github.com/repos/{R}{p}", method=m, data=json.dumps(b).encode() if b else None,
        headers={"Authorization": f"Bearer {T}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(q, timeout=30) as r: return json.loads(r.read() or "null")
prs = [p for p in api("GET", "/pulls?state=open&per_page=50") if p["title"].startswith("Canal de alertas")]
if not prs: print("sin canal"); raise SystemExit
pr = prs[0]; body = pr.get("body") or ""
failing = os.environ.get("OUTCOME") == "failure"
msg = open("smoke.md").read() if os.path.exists("smoke.md") else ""
was = "<!-- state:fail -->" in body
if failing != was:
    api("POST", f"/issues/{pr['number']}/comments", {"body": ("🔴 **Monitor externo: fallo**\n" + msg) if failing else "🟢 **Monitor externo: todo correcto de nuevo**"})
    body = re.sub(r"<!-- state:\w+ -->", "", body) + ("<!-- state:fail -->" if failing else "<!-- state:ok -->")
    api("PATCH", f"/pulls/{pr['number']}", {"body": body})
print("fallo" if failing else "ok")

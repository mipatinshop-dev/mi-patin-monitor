"""Gate step: translated URL handles still work (sample of already translated resources, live site; the new pages are rendered
with PREVIEW_THEME_ID when given). usage: handles_gate.py <applied-dir> [n_coll] [n_prod]  -> prints «## Problemas» / «## OK», exit 1 on problems"""
import json, os, pathlib, random, subprocess, sys
here = pathlib.Path(__file__).resolve().parent
d = pathlib.Path(sys.argv[1]); nc = int(sys.argv[2]) if len(sys.argv) > 2 else 8; npd = int(sys.argv[3]) if len(sys.argv) > 3 else 12
probs = []
random.seed()
for kind, n in (("collection", nc), ("product", npd)):
    f = d / f"applied-{kind}.json"
    if not f.exists(): probs.append(f"{f} no existe"); continue
    a = {k: v for k, v in json.load(open(f)).items() if isinstance(v, dict)}
    ks = random.sample(sorted(a), min(n, len(a)))
    tmp = pathlib.Path(f"/tmp/handles_gate_{kind}.json"); tmp.write_text(json.dumps({k: a[k] for k in ks}))
    r = subprocess.run([sys.executable, "-I", str(here / "handles_verify.py"), str(tmp), kind, "--langs", "de,ru,uk,pt-PT"], capture_output=True, text=True)
    probs += [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
    if r.returncode not in (0, 1): probs.append(f"handles_verify {kind}: {r.stderr[-200:]}")
print("## Problemas" if probs else "## OK")
for x in probs: print("-", x)
print("handles_gate:", len(probs), "problemas"); sys.exit(1 if probs else 0)

#!/usr/bin/env python3
"""gate_sync.py — one home for the release-gate scripts (weekly optimisation 21.12.2026).

Why: the gate scripts lived twice — in the shared folder /mnt/project-files/mi-patin/tools/gate/ (what every thread runs,
no history, last write wins) and in this repository under livecheck/ (history, what GitHub runs). They drifted in both
directions: 14 scripts existed only in the folder, 7 differed, and the `spacing` step (R38) silently disappeared from the
gate.sh that releases really used. Rule from now on: the repository is the source, the folder is an installed copy.

  python3 -I gate_sync.py            install: folder files that nobody touched get the newer repo version, new repo files
                                     are added; edits made in the folder and not yet in the repo are only reported
  python3 -I gate_sync.py --check    report only, writes nothing
  python3 -I gate_sync.py --selftest bad samples must be reported, good ones must pass (R39)
Exit: 0 = folder equals repo; 1 = something in the folder is not in the repo (push it: branch -> PR -> merge) or a conflict;
2 = repo not reachable (nothing changed).
Options: --dir DIR (folder, default the shared gate folder) · --ref BRANCH (default main).

How to change a gate script: edit it in the folder (or in a clone), test it, then put the same file into livecheck/ of
mipatinshop-dev/mi-patin-monitor through a PR. After the merge run this script once: the state file .gate_sync.json
remembers which repo version each folder file came from.
LOCAL_ONLY files never go to the public repository (they contain data that must not be public, rule R27).
"""
import hashlib, io, json, os, sys, tarfile, tempfile, urllib.request

REPO = "mipatinshop-dev/mi-patin-monitor"
SUBDIR = "livecheck"
DEFAULT_DIR = "/mnt/project-files/mi-patin/tools/gate"
LOCAL_ONLY = {"phone_check.py"}            # pattern of the owner's private phone: must not be published
REPO_ONLY = {"run.txt"}                    # workflow trigger file, meaningless in the folder
STATE = ".gate_sync.json"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def repo_files(ref):
    url = f"https://codeload.github.com/{REPO}/tar.gz/refs/heads/{ref}"
    req = urllib.request.Request(url, headers={"User-Agent": "gate-sync"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    out = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
        for m in t.getmembers():
            parts = m.name.split("/")
            if m.isfile() and len(parts) == 3 and parts[1] == SUBDIR and parts[2] not in REPO_ONLY:
                out[parts[2]] = t.extractfile(m).read()
    return out


def folder_files(d):
    out = {}
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isfile(p) and not n.startswith(".") and not n.endswith((".pyc", ".tmp")):
            with open(p, "rb") as f:
                out[n] = f.read()
    return out


def write(d, name, data):
    fd, tmp = tempfile.mkstemp(dir=d, prefix="." + name + ".", suffix=".tmp")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    if name.endswith(".sh"):
        os.chmod(tmp, 0o755)
    else:
        os.chmod(tmp, 0o644)
    os.replace(tmp, os.path.join(d, name))


def sync(d, repo, apply=True):
    """Returns (installed, unpublished, conflicts): lists of file names / messages."""
    sp = os.path.join(d, STATE)
    try:
        state = json.load(open(sp))
    except (OSError, ValueError):
        state = {}
    local = folder_files(d)
    installed, unpublished, conflicts = [], [], []
    for n in sorted(set(repo) | set(local)):
        if n in LOCAL_ONLY:
            if n in repo:
                conflicts.append(f"{n}: está en el repositorio público y no debe (LOCAL_ONLY): quitarlo del repositorio")
            continue
        r, l = repo.get(n), local.get(n)
        if l is None:                                   # new in the repo
            installed.append(f"{n}: nuevo desde el repositorio")
            if apply: write(d, n, r)
            state[n] = sha(r)
        elif r is None:                                 # only in the folder
            unpublished.append(f"{n}: solo en la carpeta, no está en el repositorio")
        elif r == l:
            state[n] = sha(r)
        elif state.get(n) == sha(l):                    # folder untouched since the last sync, repo moved on
            installed.append(f"{n}: actualizado desde el repositorio")
            if apply: write(d, n, r)
            state[n] = sha(r)
        elif state.get(n) == sha(r):                    # repo unchanged, folder edited
            unpublished.append(f"{n}: cambiado en la carpeta, el cambio no está en el repositorio")
        else:                                           # both changed, or never synced
            conflicts.append(f"{n}: distinto en la carpeta y en el repositorio (cambiaron los dos): unir a mano")
    if apply:
        write(d, STATE, json.dumps(state, indent=0, sort_keys=True).encode())
    return installed, unpublished, conflicts


def report(installed, unpublished, conflicts, apply):
    for x in installed:
        print("SYNC " + ("instalado" if apply else "pendiente de instalar") + ": " + x)
    for x in unpublished:
        print("SYNC SIN PUBLICAR: " + x)
    for x in conflicts:
        print("SYNC CONFLICTO: " + x)
    bad = len(unpublished) + len(conflicts) + (0 if apply else len(installed))
    print(f"SYNC OK — carpeta = repositorio ({len(installed)} instalados)" if not bad else
          f"SYNC: {len(unpublished)} sin publicar, {len(conflicts)} conflictos" + ("" if apply else f", {len(installed)} por instalar"))
    return 1 if bad else 0


def selftest():
    ok = True
    def case(name, repo, local, state, want_inst, want_unpub, want_conf, after=None):
        nonlocal ok
        with tempfile.TemporaryDirectory() as d:
            for n, b in local.items():
                open(os.path.join(d, n), "wb").write(b)
            if state is not None:
                json.dump(state, open(os.path.join(d, STATE), "w"))
            i, u, c = sync(d, repo, apply=True)
            got = (len(i), len(u), len(c))
            good = got == (want_inst, want_unpub, want_conf)
            if good and after:
                good = all(open(os.path.join(d, n), "rb").read() == b for n, b in after.items())
            print(("ok   " if good else "FAIL ") + name, got)
            ok = ok and good
    A, B, C = b"v1\n", b"v2\n", b"v3\n"
    case("good: equal", {"a.py": A}, {"a.py": A}, {}, 0, 0, 0)
    case("good: new repo file is installed", {"a.py": A, "b.py": B}, {"a.py": A}, {}, 1, 0, 0, {"b.py": B})
    case("good: outdated folder file is updated", {"a.py": B}, {"a.py": A}, {"a.py": sha(A)}, 1, 0, 0, {"a.py": B})
    case("bad: script only in the folder", {"a.py": A}, {"a.py": A, "x.py": C}, {}, 0, 1, 0)
    case("bad: folder edit not in the repo is kept and reported", {"a.py": A}, {"a.py": B}, {"a.py": sha(A)}, 0, 1, 0, {"a.py": B})
    case("bad: both changed", {"a.py": B}, {"a.py": C}, {"a.py": sha(A)}, 0, 0, 1, {"a.py": C})
    case("bad: never synced and different", {"a.py": B}, {"a.py": C}, None, 0, 0, 1, {"a.py": C})
    case("good: local-only file is not reported", {"a.py": A}, {"a.py": A, "phone_check.py": C}, {}, 0, 0, 0)
    case("bad: local-only file leaked into the repo", {"a.py": A, "phone_check.py": C}, {"a.py": A, "phone_check.py": C}, {}, 0, 0, 1)
    print("selftest ok" if ok else "selftest FAILED")
    return 0 if ok else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    d = argv[argv.index("--dir") + 1] if "--dir" in argv else DEFAULT_DIR
    ref = argv[argv.index("--ref") + 1] if "--ref" in argv else "main"
    apply = "--check" not in argv
    try:
        repo = repo_files(ref)
        if len(repo) < 10:
            raise RuntimeError(f"solo {len(repo)} ficheros en {SUBDIR}/ del repositorio")
    except Exception as e:
        print(f"SYNC NO COMPROBADO: repositorio no accesible ({e}); la carpeta no se ha tocado")
        return 2
    return report(*sync(d, repo, apply), apply)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

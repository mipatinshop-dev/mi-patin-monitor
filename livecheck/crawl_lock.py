#!/usr/bin/env python3
"""Shared queue for HEAVY crawls of tienda.mi-patin.es (gate, livecheck, audits with a browser or >300 requests).

Why: every project thread runs in its own container, but Shopify counts all of them together; two gates at once = HTTP 429
and false «problems». The only thing the containers share is /mnt/project-files, so the queue lives there.
The mount shows other containers' writes with a delay of some seconds, so this is a «bakery» queue, not an atomic lock:
each runner writes its own claim file, waits for the delay, then the OLDEST live claim owns the line. A claim is alive
while its owner refreshes it (every 30 s); a claim not refreshed for 150 s is dead and gets removed.

  python3 crawl_lock.py wrap "audit X" -- python3 my_crawl.py ...     # wait for the line, run, release
  python3 crawl_lock.py hold "gate 123 fast" <parent pid> <flag file>  # for shell scripts: creates <flag file> when the
                                                                       # line is ours, releases when the parent exits / SIGTERM
  python3 crawl_lock.py status                                         # who holds the line, who waits
Light checks (a few dozen plain HTTP requests) do not need it.
Env: CRAWL_LOCK_DIR, CRAWL_LOCK_MAX_WAIT (s, default 3000: after that it goes ahead and says so), CRAWL_LOCK_SETTLE (s, default 15).
"""
import json, os, random, signal, subprocess, sys, time

DIR = os.environ.get("CRAWL_LOCK_DIR", "/mnt/project-files/mi-patin/locks/crawl/")
MAX_WAIT = int(os.environ.get("CRAWL_LOCK_MAX_WAIT", "3000"))
SETTLE = float(os.environ.get("CRAWL_LOCK_SETTLE", "15"))
BEAT, DEAD = 30, 150
CURRENT = []  # claims of this process (released on SIGTERM even while still waiting)


class Claim:
    def __init__(self, what):
        os.makedirs(DIR, exist_ok=True)
        self.name = f"{int(time.time() * 1000):013d}-{random.randrange(16 ** 6):06x}.json"
        self.path = os.path.join(DIR, self.name)
        self.what, self.t0, self.last = what, time.time(), 0.0
        CURRENT.append(self)
        self.beat()

    def beat(self, force=False):
        if force or time.time() - self.last >= BEAT:
            tmp = {"what": self.what, "host": os.uname().nodename, "pid": os.getpid(), "since": self.t0, "beat": time.time()}
            try:
                with open(self.path, "w") as f:
                    json.dump(tmp, f)
                self.last = time.time()
            except OSError as e:  # mount hiccup: keep going, next beat retries
                print(f"crawl_lock: no se pudo escribir la marca ({e})", file=sys.stderr)

    def release(self):
        try:
            os.remove(self.path)
        except OSError:
            pass


def live_claims(reap=True):
    """Sorted [(name, data)] of claims that are alive; dead ones are deleted."""
    out = []
    try:
        names = sorted(n for n in os.listdir(DIR) if n.endswith(".json"))
    except OSError:
        return out
    now = time.time()
    for n in names:
        p = os.path.join(DIR, n)
        try:
            d = json.load(open(p))
        except (OSError, ValueError):
            # half-written or just deleted: judge by the time in the file name (it stays in the line while young)
            try:
                d = {"what": "?", "beat": int(n[:13]) / 1000.0, "since": int(n[:13]) / 1000.0}
            except ValueError:
                continue
        if now - float(d.get("beat") or 0) > DEAD:
            if reap:
                try:
                    os.remove(p)
                except OSError:
                    pass
            continue
        out.append((n, d))
    return out


def acquire(what, alive=lambda: True):
    """Blocks until this process owns the line (or MAX_WAIT passed). Returns (claim, waited seconds, forced)."""
    c = Claim(what)
    time.sleep(SETTLE)  # let the claim reach the other containers, and theirs reach us
    told = None
    while True:
        if not alive():
            c.release(); sys.exit(0)
        c.beat()
        claims = live_claims()
        first = claims[0] if claims else (c.name, {})
        if first[0] >= c.name:  # nobody older than us
            return c, time.time() - c.t0, False
        if time.time() - c.t0 > MAX_WAIT:
            print(f"crawl_lock: {MAX_WAIT} s esperando a «{first[1].get('what')}»: se sigue SIN turno (posibles 429)", flush=True)
            return c, time.time() - c.t0, True
        if told != first[0]:
            told = first[0]
            print(f"crawl_lock: en cola detrás de «{first[1].get('what')}» (desde hace {int(time.time() - float(first[1].get('since') or 0))} s)", flush=True)
        time.sleep(10)


def cmd_status():
    claims = live_claims(reap=False)
    if not claims:
        print("libre"); return
    for i, (n, d) in enumerate(claims):
        print(("TURNO  " if i == 0 else "espera ") + f"{d.get('what')} · {int(time.time() - float(d.get('since') or 0))} s · {d.get('host')}")


def cmd_wrap(what, argv):
    c, waited, _ = acquire(what)
    print(f"crawl_lock: turno para «{what}» tras {int(waited)} s", flush=True)
    p = subprocess.Popen(argv)
    try:
        while p.poll() is None:
            c.beat(); time.sleep(5)
    except KeyboardInterrupt:
        p.terminate()
    finally:
        c.release()
    sys.exit(p.wait())


def cmd_hold(what, ppid, flag):
    def parent_alive():
        try:
            os.kill(ppid, 0); return True
        except OSError:
            return False
    def bye(*_):
        for x in CURRENT:
            x.release()
        sys.exit(0)
    signal.signal(signal.SIGTERM, bye); signal.signal(signal.SIGINT, bye)
    c, waited, forced = acquire(what, parent_alive)
    open(flag, "w").write(f"{int(waited)} {'forzado' if forced else 'ok'}\n")
    while parent_alive():
        c.beat(); time.sleep(5)
    c.release()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["status"]:
        cmd_status()
    elif a[:1] == ["wrap"] and "--" in a:
        cmd_wrap(a[1], a[a.index("--") + 1:])
    elif a[:1] == ["hold"] and len(a) == 4:
        cmd_hold(a[1], int(a[2]), a[3])
    else:
        print(__doc__); sys.exit(2)

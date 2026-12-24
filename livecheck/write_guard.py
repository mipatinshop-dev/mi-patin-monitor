#!/usr/bin/env python3
"""Write ban: a write script calls refuse(ids, blocked_json) before writing; returns the ids that must NOT be written (class A error in check_all).
Usage in code: from write_guard import allowed; ok_ids = allowed(ids, 'blocked.json')   |  CLI: python3 write_guard.py blocked.json id1,id2 -> prints blocked ids, exit 1 if any.
Fail-closed: a missing or unreadable blocked.json = nothing may be written (no proof of a clean check)."""
import json, sys
def blocked(ids, path):
    try: b = json.load(open(path))
    except Exception as e: raise SystemExit(f'write_guard: {path} unreadable ({e}): refusing every write')
    return [i for i in ids if str(i) in b]
def allowed(ids, path):
    bl = set(map(str, blocked(ids, path))); return [i for i in ids if str(i) not in bl]
if __name__ == '__main__':
    bl = blocked(sys.argv[2].split(','), sys.argv[1]); print(' '.join(bl)); sys.exit(1 if bl else 0)

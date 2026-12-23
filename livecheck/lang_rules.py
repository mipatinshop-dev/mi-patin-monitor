#!/usr/bin/env python3
"""Proofreader rules (<lang>_reglas.json: id, regex, bad/good example) applied to the live catalogue titles and descriptions.
Usage: python3 lang_rules.py <snapdir> <rules dir> [out.json] | --selftest <rules dir>   (bad example must match, good one must not)"""
import json, re, sys, os, glob, html, collections
def load(d):
    R = {}
    for f in glob.glob(f'{d}/[a-z][a-z]_reglas.json'): R[os.path.basename(f)[:2]] = json.load(open(f))
    return R
def selftest(d):
    bad = 0
    for l, rs in load(d).items():
        for r in rs:
            rx = re.compile(r['regex'])
            if not rx.search(r['плохой_пример']) or rx.search(r['хороший_пример']): print('FAIL', l, r['id']); bad += 1
    print('selftest', 'OK (bad samples match, good pass)' if not bad else f'{bad} failures'); return bad
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--selftest': sys.exit(1 if selftest(a[1] if len(a) > 1 else '/mnt/project-files/mi-patin/translations/revision-1223/out') else 0)
    snap, rd = a[0], a[1]; out = collections.defaultdict(list); tot = collections.Counter()
    for l, rs in load(rd).items():
        f = f'{snap}/products-{l}.json'
        if not os.path.exists(f): continue
        rx = [(r['id'], re.compile(r['regex']), 'A' if r.get('severity', 'error') == 'error' else 'B') for r in rs]
        for p in json.load(open(f)):
            t = p['title'] + ' \n ' + html.unescape(re.sub(r'<[^>]+>', ' ', p['body_html'] or ''))
            for i, x, c in rx:
                m = x.search(t)
                if m: out[l].append(dict(cls=c, kind=i, id=p['id'], handle=p['handle'], msg=m.group(0)[:60])); tot[(l, i, c)] += 1
    if len(a) > 2: json.dump(out, open(a[2], 'w'), ensure_ascii=False)
    for k, v in sorted(tot.items()): print(k[0], k[1], k[2], v)
    nA = sum(v for k, v in tot.items() if k[2] == 'A'); print('TOTAL A=%d B=%d' % (nA, sum(tot.values()) - nA)); sys.exit(1 if nA else 0)

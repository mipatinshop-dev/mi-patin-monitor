#!/usr/bin/env python3
"""Per-rule ledger: python3 rule_stats.py <check_all outdir> [--write-tiers]. fired = errors+suspects+hidden of that run; reviewed = decisions (false+real).
precision = real/(real+false). Rule with >= 8 reviewed and precision < 0.80 -> suspect; >= 20 reviewed and >= 0.95 -> error (rule_tiers.json, read by decisions.tier).
Output: rule_stats.md (table, worst first) next to the run. Rewrite first the rules at the top (more than 20 % false)."""
import sys, os, json, csv, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import decisions as dc
def main(a):
    out = a[0]; dec = dc.load(); fired = collections.Counter()
    for fn in ('todo.tsv', 'sospechas.tsv'):
        p = f'{out}/{fn}'
        if os.path.exists(p):
            for r in csv.DictReader(open(p), delimiter='\t'): fired[r['kind']] += 1
    st = collections.defaultdict(lambda: collections.Counter())
    for d in dec: st[d['rule']][d['verdict']] += 1
    kinds = sorted(set(fired) | set(st)); rows = []; tiers = {}
    for k in kinds:
        f, r = st[k]['false'], st[k]['real']; n = f + r; prec = r / n if n else None
        t = dc.tier(k)
        if prec is not None and n >= 8 and prec < 0.80: t = 'suspect'
        elif prec is not None and n >= 20 and prec >= 0.95: t = 'error'
        tiers[k] = t; rows.append((k, fired[k], n, r, f, prec, t))
    rows.sort(key=lambda x: (x[5] if x[5] is not None else 2, -x[1]))
    with open(f'{out}/rule_stats.md', 'w') as f:
        f.write('| rule | fired | reviewed | real | false | precision | tier |\n|---|---|---|---|---|---|---|\n')
        for k, fi, n, r, fa, prec, t in rows: f.write(f'| {k} | {fi} | {n} | {r} | {fa} | {"" if prec is None else f"{prec:.0%}"} | {t} |\n')
    if '--write-tiers' in a: json.dump({k: v for k, v in tiers.items() if v != dc.TIER_DEFAULT.get(k, 'error')}, open(dc.TIERS_FILE, 'w'), indent=0)
    print(open(f'{out}/rule_stats.md').read())
if __name__ == '__main__': main(sys.argv[1:])

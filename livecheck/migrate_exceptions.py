#!/usr/bin/env python3
"""Moves the old blanket exceptions (desc_exceptions.json: id + kind + langs + reason) into the decision memory (decisions.json) as «false» verdicts with the hash of the
CURRENT texts of <snapshot>: from then on the exception dies when the text, the Spanish original or the rule version changes.
usage: python3 migrate_exceptions.py <snapshot> [--keep-old]   (an entry whose alarm no longer fires on the snapshot is skipped and listed)"""
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import decisions as dc, desc_vs_es as dv, es_consistency as ec
def main(a):
    snap = a[0]; exc = json.load(open(f'{H}/desc_exceptions.json')); dec = dc.load(); n = 0; skipped = []
    P = {}
    def prods(l):
        if l not in P: P[l] = {p['id']: p for p in json.load(open(f'{snap}/products-{l}.json'))}
        return P[l]
    for x in exc:
        for l in x['langs']:
            es = prods('es').get(x['id']); tg = prods(l).get(x['id']) if l != 'es' else es
            if es is None or tg is None: skipped.append((x['id'], x['kind'], l, 'product absent')); continue
            rows = ([(c, k, f, m) for c, k, f, m in dv.product(l, es, tg)] if l != 'es' else [(c, k, '', m) for c, k, m in ec.product(es, 'es')])
            hit = [r for r in rows if r[1] == x['kind']]
            if not hit: skipped.append((x['id'], x['kind'], l, 'alarm no longer fires')); continue
            for c, k, f, m in hit: dec = dc.add(dec, k, x['id'], l, f, dc.text_hash(k, es, tg if l != 'es' else es), 'false', x['reason'], by='migrated'); n += 1
    dc.save(dec); print(n, 'decisions written;', len(skipped), 'skipped:', skipped[:10])
if __name__ == '__main__': main(sys.argv[1:])

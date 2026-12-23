#!/usr/bin/env python3
"""Daily fresh random sample for desc_vs_es (reviewer's advice): seed = date, 150 product×language pairs, prints every A alarm for HAND review (new alarm classes must be read, not trusted).
Usage: python3 daily_sample.py <snapdir> [seed]"""
import json, sys, random, datetime, importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
H = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location('d', f'{H}/desc_vs_es.py'); d = importlib.util.module_from_spec(sp); sp.loader.exec_module(d)
S = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else int(datetime.date.today().strftime('%Y%m%d'))
ES = {p['id']: p for p in json.load(open(f'{S}/products-es.json'))}; random.seed(seed)
ids = random.sample(list(ES), 150); langs = random.choices(d.LANGS, k=150); cache = {}; n = 0
for i, l in zip(ids, langs):
    if l not in cache: cache[l] = {p['id']: p for p in json.load(open(f'{S}/products-{l}.json'))}
    for c, k, f, m in d.product(l, ES[i], cache[l][i]):
        if c == 'A': n += 1; print(f'{l} {ES[i]["handle"][:40]} {k}: {m[:110]}')
print(f'seed {seed}: {n} A alarms in 150 pairs (review by hand)')

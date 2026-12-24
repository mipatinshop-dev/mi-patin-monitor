#!/usr/bin/env python3
"""24.12 ONE command for all text checks before a write. Usage:
  python3 -I check_all.py <snapdir> <outdir> [--ids id1,id2] [--no-selftest]
snapdir = products-<lang>.json (es + 19 langs), real or a simulation (live + staged bodies).
Runs: selftests of the text checks + verify_findings, desc_vs_es (19 langs x title/body vs ES), es_consistency (+ es_cards, es_texto_otro).
Writes: outdir/todo.tsv (id, handle, lang, kind, field, fragment — class A only), outdir/blocked.json {id: [[lang, kind], ...]}, outdir/resumen.md.
Exit 1 if any class-A error (= do not write). A write script must refuse every id in blocked.json (see write_guard.py)."""
import sys, os, json, subprocess, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
def main(a):
    ids = None
    if '--ids' in a: i = a.index('--ids'); ids = {int(x) for x in a[i + 1].split(',')}; del a[i:i + 2]
    st = '--no-selftest' not in a; a = [x for x in a if x != '--no-selftest']
    snap, out = a[0], a[1]; os.makedirs(out, exist_ok=True); rc = 0
    if st:
        for t in ('desc_vs_es.py', 'es_consistency.py', 'es_cards.py', 'es_texto_otro.py', 'lang_id.py', 'cargadores_voltaje.py', 'cargadores_tabla.py'):
            r = subprocess.run([sys.executable, '-I', f'{H}/{t}', '--selftest'], capture_output=True, text=True)
            if r.returncode: print('SELFTEST FAILED', t, r.stdout[-300:], r.stderr[-300:]); rc = 2
        r = subprocess.run([sys.executable, '-I', f'{H}/verify_findings.py', '--selftest'], capture_output=True, text=True)
        if r.returncode: print('verify_findings FAILED', r.stdout[-300:]); rc = 2
    if rc == 2: print('STOP: a check does not work, results would not be trustworthy'); return 2
    import desc_vs_es as dv, es_consistency as ec
    rows = []
    for l, v in dv.run(snap, dv.LANGS).items():
        for x in v:
            if x['cls'] == 'A': rows.append((x['id'], x.get('handle', ''), l, x['kind'], x.get('field', ''), x['msg']))
    for l, v in ec.run(snap).items():
        for x in v:
            if x['cls'] == 'A': rows.append((x['id'], x.get('handle', ''), l, x['kind'], x.get('field', ''), x['msg']))
    import cargadores_voltaje as cv   # charger output voltage vs the models it is listed for (thread «Довести магазин до работы без ошибок», 24.12)
    ES = json.load(open(f'{snap}/products-es.json')); bysku = {(p['variants'][0].get('sku') if p.get('variants') else None): p for p in ES}
    for sku, n in cv.check(ES).items():
        p = bysku.get(sku)
        if p: rows.append((p['id'], p.get('handle', ''), 'es', 'cargador_voltaje', 'tags', f'{sku}: output voltage class differs from the majority of chargers for the same model ({n} model(s))'))
    import cargadores_tabla as ct   # charger output vs battery of the listed models (table from the shop-errors thread); no source = list only
    tabf = '/mnt/project-files/mi-patin/audit/cargadores-baterias/tabla-modelo-voltios-1224.json'
    if os.path.exists(tabf):
        ca, cb = ct.check(ES, json.load(open(tabf)))
        for pid, sku, mod, msg in ca: rows.append((pid, bysku.get(sku, {}).get('handle', ''), 'es', 'carga_sobre_bateria', 'tags', f'{sku} / {mod}: {msg}'))
        json.dump([list(x) for x in cb], open(f'{out}/cargadores_sin_fuente.json', 'w'))
    if ids is not None: rows = [r for r in rows if r[0] in ids]
    rows.sort(key=lambda r: (str(r[0]), r[2], r[3]))
    with open(f'{out}/todo.tsv', 'w') as f:
        f.write('id\thandle\tlang\tkind\tfield\tfragment\n')
        for r in rows: f.write('\t'.join(str(x).replace('\t', ' ').replace('\n', ' ')[:200] for x in r) + '\n')
    blk = collections.defaultdict(list)
    for r in rows: blk[str(r[0])].append([r[2], r[3]])
    json.dump(blk, open(f'{out}/blocked.json', 'w'), ensure_ascii=False)
    kc = collections.Counter(r[3] for r in rows); lc = collections.Counter(r[2] for r in rows)
    with open(f'{out}/resumen.md', 'w') as f:
        f.write(f'# check_all {snap}\nclass A errors: {len(rows)} in {len(blk)} products\n\n## by kind\n' + ''.join(f'- {k}: {n}\n' for k, n in kc.most_common()) + '\n## by language\n' + ''.join(f'- {k}: {n}\n' for k, n in lc.most_common()))
    print(f'A errors {len(rows)}, products {len(blk)}; {out}/todo.tsv blocked.json resumen.md'); return 1 if rows else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

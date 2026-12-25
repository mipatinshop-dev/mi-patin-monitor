#!/usr/bin/env python3
"""24.12 ONE command for all text checks before a write. Usage:
  python3 -I check_all.py <snapdir> <outdir> [--ids id1,id2] [--no-selftest]
snapdir = products-<lang>.json (es + 19 langs), real or a simulation (live + staged bodies).
Runs: selftests of the text checks + verify_findings, desc_vs_es (19 langs x title/body vs ES), es_consistency (+ es_cards, es_texto_otro).
Writes: outdir/todo.tsv (ERRORS: precise rules, class A), outdir/sospechas.tsv (SUSPECTS: noisy rules, must be reviewed once; a «false» verdict in decisions.json hides it while text, ES original and rule version are unchanged),
  outdir/blocked.json {id: [[lang, kind, tier], ...]} (errors + unreviewed suspects), outdir/resumen.md, outdir/regla_debilitada.json (a past «real» verdict that the rule no longer catches).
Options: --only-changed <prev snapshot> (judge only products whose text differs from it; cross-product checks like dup_title are then skipped).
Exit 1 if any error or unreviewed suspect, 2 if a check is broken or a rule got weaker (= do not write). A write script must refuse every id in blocked.json (see write_guard.py)."""
import sys, os, json, subprocess, collections, tempfile, shutil
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
def main(a):
    ids = None
    if '--ids' in a: i = a.index('--ids'); ids = {int(x) for x in a[i + 1].split(',')}; del a[i:i + 2]
    prev = None
    if '--only-changed' in a: i = a.index('--only-changed'); prev = a[i + 1]; del a[i:i + 2]
    st = '--no-selftest' not in a; a = [x for x in a if x != '--no-selftest']
    snap, out = a[0], a[1]; os.makedirs(out, exist_ok=True); rc = 0
    if prev:   # only products whose title/body/tags differ from the previous snapshot in ANY language are judged again (second and later rounds)
        ch = set(); LG = ['es'] + [x for x in ('en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar'.split())]
        for l in LG:
            f0, f1 = f'{prev}/products-{l}.json', f'{snap}/products-{l}.json'
            old = {p['id']: (p.get('title'), p.get('body_html'), tuple(p.get('tags') or [])) for p in json.load(open(f0))} if os.path.exists(f0) else {}
            if os.path.exists(f1):
                for p in json.load(open(f1)):
                    if old.get(p['id']) != (p.get('title'), p.get('body_html'), tuple(p.get('tags') or [])): ch.add(p['id'])
        tmp = tempfile.mkdtemp(prefix='ca-changed-')
        for l in LG:
            f1 = f'{snap}/products-{l}.json'
            if os.path.exists(f1): json.dump([p for p in json.load(open(f1)) if p['id'] in ch], open(f'{tmp}/products-{l}.json', 'w'), ensure_ascii=False)
        print(f'only-changed: {len(ch)} products differ from {prev}'); snap_real = snap; snap = tmp
    if st:
        for t in ('desc_vs_es.py', 'cat_rules.py', 'es_consistency.py', 'es_cards.py', 'es_texto_otro.py', 'lang_id.py', 'cargadores_voltaje.py', 'cargadores_tabla.py', 'decisions.py', 'decisions_e2e.py', 'mix_address.py', 'li_glue.py', 'strict_frag.py', 'es_lint.py', 'charger_volt.py', 'compat_voltage.py'):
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
    import mix_address as ma   # formal + informal address in one description (de/fr/nl/it/ru/uk/pt), 24.12
    PH = {l: {p['id']: p for p in json.load(open(f'{snap}/products-{l}.json'))} for l in ma.INF if os.path.exists(f'{snap}/products-{l}.json')}
    for l, v in ma.check(snap).items():
        for pid, k, msg in v: rows.append((pid, PH[l][pid].get('handle', ''), l, 'mezcla_tuteo', 'body', msg))
    import li_glue as lg   # «- Compatible:/- Incluye:» glued inside another li or paragraph (25.12)
    PL = {l: {p['id']: p for p in json.load(open(f'{snap}/products-{l}.json'))} for l in lg.LAB if os.path.exists(f'{snap}/products-{l}.json')}
    for l, v in lg.find(snap).items():
        for pid, n in v: rows.append((pid, PL[l][pid].get('handle', ''), l, 'li_pegado', 'body', f'{n} label item(s) glued with « - » into another item/paragraph'))
    import strict_frag as sfr   # every code / size / article / model word of ES must be in each language as is (25.12, checker thread); exceptions in strict_exc.json
    HD = {p['id']: p.get('handle', '') for p in ES}
    exc = {(str(e['id']), e['frag']) for e in json.load(open(os.path.join(H, 'strict_exc.json')))} if os.path.exists(os.path.join(H, 'strict_exc.json')) else set()
    res, ei = sfr.run(snap)
    for (pid, kind, frag, fld), ls in res.items():
        if (pid, frag) in exc: continue
        for l in ls: rows.append((int(pid) if str(pid).isdigit() else pid, HD.get(int(pid) if str(pid).isdigit() else pid, ''), l, kind, 'title' if fld == 'T' else 'body', frag))
    for pid, kind, frag in ei: rows.append((int(pid) if str(pid).isdigit() else pid, HD.get(int(pid) if str(pid).isdigit() else pid, ''), 'es', kind, 'body', frag))
    import charger_volt as cvt   # charger output voltage vs the nominal battery voltage of every listed model (vote over the catalogue, 25.12, checker thread); hidden (mp-oculto) skipped
    HID = {str(p['id']) for p in ES if 'mp-oculto' in (p.get('tags') or [])}
    for f in cvt.run(ES):
        if f['id'] in HID: continue
        pid = int(f['id']); rows.append((pid, HD.get(pid, ''), 'es', 'cargador_salida_bateria', 'body', f"{f['model']}: output {f['out_V']} V (for a {f['charger_for_battery_V']} V battery) but the model battery is {f['model_battery_V']} V, votes {f['votes']}"))
    import compat_voltage as cpv   # compat model must be among «modelo:» tags (WARNING only until eWheel answers), voltage matches the model, one DC connector size (25.12, texts thread)
    cw = []
    for pid, kind, msg in cpv.find(ES, {str(p['id']): p.get('tags') or [] for p in ES}):
        if kind == 'modelo_fuera_etiquetas': cw.append([pid, kind, msg]); continue
        if pid in HID: continue
        rows.append((int(pid), HD.get(int(pid), ''), 'es', kind, 'body', str(msg)))
    json.dump(cw, open(f'{out}/compat_modelo_fuera_etiquetas.json', 'w'), ensure_ascii=False)
    print(f'compat: modelo_fuera_etiquetas (warning only) {len(cw)} pairs -> {out}/compat_modelo_fuera_etiquetas.json')
    import es_lint as el   # ES source: model case, «de el», lost accents (25.12)
    for pid, fld, kind, frag, fix in el.lint(ES):
        rows.append((int(pid) if str(pid).isdigit() else pid, HD.get(int(pid) if str(pid).isdigit() else pid, ''), 'es', kind, 'title' if fld == 'T' else 'body', f'{frag} -> {fix}'))
    if ids is not None: rows = [r for r in rows if r[0] in ids]
    import decisions as dc
    P = {l: {p['id']: p for p in json.load(open(f'{snap}/products-{l}.json'))} for l in dv.LANGS if os.path.exists(f'{snap}/products-{l}.json')}; P['es'] = {p['id']: p for p in ES}
    idx = dc.index(dc.load()); errs = []; susp = []; hidden = 0; cur = set()
    for r in rows:
        pid, handle, lang, kind, field, msg = r; es = P['es'].get(pid); tg = P.get(lang, {}).get(pid)
        h = dc.text_hash(kind, es, tg if lang != 'es' else es); cur.add(dc.key(kind, pid, lang, field)); v = dc.verdict(idx, kind, pid, lang, field, h)
        if v == 'false': hidden += 1; continue
        t = 'error' if v == 'real' else dc.tier(kind)
        (errs if t == 'error' else susp).append(r + (dc.key(kind, pid, lang, field), h))
    weak = []   # a text that was judged REAL still has the same hash, but the rule no longer fires: the rule got weaker
    for d in idx.values():
        if d['verdict'] != 'real': continue
        k = dc.key(d['rule'], d['id'], d['lang'], d.get('field', ''))
        es = P['es'].get(int(d['id'])); tg = P.get(d['lang'], {}).get(int(d['id']))
        if es is not None and k not in cur and dc.text_hash(d['rule'], es, tg if d['lang'] != 'es' else es) == d['hash']: weak.append(d)
    json.dump(weak, open(f'{out}/regla_debilitada.json', 'w'), ensure_ascii=False)
    def tsv(fn, L):
        with open(fn, 'w') as f:
            f.write('id\thandle\tlang\tkind\tfield\tfragment\tkey\thash\n')
            for r in sorted(L, key=lambda r: (str(r[0]), r[2], r[3])): f.write('\t'.join(str(x).replace('\t', ' ').replace('\n', ' ')[:200] for x in r) + '\n')
    tsv(f'{out}/todo.tsv', errs); tsv(f'{out}/sospechas.tsv', susp)
    blk = collections.defaultdict(list)
    for tier_, L in (('error', errs), ('suspect', susp)):
        for r in L: blk[str(r[0])].append([r[2], r[3], tier_])
    json.dump(blk, open(f'{out}/blocked.json', 'w'), ensure_ascii=False)
    kc = collections.Counter(r[3] for r in errs); sc = collections.Counter(r[3] for r in susp)
    with open(f'{out}/resumen.md', 'w') as f:
        f.write(f'# check_all {snap}\nerrors {len(errs)}, suspects to review {len(susp)}, hidden by earlier false verdicts {hidden}, weakened rules {len(weak)}; products blocked {len(blk)}\n\n## errors by kind\n' + ''.join(f'- {k}: {n}\n' for k, n in kc.most_common()) + '\n## suspects by kind\n' + ''.join(f'- {k}: {n}\n' for k, n in sc.most_common()))
    print(f'ошибок {len(errs)}, закрыто решениями {hidden}')
    print(f'errors {len(errs)}, suspects {len(susp)}, hidden {hidden}, weakened rules {len(weak)}; products blocked {len(blk)}; {out}/todo.tsv sospechas.tsv blocked.json resumen.md')
    return 2 if weak else (1 if (errs or susp) else 0)

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

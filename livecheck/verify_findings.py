#!/usr/bin/env python3
"""Self-test of the checks on REAL bad examples reported by testers (pachkas 2-5, errores-abiertos): each finding = (id, source, sku, lang, kinds any of).
The script must flag it on the snapshot (bad example caught). Findings already fixed in the shop are listed under FIXED: they must NOT be flagged (no false alarm).
STRICT: every kind listed for a finding must fire (all-of), the set names exactly the defect of that finding.
Usage: python3 verify_findings.py <snapdir>|--selftest (snapshot from $SNAP)   (exit 1 if a real bad example is missed or a fixed product is flagged)"""
import json, sys, os, importlib.util
H = os.path.dirname(os.path.abspath(__file__))
def mod(n):
    sp = importlib.util.spec_from_file_location(n, f'{H}/{n}.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
dv, ec = mod('desc_vs_es'), mod('es_consistency')
# (finding, sku, lang, kinds) ; lang 'es' -> es_consistency, otherwise desc_vs_es (+ es_consistency warranty)
BAD = [
 ('p2-16', 'EWF246', 'es', {'elec_body_extra'}), ('p2-17', 'EWM583', 'es', {'elec_body_extra'}), ('p2-18', 'EWM934', 'es', {'elec_title_body'}),
 ('p2-22b', 'EWF653', 'es', {'elec_title_body'}), ('p2-24', 'CMM634', 'es', {'dim_title_body', 'tyre_size_title_body'}),
 ('p2-33', '83261-03', 'es', {'template_empty'}), ('p2-32', 'EW5551', 'es', {'typo_glue', 'typo_title'}), ('p2-32b', 'EW5553', 'es', {'typo_glue'}),
 ('p3-34', 'BB-018', 'ru', {'warranty_term'}), ('p3-34b', 'BB-018', 'hr', {'warranty_term'}), ('p3-36', 'BB-018', 'es', {'series_voltage'}),
 ('p3-40', 'CMM276', 'es', {'etrto_title'}), ('p3-41', 'ACA-002', 'es', {'lock_length_extra'}), ('p3-42', 'CMM277', 'es', {'hyphen_minus'}),
 ('p3-37', 'EW5618', 'es', {'helmet_data'}), ('p3-37b', 'CMM989', 'es', {'helmet_data'}),
 ('p4-44', 'CMM983', 'de', {'size_title'}), ('p4-48', 'EWF764', 'es', {'color_title_incluye'}),
 ('p4-49', 'EWM410', 'ru', {'num_body'}), ('p4-49b', 'EWF166', 'en', {'vehicle_word_extra', 'generic_models', 'extra_topic_text'}), ('p4-51', 'EWF633', 'es', {'junk_qmark'}),
 ('p5-52', 'EWM507', 'de', {'num_body'}),
 ('p5-53a', '25678-03', 'ru', {'num_body'}), ('p5-53b', 'EWM701', 'de', {'num_body'}), ('p5-53c', '47732-04', 'de', {'num_body', 'unit'}),
 ('p5-53d', '47732-02', 'ru', {'num_body', 'unit'}), ('p5-53e', 'FPF-003', 'ru', {'num_body', 'bullets_count'}),
 ('p5-54a', '8642-03', 'es', {'tyre_size_title_body'}), ('p5-54c', 'EWF376', 'es', {'tyre_size_title_body'}), ('p5-54d', 'EWF642', 'es', {'tyre_size_title_body'}),
 ('p5-55', '62463-01', 'de', {'length_body', 'bullets_count'}), ('p5-56', '8643-86', 'de', {'compat_list_lost'}), ('p5-57a', '18688-08', 'de', {'extra_topic_text'}),
 ('p5-57b', '8643-50', 'en', {'extra_topic_text'}), ('p5-58', 'EWF311', 'hu', {'spanish', 'es_sentence_left'}), ('p5-58b', 'CMM521', 'ro', {'es_sentence_left'}), ('p5-58c', 'CMM564', 'ro', {'es_sentence_left'}), ('p5-58d', 'EWF311', 'hu', {'es_sentence_left'}),
 ('p5-59', '83261-03', 'es', {'typo_title'}), ('p2-21', 'RCC-002', 'es', {'cam_video'}),
 ('p8-a', 'EWF930', 'es', {'cuerpo_otro_vehiculo'}), ('p8-b', 'MGS-017', 'es', {'plantilla_luz_otra_pieza'}), ('p8-c', 'CFK145', 'es', {'compat_cortada'}), ('p8-d', '92769', 'es', {'seo_keywords'}), ('p8-e', 'EW5680', 'es', {'vineta_repetida'}),
 ('p7-tr', 'EW5492', 'tr', {'wrong_language'}), ('p7-pl', 'RND028', 'es', {'template_phrase_type', 'bullets_dup'}),
]
# not in the public catalogue (draft/hidden): AAL-001 (p4-46, 13 languages), EW5484 el / EW5485 hr (p4-50): need Admin API, cannot be checked from the snapshot
FIXED = [('p5-54e', 'EWF156', 'es', {'code_title_body'}), ('p5-54f', 'CMM973', 'es', {'code_title_body', 'elec_title_body'}), ('p5-44', 'CMM983', 'es', {'size_title', 'helmet_data'}), ('p5-53b-es', 'EWM701', 'es', {'elec_title_body', 'elec_body_extra'})]   # fixed in the shop before the snapshot: must NOT be flagged (no false alarm)
def main(snap):
    if snap == '--selftest': snap = os.environ.get('SNAP', '/mnt/project-files/mi-patin/snap-1223')
    ES = {p['id']: p for p in json.load(open(f'{snap}/products-es.json'))}; sku = {}
    for p in ES.values():
        for v in p['variants']:
            if v.get('sku'): sku[v['sku']] = p['id']
    TY = set(ec.typos(list(ES.values())))
    cache = {}
    def lp(l):
        if l not in cache: cache[l] = {p['id']: p for p in json.load(open(f'{snap}/products-{l}.json'))}
        return cache[l]
    miss = 0
    for fid, s, l, kinds in BAD:
        if s not in sku: print('NO SKU', fid, s); miss += 1; continue
        i = sku[s]; e = ES[i]
        if l == 'es': got = {k for _, k, _ in ec.product(e, 'es')} | ({'typo_title'} if any(w in e['title'].lower() for w in TY) else set())
        else: got = {x[1] for x in dv.product(l, e, lp(l)[i])} | {k for _, k, _ in ec.product(lp(l)[i], l)}
        if l == 'es': got |= {k for c, k, f, m in dv.es_internal(e)} if False else set()
        ok = kinds <= got
        print(('OK  ' if ok else 'MISS'), fid, s, l, 'must fire', sorted(kinds), '| missing', sorted(kinds - got)); miss += not ok
    fa = 0
    for fid, s, l, kinds in FIXED:
        got = {k for _, k, _ in ec.product(ES[sku[s]], 'es')} & kinds
        print(('OK  ' if not got else 'FALSE ALARM'), 'fixed', fid, s, sorted(got)); fa += bool(got)
    gp = json.load(open(f'{H}/good_pairs.json')); ga = 0
    NEW = {'es_sentence_left', 'compat_list_lost', 'generic_models', 'extra_topic_text', 'vehicle_word_extra', 'brand_body_extra', 'size_title', 'cable_phrase_extra', 'compat_models_lost', 'model_title', 'num_body', 'unit', 'num_title', 'side_body', 'spanish', 'untranslated', 'truncated', 'junk'}
    for i, l in gp:
        r = [x[1] for x in dv.product(l, ES[i], lp(l)[i]) if x[0] == 'A' and x[1] in NEW]
        if r: ga += 1; print('FALSE ALARM good pair', ES[i]['handle'], l, r)
    print('good pairs (random products where every alarm of the random sample was reviewed by hand and the product is clean):', len(gp), 'false alarms', ga)
    miss += ga
    print('MISSED', miss, 'of', len(BAD), '| false alarms on fixed products', fa, 'of', len(FIXED)); return 1 if miss or fa else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1]))

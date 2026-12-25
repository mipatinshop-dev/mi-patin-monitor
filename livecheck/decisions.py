#!/usr/bin/env python3
"""24.12 false-alarm system (Alex: «реши с ложными как-то»). One module, used by check_all.py.
1) DECISIONS (decisions.json): every reviewed alarm = {rule, id, lang, field, hash, verdict: false|real, reason, by, date}.
   hash = sha1(rule version + ES title + ES body + target title + target body of that product/lang). A «false» verdict hides that alarm ONLY while
   the hash is the same: change of the text, of the Spanish original or of the rule version (RULE_VERSION below) brings it back. No per-product blanket exceptions.
2) TIERS: «error» (precise rule: blocks write/release) and «suspect» (blocks until reviewed once; after a false verdict it is silent). Tier of a rule = TIER_DEFAULT,
   overridden by rule_tiers.json written by rule_stats.py (precision < 80 % with >= 8 reviewed alarms -> suspect; >= 95 % with >= 20 reviewed -> error).
3) A «real» verdict is also a regression sample: if the same text still exists and the rule no longer fires, check_all reports «regla debilitada» (rule must not be weakened).
Selftest: python3 decisions.py --selftest"""
import json, os, re, hashlib, datetime, sys
H = os.path.dirname(os.path.abspath(__file__))
DEC_FILE = os.environ.get('DECISIONS_JSON', os.path.join(H, 'decisions.json'))
TIERS_FILE = os.path.join(H, 'rule_tiers.json')
RULE_VERSION = {}   # kind -> int; bump when the rule is rewritten (old «false» verdicts of that rule are then reviewed again)
# noisy by experience (24.12 reviews): suspect until the statistics say otherwise
TIER_DEFAULT = {k: 'suspect' for k in ('wrong_language', 'model_extra_body', 'generic_models', 'extra_topic_text', 'vehicle_word_extra', 'model_title',
                                       'template_phrase_type', 'texto_otra_medida', 'texto_otro_modelo', 'texto_otra_pieza', 'plantilla_otra_pieza', 'texto_roto',
                                       'cuerpo_otro_vehiculo', 'carga_sobre_bateria', 'side_body', 'unit', 'num_body', 'untranslated', 'term_bad', 'model_case', 'label_form_ru', 'waterproof_raw', 'phrase_case')}
def norm(s): return re.sub(r'\s+', ' ', s or '').strip()
def text_hash(kind, es, tgt):
    h = hashlib.sha1(); h.update(f"{kind}|v{RULE_VERSION.get(kind, 1)}|".encode())
    for p in (es or {}, tgt or {}):
        h.update(norm(p.get('title')).encode()); h.update(b'\x00'); h.update(norm(p.get('body_html')).encode()); h.update(b'\x01')
    return h.hexdigest()[:16]
def key(kind, pid, lang, field): return f'{kind}:{pid}:{lang}:{field}'
def load(path=None):
    p = path or DEC_FILE
    return json.load(open(p)) if os.path.exists(p) else []
def index(dec): return {(d['rule'], str(d['id']), d['lang'], d.get('field', '')): d for d in dec}
def tier(kind):
    t = TIER_DEFAULT.get(kind, 'error')
    if os.path.exists(TIERS_FILE):
        try: t = json.load(open(TIERS_FILE)).get(kind, t)
        except Exception: pass
    return t
def verdict(idx, kind, pid, lang, field, h):
    d = idx.get((kind, str(pid), lang, field))
    return d['verdict'] if d and d['hash'] == h else None   # None = new or changed since reviewed
def add(dec, kind, pid, lang, field, h, verdict_, reason, by='', path=None, source=''):
    assert verdict_ in ('false', 'real') and reason
    dec = [d for d in dec if (d['rule'], str(d['id']), d['lang'], d.get('field', '')) != (kind, str(pid), lang, field)]
    dec.append(dict(rule=kind, id=pid, lang=lang, field=field, hash=h, verdict=verdict_, reason=reason, source=source, by=by, date=datetime.date.today().isoformat()))
    return dec
def save(dec, path=None): json.dump(dec, open(path or DEC_FILE, 'w'), ensure_ascii=False, indent=0)
def selftest():
    es = dict(title='Pinza L', body_html='<p>Pinza izquierda</p>'); tg = dict(title='Brake caliper L', body_html='<p>Left caliper</p>')
    h = text_hash('side_title', es, tg); dec = add([], 'side_title', 1, 'en', 'title', h, 'false', 'L = left in both')
    idx = index(dec)
    assert verdict(idx, 'side_title', 1, 'en', 'title', h) == 'false'
    assert verdict(idx, 'side_title', 1, 'en', 'title', text_hash('side_title', es, dict(tg, title='Brake caliper R'))) is None   # text changed -> alarm returns
    assert verdict(idx, 'side_title', 1, 'en', 'title', text_hash('side_title', dict(es, title='Pinza R'), tg)) is None             # Spanish original changed
    RULE_VERSION['side_title'] = 2; assert verdict(idx, 'side_title', 1, 'en', 'title', text_hash('side_title', es, tg)) is None; RULE_VERSION.clear()   # rule rewritten
    assert verdict(idx, 'side_title', 2, 'en', 'title', h) is None and verdict(idx, 'side_title', 1, 'de', 'title', h) is None                       # no blanket exception per product
    assert tier('wrong_language') == 'suspect' and tier('num_title') == 'error'
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__' and '--selftest' in sys.argv: selftest()

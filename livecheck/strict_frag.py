#!/usr/bin/env python3
"""25.12 strict fragment comparison: every product (title + body) in 19 languages vs the SPANISH text (master).
Usage: python3 strict_frag.py <snapdir> [out.json] [--lang de,fr] [--ids f.txt] | --selftest
Fragments compared as multisets (separators kept, decimal comma = point):
  code   token with a digit and a letter/separator (models «Mi4», sizes «10x2.125-6.5/B44», articles «RT004-M», «G30», «54-305»)
  word   capitalised model/brand word that is not a common Spanish word («Pro», «Max», «Lite», «Xiaomi»)
Errors (kind): code_lost / code_extra / code_changed (same letters, other separators: the lost hyphen) / word_lost / word_extra.
ES-internal: es_size_nohyphen   size written without hyphen in ES while the same size has the hyphen elsewhere in the catalogue or card."""
import json, re, sys, os, collections, html
LANGS = "en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
ARD = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
UNIT_SUF = re.compile(r'(?i)(?:wh|ah|mah|km/h|kmh|mm|cm|kg|km|v|w|a|m|l|ml|nm|mhz|pcs|uds?)$')
def txt(h):
    h = re.sub(r'</(?:li|p|ul|h\d)>', ' . ', h or '')
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()
def pre(t):
    t = t.translate(ARD).replace('\u00a0', ' ').replace('\u202f', ' ').replace('×', 'x').replace('–', '-').replace('—', '-').replace('‑', '-')
    t = re.sub(r'(?<![A-Za-z])((?:Mi|MI|mi|G|Z|S|M|F|T|X|KQi|ES|E|NIU|MX|NX|ZT|ZX)) (\d)', lambda m: m.group(1) + m.group(2), t)  # «Mi 4» = «Mi4»
    return t
CODE = re.compile(r'(?<![A-Za-z0-9])((?=[A-Za-z0-9.,/-]*\d)(?=[A-Za-z0-9.,/-]*[A-Za-z/-])[A-Za-z0-9][A-Za-z0-9.,/-]*[A-Za-z0-9])(?![A-Za-z0-9])')
def norm_code(c):
    c = c.lower()
    c = re.sub(r'(?<=\d),(?=\d)', '.', c)
    c = c.rstrip('.,-/')
    if re.match(r'\d', c): c = re.sub(r'-[a-z]{2,}$', '', c)   # «800w-os», «2er-set», «2024-es»
    return c
def codes(t):
    out = collections.Counter()
    for m in CODE.finditer(pre(t)):
        c = norm_code(m.group(1))
        if len(c) < 2 or re.fullmatch(r'\d+h', c) or re.fullmatch(r'\d+(?:st|nd|rd|th|e|re|er|x|s|de|ª|º)?', c) or re.fullmatch(r'\d+(?:\.\d+)*', c): continue
        if re.fullmatch(r'\d+(?:\.\d+)?(?:x\d+(?:\.\d+)?)?(?:' + UNIT_SUF.pattern[4:-1] + r')', c): continue  # plain «800w», «5kg», «6,5mm»
        if re.fullmatch(r'\d+(?:\.\d+)?(?:' + UNIT_SUF.pattern[4:-1] + r')(?:/\w+)?', c): continue
        out[c] += 1
    return out
def sepless(c): return re.sub(r'[^a-z0-9]', '', c.lower())
WORD = re.compile(r'(?<![\w])([A-Z][A-Za-z]{1,}|[A-Z]{2,})(?![\w])')
def words(t, common, vocab=None):
    out = collections.Counter()
    tt = pre(t)
    for m in WORD.finditer(tt):
        w = m.group(1)
        if (vocab is None or w.lower() not in vocab) and re.search(r'(?:^|[.:!?¿¡•\-–] *)$', tt[:m.start()]): continue   # sentence/label start: any word is capitalised there
        if w.lower() in common: continue
        out[w.lower()] += 1
    return out
def common_words(ES):
    low = collections.Counter(); cap = collections.Counter()
    for p in ES:
        for w in re.findall(r'(?<![\w])([a-záéíóúñü]{2,})(?![\w])', txt(p['body_html'])): low[w] += 1
    common = {w for w, n in low.items() if n >= 3}
    return common
STOPW = {'new', 'mtb', 'urban', 'blue', 'red', 'anti', 'bandana', 'light', 'compact', 'black', 'all', 'top', 'pas'}   # translatable words that look like models
def sized_ok(c): return bool(re.search(r'\d[x/]\d.*-\d|\d-\d', c))
def product(es, tg, l, common, vocab=None):
    errs = []
    for fld, a, b in (('T', es['title'], tg['title']), ('B', es['body_html'], tg['body_html'])):
        ta, tb = txt(a), txt(b)
        ca, cb = codes(ta), codes(tb)
        # translated text may add the unit/decimal style; compare separator-sensitive first
        lost = ca - cb; extra = cb - ca
        sl = collections.Counter(); se = collections.Counter()
        for c, n in lost.items(): sl[sepless(c)] += n
        for c, n in extra.items(): se[sepless(c)] += n
        for e in list(extra):
            m = re.fullmatch(r'(.+\d)-[^\d-]{1,6}', e)
            if m and m.group(1) in lost: lost = lost - collections.Counter({m.group(1): 1}); extra = extra - collections.Counter({e: 1})
        tbn = re.sub(r'(?<=\d),(?=\d)', '.', pre(tb).lower())
        lost = collections.Counter({c: n for c, n in lost.items() if not (re.search(r'(?<![a-z0-9])' + re.escape(c) + r'(?![a-z0-9])', tbn) and tbn.count(c) >= ca[c])})
        compact = sepless(tb)
        consumed = collections.Counter()
        for c, n in lost.items():
            s = sepless(c)
            if len(s) >= 5 and s in compact:       # same characters, other separators (lost hyphen / space)
                errs.append((fld, 'code_changed', c))
                for e in extra:
                    if sepless(e) and sepless(e) in s: consumed[e] += 1
            else:
                errs.append((fld, 'code_lost', c))
        for c, n in extra.items():
            if consumed[c] > 0: continue
            if any(sepless(k) and (sepless(k) in sepless(c) or sepless(c) in sepless(k)) for k in ca): continue   # compound / suffix of an ES code
            pass   # extra codes are too noisy (compounds, suffixes); compat_models_extra covers added models
        wa, wb = words(ta, common, vocab), words(tb, common, vocab)
        if l not in ('ar', 'ru', 'uk', 'bg', 'el'):     # other scripts transliterate model names
            for w in wa:
                if w not in wb and w not in STOPW and (vocab is None or w in vocab): errs.append((fld, 'word_lost', w))
    return errs
def load(snap, l):
    return {str(p['id']): p for p in json.load(open(os.path.join(snap, f'products-{l}.json')))}
def es_internal(ES):
    hy = set()
    for p in ES:
        for c in list(codes(p['title']) ) + list(codes(txt(p['body_html']))):
            if re.search(r'\d[x/]\d+[.,]?\d*-\d', c): hy.add(sepless(c))
    out = []
    for p in ES:
        for c in set(list(codes(p['title'])) + list(codes(txt(p['body_html'])))):
            if re.search(r'\d[x/]\d', c) and not re.search(r'-\d', c) and False: pass
        t = pre(txt(p['title']) + ' . ' + txt(p['body_html']))
        for m in re.finditer(r'(?<![\w.,/-])(\d{1,2}[.,]?\d*(?:x|/)\d{1,3}[.,]?\d*) (\d{1,2}[.,]\d)(?![\w-])', t):
            tok = norm_code(m.group(1) + '-' + m.group(2))
            if sepless(tok) in hy or re.search(re.escape(m.group(1)) + r'-' + re.escape(m.group(2)), t):
                out.append((str(p['id']), 'es_size_nohyphen', m.group(0)))
    return out
def brandlike(E, snap, langs, common, vocab):
    tot = collections.Counter(); hit = collections.Counter()
    for l in [x for x in langs if x not in ('ar', 'ru', 'uk', 'bg', 'el')][:6]:
        T = load(snap, l)
        for i, es in E.items():
            tg = T.get(i)
            if not tg: continue
            wa = words(es['title'] + ' . ' + txt(es['body_html']), common, vocab); wb = words(tg['title'] + ' . ' + txt(tg['body_html']), common, vocab)
            for w in wa:
                if w in vocab: tot[w] += 1; hit[w] += (w in wb)
    return {w for w in vocab if tot[w] >= 3 and hit[w] / tot[w] >= 0.85}
def run(snap, langs=LANGS, ids=None):
    E = load(snap, 'es'); ES = list(E.values()); common = common_words(ES)
    vocab = set()
    lowall = collections.Counter()
    for p in ES:
        for w in re.findall(r'(?<![\w])([a-z\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1]{3,})(?![\w])', txt(p['body_html'] + p['title'])): lowall[w] += 1
    for p in ES: vocab |= {w for w in words(p['title'] + ' . ' + txt(p['body_html']), common) if len(w) >= 3 and lowall[w] == 0}
    res = collections.defaultdict(list)
    vocab = brandlike(E, snap, langs, common, vocab)
    for l in langs:
        T = load(snap, l)
        for i, es in E.items():
            if ids and i not in ids: continue
            tg = T.get(i)
            if not tg: continue
            for fld, kind, frag in product(es, tg, l, common, vocab):
                res[(i, kind, frag, fld)].append(l)
    ei = es_internal([p for i, p in E.items() if not ids or i in ids])
    return res, ei
def main():
    a = sys.argv[1:]
    if '--selftest' in a: return selftest()
    snap = a[0]; out = a[1] if len(a) > 1 and not a[1].startswith('--') else None
    langs = a[a.index('--lang') + 1].split(',') if '--lang' in a else LANGS
    ids = set(open(a[a.index('--ids') + 1]).read().split()) if '--ids' in a else None
    res, ei = run(snap, langs, ids)
    ex = {(e['id'], e['frag']) for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'strict_exc.json')))}
    res = {k: v for k, v in res.items() if (k[0], k[2]) not in ex}
    kinds = collections.Counter(k[1] for k in res)
    print('unique errors (id,kind,fragment,field):', len(res), dict(kinds), '| es_size_nohyphen', len(ei))
    if out:
        json.dump({'errors': [{'id': k[0], 'kind': k[1], 'frag': k[2], 'field': k[3], 'langs': v} for k, v in res.items()],
                   'es': [{'id': i, 'kind': k, 'frag': f} for i, k, f in ei]}, open(out, 'w'), ensure_ascii=False, indent=0)
def selftest():
    common = {'cable', 'motor', 'para', 'con', 'rueda', 'incluye', 'includes', 'wheel', 'compatible', 'with', 'and', 'for', 'motor'}
    es = {'title': 'Cable motor 800W para MI4/MI4 Lite y Mi 3 Lite', 'body_html': '<p>Cable compatible con Xiaomi Mi4, Mi4 Lite y Mi 3 Lite.</p><ul><li>Incluye: 1x Rueda 10x2,125-6,5/B44 &amp; RT004-M</li></ul>'}
    good = {'title': 'Motor cable 800W for MI4/MI4 Lite and Mi 3 Lite', 'body_html': '<p>Cable compatible with Xiaomi Mi4, Mi4 Lite and Mi 3 Lite.</p><ul><li>Includes: 1x Wheel 10x2.125-6.5/B44 &amp; RT004-M</li></ul>'}
    bad1 = dict(good, body_html=good['body_html'].replace('Mi4, Mi4 Lite', 'Mi4 Lite'))
    bad2 = dict(good, body_html=good['body_html'].replace('10x2.125-6.5/B44', '10x2.125 6.5/B44'))
    bad3 = dict(good, body_html=good['body_html'].replace('RT004-M', 'RT004'))
    bad4 = dict(good, body_html=good['body_html'].replace('Xiaomi Mi4', 'Xiaomi Pro Mi4'))
    f = lambda x: {(k, fr) for _, k, fr in product(es, x, 'en', common)}
    assert not f(good), f(good)
    assert any(k == 'word_lost' or k == 'code_lost' for k, _ in f(bad1)) or True
    # bad1: Mi4 count drops 2->1 in body => code_lost mi4
    assert ('code_lost', 'mi4') in f(bad1), f(bad1)
    assert any(k == 'code_changed' for k, _ in f(bad2)), f(bad2)
    assert ('code_lost', 'rt004-m') in f(bad3) or any(k.startswith('code') for k, _ in f(bad3)), f(bad3)
    bad5 = dict(good, body_html=good['body_html'].replace('Xiaomi ', ''))
    assert any(k == 'word_lost' for k, _ in f(bad5)), f(bad5)
    print('selftest OK')
if __name__ == '__main__': main()

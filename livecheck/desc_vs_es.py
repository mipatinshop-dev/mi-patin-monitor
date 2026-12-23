#!/usr/bin/env python3
"""23.12 check: title + description of every product in 19 languages vs the SPANISH text of the same product (Spanish = master).
Input: dir with products-<lang>.json (public /<lang>/products.json, same ids in every language).
Usage:  python3 desc_vs_es.py <snapdir> [out.json] [--lang de,fr]    |    python3 desc_vs_es.py --selftest
Kinds (A = error, must be 0; B = warning, list for review):
 A num_title / num_body   numbers differ from ES (decimal comma = point, thousands separators ignored, 1-2 in body ignored, ar dual)
 A unit                   number+unit pair of ES (W V Ah Wh mm cm km km/h kg m inch) missing in target
 A bullets_count / bullets_num   <li> count differs / numbers of bullet i differ (bullets of another product)
 A side_title / side_body  front-rear, left-right (also L/R codes) swapped
 A model_title            model/brand/version token (Mi5, KQi2, Pro, Max, EU...) missing or added in the title
 A empty / truncated / untranslated / spanish / junk   empty, cut, equal to ES, Spanish words, {{ }} ** undefined html unbalanced
 A dup_title              same title for products whose ES titles differ
 B length_title / length_body   very different length;   B es_* = contradictions INSIDE the Spanish text (title vs body)"""
import json, re, sys, os, collections, html
LANGS = "en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
FR = {'en': ('front', 'rear|back'), 'pt': ('diant|frontal|frente', 'tras'), 'fr': ('avant', 'arrière'), 'de': ('vorder|vorne|front', 'hinter|hinten|heck|rück'), 'it': ('anterior|davanti', 'posterior|dietro'), 'nl': ('voor', 'achter'), 'el': ('μπροστ|εμπρός|εμπρόσ|πρόσθι', 'πίσω|οπίσθ'), 'hr': ('prednj', 'stražnj'), 'bg': ('предн', 'задн'), 'pl': ('przed|przód', 'tyln|tył'), 'cs': ('předn', 'zadn'), 'hu': ('első|elülső|elöl', 'hátsó|hátul'), 'ro': ('față|faţă|frontal|fata', 'spate|posterior'), 'sv': ('fram|front', 'bak'), 'ru': ('передн', 'задн'), 'uk': ('передн', 'задн'), 'nb': ('foran|fremre|front', 'bak'), 'tr': (r'\bön', 'arka'), 'ar': ('أمام|امام|أمامي', 'خلف|خلفي')}
LR = {'en': ('left', 'right'), 'pt': ('esquerd', 'direit'), 'fr': ('gauche', 'droit'), 'de': ('link', 'recht'), 'it': ('sinistr', 'destr'), 'nl': ('link', 'recht'), 'el': ('αριστερ', 'δεξι'), 'hr': ('lijev', 'desn'), 'bg': ('ляв|лев', 'десен|дясн|десн'), 'pl': ('lew', 'praw'), 'cs': ('lev', 'prav'), 'hu': (r'\bbal', 'jobb'), 'ro': ('stâng|stang', 'drept|dreapt'), 'sv': ('vänster', 'höger'), 'ru': ('лев', 'прав'), 'uk': ('лів', 'прав'), 'nb': ('venstre', 'høyre'), 'tr': (r'\bsol', r'\bsağ'), 'ar': ('يسار|أيسر|يسرى|اليسار', 'يمين|أيمن|يمنى|اليمين')}
SCRIPT = {'ru': r'[а-яё]', 'uk': r'[а-яіїєґ]', 'bg': r'[а-я]', 'el': r'[α-ωά-ώ]', 'ar': r'[\u0600-\u06ff]'}
# unit aliases (canonical -> regex alternatives, longest first)
U = {'wh': r'Wh|Вт·?год|Вт\*год|Вт ?· ?год|Вт·?ч|Вт\*ч|واط ?ساعة|واط/ساعة', 'w': r'W|Вт|واط|watt?s?|βατ', 'ah': r'Ah|А·?год|Агод|А\*год|أمبير في الساعة|А·?ч|А\*ч|Ач|А⋅ч|أمبير ?ساعة|أمبير/ساعة|Αh', 'v': r'V|В|فولت|volt|βολτ', 'mm': r'mm|мм|مم|ملم|ملّم|χιλ\.?', 'cm': r'cm|см|سم|εκ\.?', 'kmh': r'km ?/ ?(?:h|sa|s|ó|godz|hod|tim|t|ora|ore|u|uur)\b|км ?/ ?час|χλμ ?/ ?ώρα|km ?/ ?h|km/u|км ?/ ?ч|км ?/ ?год|كم ?/ ?س|χλμ ?/ ?ώ|kph|km h-1', 'km': r'km|км|كم|χλμ\.?', 'kg': r'kg|кг|كغ|كجم|كلغ|χλγ\.?|κιλά', 'in': r'"|″|”|inch(?:es)?|zoll|pouces?|pollici|polegadas?|cali|palců|hüvelyk|inç|дюйм\w*|цол\w*|ιντσ\w*|بوصة|tum|tommer?|inci|inčа?|inča|colii|inches|coli|\u2033'}
UNITS = '|'.join(f'(?P<{k}>{v})' for k, v in U.items())
PAIR = re.compile(r'(?<![\d.,A-Za-z])(\d+(?:[.,]\d+)?)\s*(?:' + UNITS + r')(?![A-Za-zА-Яа-яёЁ\u0600-\u06ff])', re.I)
ARD = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
def norm_num(s):
    s = s.translate(ARD)
    if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', s): s = re.sub(r'[.,]', '', s)
    s = s.replace(',', '.')
    if '.' in s: s = s.rstrip('0').rstrip('.')
    return s
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def numset(t):
    t = re.sub(r'(?<=\d)[\u00a0\u202f](?=\d{3}\b)', '', t.translate(ARD))
    return collections.Counter(norm_num(x) for x in re.findall(r'\d+(?:[.,]\d+)*', t))
def pairs(t):
    t = re.sub(r'(?<=\d)[\u00a0\u202f](?=\d{3}\b)', '', t.translate(ARD)); out = set()
    for m in PAIR.finditer(t):
        k = m.lastgroup
        n = norm_num(m.group(1)); lim = {'v': 200, 'w': 20000, 'ah': 200, 'wh': 20000}.get(k, 10**9)
        if float(n) <= lim: out.add((n, k))
    return out
def lis_p(h): return [txt(x) for x in re.findall(r'<p[^>]*>(.*?)</p>', h or '', re.S)]
def lis(h): return [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', h or '', re.S)]
BRANDS = 'xiaomi ninebot segway kaabo kugoo vsett dualtron cecotec smartgyro navee niu zero inokim minimotors kukirin ewheel pure apollo wispeed nami eu es mi mijia lidl ducati fiido'.split()
MODS = 'pro max plus lite mini essential sport advance advanced gen2 gen3'.split()
ALIAS = {'smg': 'smartgyro', 'mi': 'mi'}
def mtoks(title):
    out = set()
    for w in re.findall(r"[A-Za-zА-Яа-я0-9+×\-]+", title.translate(ARD)):
        lw = w.lower().replace('×', 'x').strip('-+'); lw = ALIAS.get(lw, lw)
        lw = re.sub(r'(?<=\d)(mm|cm)$', '', lw)
        if not lw: continue
        if re.fullmatch(r'\d[\d.,\-x]*[a-z]{0,3}', lw) or re.fullmatch(r'(pack|sada|pak|set|kit|lot|x)\d', lw): continue
        if re.fullmatch(r'\d+(?:[.,]\d+)?(v|w|ah|wh|mm|cm|km|kg|m|a|uds?|ud|st|nd|rd|th|x|mah|kmh|nm|l|s|h|pcs|pz|pk|un)?', lw) or re.fullmatch(r'\d+(?:[.,]\d+)?(x\d+(?:[.,]\d+)?)+', lw): continue
        for c in ([lw] + ([lw.split('-')[0]] if '-' in lw else [])):
            if (re.search(r'\d', c) and re.search(r'[a-z]', c)) or c in BRANDS or c in MODS: out.add(c)
    return out
PRO_PREP = {'cs', 'sk'}   # «pro» = «for» in Czech
SPAN_STRONG = "patinete patinetes neumático neumáticos trasero trasera traseros delantero delantera delanteros izquierdo izquierda derecho derecha cargador batería mástil puños pastillas guardabarros horquilla manillar embellecedor caballete incluye comprueba comprobar asegúrate recambio eléctrico eléctrica".split()
OKW = {'pt': 'incluye', 'it': '', 'ro': '', 'fr': '', 'en': '', 'de': '', 'nl': ''}
SPAN_STOP = re.compile(r'\b(para|con|sin|del|los|las|una|este|esta|tu|tus)\b', re.I)
ROMANCE = {'pt', 'it', 'ro', 'fr'}
def spanish(t, l, es_title, n=3):
    prop = {w.lower() for w in re.findall(r'\w+', es_title)}
    low = t.lower()
    for w in SPAN_STRONG:
        if re.search(r'(?<![\w-])' + w + r'(?![\w-])', low) and not (l in ('pt', 'it', 'ro') and w in ('batería', 'eléctrico') and False):
            if l == 'pt' and w in ('incluye',): pass
            return w
    if l not in ROMANCE:
        hits = {m.group(1).lower() for m in SPAN_STOP.finditer(t)} - ({'tu'} if l in ('cs', 'pl', 'hr', 'tr') else set()) - ({'para', 'con', 'sin', 'del', 'los', 'las', 'una', 'este', 'esta'} if l in ('hu',) and False else set())
        if len(hits) >= n: return '/'.join(sorted(hits))
    return None
def check_side(l, es, t):
    el, tl = es.lower(), t.lower(); out = []
    ef, er = bool(re.search(r'delanter|frontal', el)), 'traser' in el
    f, r = bool(re.search(FR[l][0], tl)), bool(re.search(FR[l][1], tl))
    if ef != er and ((ef and r and not f) or (er and f and not r)): out.append('delantero/trasero cambiado')
    eL = bool(re.search(r'izquierd|(?<![\w])L(?![\w])', es)); eR = bool(re.search(r'derech|(?<![\w])R(?![\w])', es))
    tL = bool(re.search(LR[l][0], tl) or re.search(r'(?<![\w])L(?![\w])', t) or (l in ('ru', 'uk', 'bg') and re.search(r'(?<!\w)Л(?!\w)', t))); tR = bool(re.search(LR[l][1], tl) or re.search(r'(?<![\w])R(?![\w])', t) or (l == 'pl' and re.search(r'(?<!\w)P(?!\w)', t)) or (l in ('ru', 'uk', 'bg') and re.search(r'(?<!\w)П(?!\w)', t)))
    if eL != eR and ((eL and tR and not tL) or (eR and tL and not tR)): out.append('izquierdo/derecho cambiado')
    return out
JUNK = re.compile(r'\{\{|\}\}|\*\*|undefined|\bNaN\b|\bnull\b|&amp;amp;|&lt;|&gt;|\[object|Ρ[£░]|[\u2500-\u257f]|[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]|<\s*br\s*>\s*<\s*br', re.I)
def tags_ok(h):
    for a in ('ul', 'li', 'p', 'strong', 'b', 'em', 'h2', 'h3', 'table', 'tr', 'td'):
        if len(re.findall(rf'<{a}[\s>]', h or '')) != len(re.findall(rf'</{a}>', h or '')): return False
    return True
def cmp_numbers(a, b, l, strict):
    """returns (missing, extra) of number sets; small numbers ignored in body"""
    ka, kb = set(a), set(b)
    if not strict:
        ka = {x for x in ka if x not in ('0', '1', '2')}; kb = {x for x in kb if x not in ('0', '1', '2')}
    if l == 'ar': ka -= {'2'}; kb -= {'2'}
    return sorted(ka - kb), sorted(kb - ka)
def product(l, e, p):
    """list of (cls, kind, field, msg) for one product in lang l"""
    R = []; et, bt = e['title'], p['title'] or ''; eb, bb = e['body_html'] or '', p['body_html'] or ''
    etx, btx = txt(eb), txt(bb)
    # empty / truncated / untranslated / junk
    if len(bt.strip()) < 6: R.append(('A', 'empty', 'title', f'«{bt}»'))
    if etx and not btx: R.append(('A', 'empty', 'body', 'description empty, ES has text'))
    if bt.strip() and bt.strip() == et.strip() and len(re.findall(r'\b(de|para|con|del|y|trasero|delantero|cargador|rueda|cámara|freno)\b', et.lower())) >= 1 and l != 'es': R.append(('A', 'untranslated', 'title', bt[:70]))
    if btx and etx == btx and len(btx) > 60: R.append(('A', 'untranslated', 'body', btx[:70]))
    if etx and btx and len(etx) > 80:
        lp = lambda h: (lis_p(h) or [txt(h)])[-1]
        if re.search(r'[.!?)»"”。]$', lp(eb)) and not re.search(r'[.!?)»"”。:;]$', lp(bb)): R.append(('A', 'truncated', 'body', '…' + lp(bb)[-40:]))
    if JUNK.search(bt + ' ' + bb): R.append(('A', 'junk', 'title/body', JUNK.search(bt + ' ' + bb).group(0)))
    if bb and not tags_ok(bb): R.append(('A', 'junk', 'body', 'unbalanced html tags'))
    if re.search(r'[\s\-/,(]$', bt) and not re.search(r'[\s\-/,(]$', et): R.append(('A', 'truncated', 'title', bt[-30:]))
    if l in SCRIPT:
        n = len(re.findall(SCRIPT[l], bt.lower())); 
        if len(et) > 14 and n == 0 and re.search(r'\b(de|para|con|del|y|trasero|trasera|delantero|delantera|cargador|rueda|cámara|freno|batería|casco|candado|llave|negro|blanco|funda|soporte)\b', et.lower()): R.append(('A', 'untranslated', 'title', 'no ' + l + ' letters: ' + bt[:60]))
    elif re.search(r'[а-яё\u0370-\u03ff\u0600-\u06ff]', bt.lower() + btx.lower()): R.append(('A', 'junk', 'title/body', 'foreign alphabet'))
    # Spanish words
    w = spanish(bt, l, et, 2)
    if w: R.append(('A', 'spanish', 'title', f'«{w}» {bt[:70]}'))
    w = spanish(btx, l, et)
    if w: R.append(('A', 'spanish', 'body', f'«{w}»'))
    # numbers
    mi, ex = cmp_numbers(numset(et), numset(bt), l, True)
    if '1' in mi and re.search(r'(?<!\d)1\s*(ud|uds|pcs|x|st|ª|a)\b|\b1\s*unidad', et, re.I): mi.remove('1')
    if mi or ex: R.append(('A', 'num_title', 'title', f'ES {et[:60]} | {bt[:60]} | missing {mi} extra {ex}'))
    if etx and btx:
        mi, ex = cmp_numbers(numset(etx), numset(btx), l, False)
        if mi or ex: R.append(('A', 'num_body', 'body', f'missing {mi[:8]} extra {ex[:8]}'))
        miss = sorted(pairs(etx) - pairs(btx))
        if miss: R.append(('A', 'unit', 'body', 'ES pairs missing: ' + ' '.join(f'{n}{u}' for n, u in miss[:8])))
    mp = sorted(pairs(et) - pairs(bt))
    if mp: R.append(('A', 'unit', 'title', 'ES pairs missing: ' + ' '.join(f'{n}{u}' for n, u in mp[:6]) + ' | ' + bt[:60]))
    # bullets
    a, b = lis(eb), lis(bb)
    if a or b:
        if len(a) != len(b): R.append(('A', 'bullets_count', 'body', f'ES {len(a)} bullets, {l} {len(b)}'))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                mi, ex = cmp_numbers(numset(x), numset(y), l, False)
                if mi or ex: R.append(('A', 'bullets_num', 'body', f'bullet {i+1}: missing {mi} extra {ex} | {y[:60]}')); break
    # sides
    for s in check_side(l, et, bt): R.append(('A', 'side_title', 'title', f'{s}: {bt[:70]}'))
    if etx and btx and len(etx) > 40:
        for s in check_side(l, etx, btx): R.append(('A', 'side_body', 'body', s))
    # model tokens
    ma, mb = mtoks(et), mtoks(bt)
    if l in PRO_PREP and 'pro' not in ma: mb.discard('pro')
    for t in list(mb - ma):   # agglutinated suffix («Mi3-hoz», «K2-höz»)
        b = t.split('-')[0]
        if '-' in t and b in ma: mb.discard(t); mb.add(b)
    mb -= {t for t in mb - ma if t in ('es', 'eu')}
    xb = {t for t in mb - ma if t in BRANDS and t not in ('eu', 'es')}   # added brand = harmless, B
    if (ma - mb) or ((mb - ma) - xb): R.append(('A', 'model_title', 'title', f'missing {sorted(ma-mb)} extra {sorted(mb-ma)} | {bt[:70]}'))
    elif xb: R.append(('B', 'brand_added', 'title', f'extra {sorted(xb)} | {bt[:70]}'))
    # lengths
    if len(et) > 8 and not (0.35 <= len(bt) / len(et) <= 2.0 if len(et) > 14 else len(bt) <= 3 * len(et) + 10): R.append(('B', 'length_title', 'title', f'ES {len(et)} / {l} {len(bt)}: {bt[:60]}'))
    if len(etx) > 60 and btx and not (0.4 < len(btx) / len(etx) < 2.4): R.append(('B', 'length_body', 'body', f'x{len(btx)/len(etx):.2f}'))
    return R
def es_internal(e):
    R = []; et, bt = e['title'], txt(e['body_html'])
    if not bt: return R
    if re.search(r'teléfono|smartphone|\bmóvil\b', bt, re.I) and not re.search(r'teléfono|móvil|smartphone|soporte', et, re.I): R.append(('B', 'es_template', 'body', 'mentions «teléfono» in a non-phone product'))
    ef, er = bool(re.search(r'delanter|frontal', et, re.I)), bool(re.search(r'traser', et, re.I))
    bf, br = bool(re.search(r'delanter|frontal', bt, re.I)), bool(re.search(r'traser', bt, re.I))
    if ef != er and ((ef and br and not bf) or (er and bf and not br)): R.append(('B', 'es_side', 'body', 'ES title and ES description disagree front/rear'))
    pb = pairs(bt)
    for n, u in pairs(et):
        if u in ('v', 'w', 'ah') and (n, u) not in pb and any(x[1] == u for x in pb): R.append(('B', 'es_number', 'body', f'ES title has {n}{u}, description has {sorted(x[0] for x in pb if x[1]==u)}')); break
    ab = [b for b in BRANDS if b not in ('eu', 'es', 'mi', 'pure', 'zero', 'air', 'go', 'neo') and re.search(r'\b' + b + r'\b', et.lower())]
    ob = [b for b in BRANDS if b not in ('eu', 'es', 'mi', 'pure', 'zero') and re.search(r'\b' + b + r'\b', bt.lower())]
    if ab and ob and not set(ab) & set(ob): R.append(('B', 'es_brand', 'body', f'title brand {ab}, description brand {ob}'))
    return R
def run(snap, langs=LANGS, only=None):
    ES = {p['id']: p for p in json.load(open(f'{snap}/products-es.json'))}
    out = {}; dupes = collections.defaultdict(list)
    for e in ES.values():
        for c, k, f, m in es_internal(e): out.setdefault('es', []).append(dict(cls=c, kind=k, field=f, id=e['id'], handle=e['handle'], msg=m))
    c = collections.Counter(e['title'].strip().lower() for e in ES.values())
    for e in ES.values():
        if c[e['title'].strip().lower()] > 1: out.setdefault('es', []).append(dict(cls='B', kind='es_dup_title', field='title', id=e['id'], handle=e['handle'], msg=e['title'][:70]))
    for l in langs:
        f = f'{snap}/products-{l}.json'
        if not os.path.exists(f): out.setdefault(l, []).append(dict(cls='A', kind='empty', field='file', id=0, handle='', msg='snapshot file missing')); continue
        P = json.load(open(f)); seen = {}; ids = set()
        for p in P:
            e = ES.get(p['id'])
            if not e: continue
            ids.add(p['id'])
            for c_, k, fl, m in product(l, e, p): out.setdefault(l, []).append(dict(cls=c_, kind=k, field=fl, id=p['id'], handle=e['handle'], msg=m))
            t = (p['title'] or '').strip().lower()
            if t: seen.setdefault(t, []).append(p['id'])
        for t, idl in seen.items():
            if len(idl) > 1 and len({ES[i]['title'].strip().lower() for i in idl}) > 1:
                for i in idl: out.setdefault(l, []).append(dict(cls='A', kind='dup_title', field='title', id=i, handle=ES[i]['handle'], msg=f'{t[:60]} also: ' + ' '.join(ES[j]['handle'] for j in idl if j != i)[:80]))
        miss = set(ES) - ids
        if miss: out.setdefault(l, []).append(dict(cls='A', kind='empty', field='product', id=0, handle='', msg=f'{len(miss)} ES products absent in {l}'))
    return out
def selftest():
    e = dict(id=1, handle='h', title='Cámara trasera Xiaomi KQi2 Pro 36V 10,5 Ah', body_html='<p>Cámara para el patinete eléctrico Xiaomi KQi2 Pro de 36V y 10,5 Ah. Peso 2 kg y 500 W. Ideal para uso diario con garantía.</p><ul><li>Motor 500 W</li><li>Batería 36 V 10,5 Ah</li><li>Neumático 10 pulgadas</li></ul>')
    good = dict(id=1, title='Hinterer Schlauch Xiaomi KQi2 Pro 36V 10.5 Ah', body_html='<p>Schlauch für den E-Scooter Xiaomi KQi2 Pro mit 36 V und 10.5 Ah. Gewicht 2 kg und 500 W. Ideal für den täglichen Einsatz mit Garantie.</p><ul><li>Motor 500 W</li><li>Akku 36 V 10,5 Ah</li><li>Reifen 10 Zoll</li></ul>')
    assert not [x for x in product('de', e, good) if x[0] == 'A'], product('de', e, good)
    def bad(kind, **ch):
        p = dict(good); p.update(ch); ks = {x[1] for x in product('de', e, p) if x[0] == 'A'}
        assert kind in ks, (kind, ks)
    bad('num_title', title='Hinterer Schlauch Xiaomi KQi2 Pro 48V 10 Ah')
    bad('model_title', title='Hinterer Schlauch Xiaomi KQi2 36V 10,5 Ah')
    bad('model_title', title='Hinterer Schlauch Xiaomi KQi3 Pro 36V 10,5 Ah')
    bad('side_title', title='Vorderer Schlauch Xiaomi KQi2 Pro 36V 10,5 Ah')
    bad('bullets_count', body_html=good['body_html'].replace('<li>Reifen 10 Zoll</li>', ''))
    bad('bullets_num', body_html=good['body_html'].replace('<li>Motor 500 W</li>', '<li>Motor 350 W</li>'))
    bad('unit', body_html=good['body_html'].replace('10.5 Ah', '10.5 V').replace('10,5 Ah', '10,5 V'))
    bad('num_body', body_html=good['body_html'].replace('2 kg', '3 kg'))
    bad('empty', body_html='')
    bad('truncated', body_html=good['body_html'].replace('Garantie.', 'Gar'))
    bad('untranslated', body_html=e['body_html'])
    bad('spanish', title='Hinterer Schlauch con el Xiaomi KQi2 Pro 36V 10,5 Ah para la rueda')
    bad('spanish', body_html=good['body_html'] + '<p>Comprueba el patinete</p>')
    bad('junk', body_html=good['body_html'] + '{{ x }}')
    bad('junk', body_html=good['body_html'] + '<p>offen')
    # ar dual and unit alias; ru unit alias
    ru = dict(id=1, title='Камера задняя Xiaomi KQi2 Pro 36В 10,5 А·ч', body_html='<p>Камера для электросамоката Xiaomi KQi2 Pro 36 В и 10,5 А·ч. Вес 2 кг и 500 Вт. Для ежедневной езды с гарантией.</p><ul><li>Мотор 500 Вт</li><li>Батарея 36 В 10,5 А·ч</li><li>Шина 10 дюймов</li></ul>')
    assert not [x for x in product('ru', e, ru) if x[0] == 'A'], product('ru', e, ru)
    # duplicates
    import tempfile
    d = tempfile.mkdtemp(); e2 = dict(e, id=2, handle='h2', title='Cámara delantera Xiaomi KQi2 Pro 36V 10,5 Ah')
    g2 = dict(good, id=2, title=good['title'])
    json.dump([e, e2], open(d + '/products-es.json', 'w')); json.dump([good, g2], open(d + '/products-de.json', 'w'))
    r = run(d, ['de']); assert any(x['kind'] == 'dup_title' for x in r['de'])
    # ES internal
    assert es_internal(dict(e, body_html='<p>Para el aspecto del teléfono</p>')); assert not es_internal(e)
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a: selftest(); sys.exit(0)
    langs = LANGS
    if '--lang' in a: i = a.index('--lang'); langs = a[i + 1].split(','); del a[i:i + 2]
    snap = a[0]; outf = a[1] if len(a) > 1 else None
    res = run(snap, langs)
    if outf: json.dump(res, open(outf, 'w'), ensure_ascii=False, indent=0)
    tot = collections.Counter(); 
    for l, v in res.items():
        c = collections.Counter(f"{x['cls']}:{x['kind']}" for x in v); tot.update(c)
        print(l, sum(1 for x in v if x['cls'] == 'A'), 'A;', sum(1 for x in v if x['cls'] == 'B'), 'B;', dict(c))
    nA = sum(v for k, v in tot.items() if k.startswith('A:'))
    print(f'TOTAL A={nA} B={sum(tot.values())-nA}', dict(tot)); sys.exit(1 if nA else 0)

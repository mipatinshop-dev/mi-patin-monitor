#!/usr/bin/env python3
"""23.12 check: the SPANISH text contradicts itself or is empty/wrong (source defects found by the tester project, batches 2-3), + warranty term in all 20 languages.
Usage: python3 es_consistency.py <snapdir> [out.json] [--langs es,de] | --selftest.   Kinds:
 A elec_title_body   current/voltage/capacity/power in the title (A V Ah Wh W) not in the description (a description range that contains it is fine)
 A dim_title_body    tyre/wheel size AxB of the title appears in the description with another second number (width 2,5 vs 2)
 A lock_length       lock/chain length in the title differs from the length in the description
 A warranty_term     a warranty term other than 3 years / 36 months (any of 20 languages, title+description)
 A template_empty    «ha sido diseñado para cumplir la función descrita» (empty phrase)
 A template_other    «Mejora la adherencia y la estabilidad» on a product that is not a tyre/wheel/scooter
 A helmet_data       helmet description without safety norm (EN 1078) or without head size in cm
 B elec_body_extra / lock_length_extra  title value present but the description also states another value (EWM583: 48v / 52V; ACA-002: 105cm / 1,20 m)
 B bike_specs        bike description without motor power, battery or range
 B typo_title        a rare word one letter away from a frequent word of other titles (Oirginal, Dualton, resitencia)
 B compat_voltage    charger/battery of 48 V+ whose compatibility text names Xiaomi/Ninebot ES/Max (36 V scooters)"""
import json, re, sys, os, collections, html
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))   # works under python3 -I
LANGS = "es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
txt = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
N = r'(\d+(?:[.,]\d+)?)'
def vals(t, unit, minus=''):
    t = t.replace('\u00a0', ' ')
    fl = 0 if unit == 'A' else re.I
    return {x.replace(',', '.').rstrip('0').rstrip('.') if '.' in x.replace(',', '.') else x for x in re.findall(N + r'\s*' + unit + r'(?![A-Za-zÁ-ÿ0-9])', t, fl)}
def rng(t, unit):
    return [(float(a.replace(',', '.')), float(b.replace(',', '.'))) for a, b in re.findall(N + r'\s*[-–]\s*' + N + r'\s*' + unit + r'(?![A-Za-z])', t)]
UN = {'a': r'A', 'v': r'V', 'ah': r'Ah', 'wh': r'Wh', 'w': r'W'}
def elec(title, body):
    out = []
    for k, u in UN.items():
        tv = vals(title, u); bv = vals(body, u)
        # 25+25 A: title parts
        for m in re.findall(N + r'\s*\+\s*' + N + r'\s*' + u + r'(?![A-Za-z])', title): tv |= set(m)
        if not tv or not bv: continue
        if tv & bv: continue
        if any(lo <= float(x) <= hi for x in tv for lo, hi in rng(body, u)): continue
        out.append(f'{k.upper()}: title {sorted(tv)} / description {sorted(bv)[:6]}')
    return out
DIM = re.compile(r'(\d{1,2}(?:[.,]\d+)?)\s*[x×]\s*(\d(?:[.,]\d+)?)')
def dims(t):
    n = lambda s: s.replace(',', '.').rstrip('0').rstrip('.') if '.' in s.replace(',', '.') else s
    return {(n(a), n(b)) for a, b in DIM.findall(t)}
def dimcheck(title, body):
    out = []; td = dims(title); bd = dims(body)
    for a, b in td:
        diff = {y for x, y in bd if x == a and y != b}
        if diff and (a, b) not in bd: out.append(f'{a}x{b} in title, {a}x{sorted(diff)} in description')
    return out
def length_cm(t):
    s = set()
    for n, u in re.findall(N + r'\s*(cm|metros?|mts?|m)(?![A-Za-z])', t.replace('\u00a0', ' '), re.I):
        v = float(n.replace(',', '.')); s.add(round(v * (1 if u.lower() == 'cm' else 100)))
    return s
WAR = re.compile(r'(?:garant|warrant|gwaranc|záruk|garanc|jamstv|гаранци|гарант|εγγύη|ضمان|guarant)[^.<>]{0,50}?(\d+)\s*[-–]?\s*(años?|years?|jahre?n?|jaar|ans?|anni|anos?|lata|let|rok\w*|év|ani|år|рок\w*|год\w*|лет|έτ\w*|سنو\w*|سنة|yıl|godin\w*|mes\w*|months?|monate?n?|mois|mesi|maanden|miesi\w*|měs\w*|hó\w*|luni|måned\w*|місяц\w*|месяц\w*|μήν\w*|شهر\w*|ay\b|mjesec\w*)', re.I)
WAR2 = re.compile(r'(\d+)\s*[-–]?\s*(years?|jahre?|jaar|ans?|anni|anos?|años?|lata|let|év|ani|år|yıl)[^.<>]{0,20}?(?:garant|warrant|gwaranc|záruk|garanc|jamstv)', re.I)
def warranty(t):
    out = []
    for n, u in WAR.findall(t) + WAR2.findall(t):
        months = bool(re.match(r'mes|month|mon|mois|mesi|maand|miesi|měs|hó|luni|måned|місяц|месяц|μήν|شهر|ay$|mjesec', u, re.I)) or u.lower() == 'ay'
        n = int(n)
        if (months and n != 36) or (not months and n != 3): out.append(f'{n} {u}')
    return out
def helmet(title, body, tags):
    if 'sub:cascos' not in tags or re.search(r'chaleco|casco\s*-\s*urho', title, re.I) and 'cascos' not in ' '.join(tags): return []
    if re.search(r'chaleco|ropa|guantes', title, re.I): return []
    out = []
    if not re.search(r'EN ?1078|EN ?1080|norma|certific|CE\b|homolog', body, re.I): out.append('no safety norm')
    if not re.search(r'\d+\s*[-–]\s*\d+\s*cm|cm\b|circunferencia|contorno|talla', body + ' ' + title, re.I): out.append('no head size')
    return out
def typos(P):
    freq = collections.Counter(w.lower() for p in P for w in set(re.findall(r'[A-Za-zÁ-ÿ]{6,}', p['title'])))
    allf = collections.Counter(w.lower() for p in P for w in set(re.findall(r'[A-Za-zÁ-ÿ]{6,}', p['title'] + ' ' + txt(p.get('body_html')))))
    big = [w for w, c in allf.items() if c >= 12]; rare = {w for w, c in freq.items() if c <= 2 and allf[w] <= 3}
    out = {}
    for w in rare:
        for b in big:
            if abs(len(w) - len(b)) <= 1 and w != b and w[:-1] != b[:-1] and w[:len(b)-1] != b[:-1] and b[:len(w)-1] != w[:-1] and lev1(w, b): out[w] = b; break
    return out
def lev1(a, b):
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1 or (sum(x != y for x, y in zip(a, b)) == 2 and any(a[i] == b[i + 1] and a[i + 1] == b[i] for i in range(len(a) - 1)))
    if len(a) > len(b): a, b = b, a
    return any(a == b[:i] + b[i + 1:] for i in range(len(b)))

TSIZE = re.compile(r'(?<![\d.,])(\d{1,2}(?:[.,]\d+)?)\s*[x×]\s*(\d(?:[.,]\d+)?)(?:\s*[-/ ]\s*(\d(?:[.,]\d+)?))?(?![\d])')
def _n(x): return None if x is None or x == '' else (x.replace(',', '.').rstrip('0').rstrip('.') if '.' in x.replace(',', '.') else x)
def tsizes(t): return {(_n(a), _n(b), _n(c)) for a, b, c in TSIZE.findall(t)}
ETRTO = {'29': '622', '28': '622', '27.5': '584', '26': '559', '24': '507', '20': '406', '16': '305'}
COLORS = {'negro': 'negro', 'negra': 'negro', 'blanco': 'blanco', 'blanca': 'blanco', 'rojo': 'rojo', 'roja': 'rojo', 'azul': 'azul', 'verde': 'verde', 'gris': 'gris', 'amarillo': 'amarillo', 'naranja': 'naranja', 'rosa': 'rosa', 'beis': 'beis', 'morado': 'morado', 'plata': 'plata', 'dorado': 'dorado'}
def colors(t): return {COLORS[w] for w in re.findall(r'\b(' + '|'.join(COLORS) + r')\b', t.lower())}
def more(t, b, tags, ptype):
    R = []
    ts, bs = tsizes(t), tsizes(b)
    for x in ts:
        if x in bs and re.search(r'(?i)a diferencia de|no (?:lo )?confund|en lugar de|compar|(?:tu|su|el) (?:patinete|modelo) (?:lleva|monta|equipa|usa|tiene)|si (?:tu|su) (?:patinete|modelo)|medida (?:original|de f[aá]brica)', b): continue   # the description names the title's own size AND says it compares/alternates with another one: not a contradiction
        if re.search(r'(?i)conector|\bdc\b|puerto|jack|cargador', t) and x[0] in ('5.5', '3.5', '2.1', '2.5'): continue   # plug sizes 5,5x2,5 are not tyre sizes
        if any(y != x and ((y[0] == x[0] and (y[1] != x[1] or (x[2] and y[2] and x[2] != y[2]))) or (y[1] == x[1] and y[0] != x[0])) for y in bs): R.append(('A', 'tyre_size_title_body', f'title {"x".join(q for q in x if q)}, description {sorted("x".join(q for q in y if q) for y in bs)[:3]}'))
    for m in re.finditer(r'(\d{2,3})-(\d{3})', t):
        pass
    m = re.search(r'(?<!\d)(\d{2}(?:[.,]5)?)\s*[x×]', t); e = re.search(r'(?<![\d-])(\d{2,3})-(\d{3})(?![\d-])', t)
    if m and e and ETRTO.get(_n(m.group(1))) and e.group(2) != ETRTO[_n(m.group(1))]: R.append(('A', 'etrto_title', f'{m.group(1)}" tyre with ETRTO {e.group(0)}, expected -{ETRTO[_n(m.group(1))]}'))
    for sm in re.findall(r'(?<![\w])(\d{1,2})\s?S\s?(?:\d{1,2}\s?P)?(?![\w])', t + ' ' + b):
        exp = int(sm) * 3.65
        tv = [float(x) for x in vals(t, 'V')]
        if tv and int(sm) in (7, 10, 13, 14, 16, 20) and not any(abs(v - exp) <= 0.14 * exp for v in tv): R.append(('A', 'series_voltage', f'{sm}S ≈ {exp:.0f} V, title says {sorted(tv)} V'))
    et_, eb = colors(t), colors(re.sub(r'.*?Incluye', 'Incluye', b, count=1, flags=re.S)) if 'Incluye' in b else set()
    if et_ and eb and not (et_ <= eb or eb <= et_) and not re.search(r'varios|colores', t, re.I): R.append(('B', 'color_title_incluye', f'title {sorted(et_)}, Incluye {sorted(eb)}'))
    if re.match(r'\s*c[aá]mara', t, re.I) and re.search(r'neum|rueda|llanta|v[aá]lvula|\d\s*[x×]\s*\d|bici|patinete', t + ' ' + b[:200], re.I) and re.search(r'videoc|grabaci|resoluci|ángulo de visi|visualizaci|\bfps\b|\blentes?\b|\bfull ?hd\b|1080p|vídeo|video', b, re.I): R.append(('A', 'cam_video', 'tyre tube described as a video camera'))
    if re.search(r'\b(para|con|de|del|y)[A-Z][a-z]{3,}|\d[A-Z][a-z]{3,}', t): R.append(('B', 'typo_glue', re.search(r'\b(para|con|de|del|y)[A-Z][a-z]{3,}|\d[A-Z][a-z]{3,}', t).group(0)))
    if re.search(r'(?<=\s)-\d+\s?dB', t): R.append(('B', 'hyphen_minus', re.search(r'-\d+\s?dB', t).group(0)))
    if re.search(r'\bpor (reforzada|original|resistente|premium|mejorada)\b|a medida por [a-z]', b): R.append(('B', 'brand_cut', re.search(r'\bpor (reforzada|original|resistente|premium|mejorada)\b|a medida por [a-z]\w*', b).group(0)))
    if re.search(r'\w\?\w', t + ' ' + b): R.append(('A', 'junk_qmark', re.search(r'.{8}\w\?\w.{8}', t + ' ' + b).group(0) if re.search(r'.{8}\w\?\w.{8}', t + ' ' + b) else '?'))
    ct = {c.upper() for c in re.findall(r'(?<![\w-])([A-Za-z]{1,3}\d{2,}[A-Za-z0-9-]*)(?![\w])', t) if len(c) >= 4}
    cb = {c.upper() for c in re.findall(r'(?<![\w-])([A-Za-z]{1,3}\d{2,}[A-Za-z0-9-]*)(?![\w])', b) if len(c) >= 4}
    for c in ct:
        pre = re.match(r'[A-Z]+', c).group(0)
        other = {x for x in cb if x.startswith(pre) and x != c and not x.startswith(c) and not c.startswith(x)}
        if c not in cb and other and not (cb & ct): R.append(('B', 'code_title_body', f'title {c}, description {sorted(other)[:3]}')); break
    key = (ptype or '').lower().split(' ')[0][:6]
    if key in ('contro', 'motor', 'batera', 'bater', 'pantal', 'neumát', 'cámara', 'disco', 'bms', 'cargad') and key not in t.lower() and not (key == 'bater' and 'batería' in t.lower()) and not (key == 'pantal' and re.search('display', t, re.I)) and not (key == 'contro' and re.search('controlador', t, re.I)): R.append(('B', 'title_no_type', f'type «{ptype}» not in title'))
    return R
def product(p, lang='es'):
    t, b, tags = p['title'], txt(p['body_html']), p['tags']; R = []
    if lang == 'es':
        for m in elec(t, b): R.append(('A', 'elec_title_body', m))
        for m in dimcheck(t, b): R.append(('A', 'dim_title_body', m))
        if re.search(r'candado|cadena|cable antirrobo', t, re.I):
            lt, lb = length_cm(t), length_cm(b)
            if lt and lb and not (lt & lb): R.append(('A', 'lock_length', f'title {sorted(lt)} cm, description {sorted(lb)} cm'))
        for k, u in (('V', 'V'), ('Ah', 'Ah'), ('A', 'A')):
            tv, bv = vals(t, u), vals(b, u)
            if tv and (bv - tv) and (tv & bv) and not any(lo <= float(x) <= hi for x in bv - tv for lo, hi in rng(b, u)) and re.search(r'motor|bater|bms|controlad|cargador', t, re.I): R.append(('B', 'elec_body_extra', f'{k}: title {sorted(tv)}, description also {sorted(bv - tv)}'))
        if re.search(r'candado|cadena|cable antirrobo', t, re.I):
            lt, lb = length_cm(t), length_cm(b)
            if lt and (lb - lt) and any(x >= 50 for x in lb - lt): R.append(('B', 'lock_length_extra', f'title {sorted(lt)} cm, description also {sorted(lb - lt)} cm'))
        if re.search(r'función descrita', b, re.I): R.append(('A', 'template_empty', 'función descrita'))
        if re.search(r'adherencia y la estabilidad', b, re.I) and not re.search(r'neum|rueda|llanta|patinete|scooter|cubierta|cámara|bici|casco|minimoto|moto', t, re.I) and 'tipo:neumaticos' not in tags: R.append(('A', 'template_other', t[:60]))
        for c, k, m in more(t, b, tags, p.get('product_type')): R.append((c, k, m))
        lab = [re.split(r'[:：]', x, 1)[0].strip().lower() for x in re.findall(r'<li[^>]*>(.*?)</li>', p['body_html'] or '', re.S) if re.search(r'[:：]', x[:40])]
        lab2 = [re.sub(r'<[^>]+>', '', x).strip().split(',')[0].split(':')[0].strip().lower() for x in re.findall(r'<li[^>]*>(.*?)</li>', p['body_html'] or '', re.S)]
        dl = {x for x in lab2 if lab2.count(x) > 1 and 2 < len(x) < 30}
        if dl: R.append(('A', 'bullets_dup', f'repeated bullets: {sorted(dl)[:3]}'))
        ELEC = r'controlad|pantalla|display|botoner|cable bus|bms|electr|acelerador|puerto|cargador|bater|motor|luces|intermit|claxon|sensor'
        if re.search(r'comunicación estable entre', b, re.I) and not re.search(ELEC + r'|hall', (p.get('product_type') or '') + ' ' + t, re.I): R.append(('A', 'template_phrase_type', 'electronics bullet «comunicación estable entre los componentes» on a non-electronic product'))
        if re.search(r'bicicleta', b, re.I) and not re.search(r'casco|chaleco|candado|\bluz|luces|cierre|antirrobo|bolsa|funda', t + ' ' + (p.get('product_type') or ''), re.I) and 'catalogo:ebike' not in tags and not re.search(r'bici|bike', t, re.I): R.append(('B', 'bike_word_scooter', 'description speaks about bicycles, product is not for e-bikes'))
        _ws = [w for w in re.findall(r'[a-záéíóúñü]{5,}', (p.get('product_type') or '').lower()) if w not in ('para', 'tipo')]
        if len(_ws) >= 2 and not any(w[:4] in (t + ' ' + b).lower() for w in _ws): R.append(('B', 'type_title_mismatch', f'type «{p.get("product_type")}» vs title «{t[:50]}»'))
        import es_cards as _ec, es_texto_otro as _eo
        for c_, k_, m_ in _eo.check(p): R.append((c_, k_, m_))
        for c_, k_, m_ in _ec.check(p): R.append((c_, k_, m_))
        import desc_vs_es as _dv
        for x in _dv.lis(p['body_html'] or ''):
            if _dv.TRUNC_LI.search(x): R.append(('A', 'truncated_li', x[:90])); break
        for m in helmet(t, b, tags): R.append(('A', 'helmet_data', m))
        if 'tipo:bicicletas' in tags and not (re.search(r'\d\s*W\b', b) and re.search(r'\d\s*(Ah|Wh)', b) and re.search(r'\d\s*km\b', b)): R.append(('B', 'bike_specs', 'no motor W / battery Ah-Wh / range km'))
        mv = vals(t, 'V')
        if mv and any(float(x) >= 48 for x in mv) and re.search(r'cargador|bater', t, re.I) and re.search(r'Compatib', b) and re.search(r'xiaomi|ninebot (?:es|max)|m365|mi 1s', b, re.I): R.append(('B', 'compat_voltage', f'{sorted(mv)} V with Xiaomi/Ninebot in compatibility'))
    for m in warranty(t + ' . ' + b): R.append(('A', 'warranty_term', m))
    return R
def run(snap, langs=LANGS):
    ES = json.load(open(f'{snap}/products-es.json')); out = collections.defaultdict(list)
    for p in ES:
        for c, k, m in product(p, 'es'): out['es'].append(dict(cls=c, kind=k, id=p['id'], handle=p['handle'], msg=m))
    for w, b in typos(ES).items():
        for p in ES:
            if re.search(r'\b' + re.escape(w) + r'\b', p['title'], re.I): out['es'].append(dict(cls='B', kind='typo_title', id=p['id'], handle=p['handle'], msg=f'«{w}» ~ «{b}»'))
    for l in langs:
        if l == 'es': continue
        f = f'{snap}/products-{l}.json'
        if not os.path.exists(f): continue
        for p in json.load(open(f)):
            for c, k, m in product(p, l): out[l].append(dict(cls=c, kind=k, id=p['id'], handle=p['handle'], msg=m))
    return out
def selftest():
    P = lambda t, b, tags=(): dict(title=t, body_html=b, tags=list(tags), id=1, handle='h')
    ks = lambda p, l='es': {x[1] for x in product(p, l)}
    assert 'elec_title_body' in ks(P('BMS 13S 48V DALY 20 A', '<p>Incluye BMS de 40 A</p>')) and not ks(P('BMS 48V 20 A', '<p>BMS de 48 V y 20 A</p>'))
    assert 'elec_title_body' in ks(P('Motor 48V', '<p>motor de 52 V</p>')) and not ks(P('Motor 48V', '<p>motor de 36-60 V</p>'))
    assert 'elec_title_body' in ks(P('Batería 36V 15Ah', '<p>17 Ah y 36 V</p>'))
    assert 'dim_title_body' in ks(P('Rueda maciza 8.5x2,5', '<p>medida 8.5x2</p>')) and not ks(P('Rueda 8.5x2,5', '<p>8,5x2,5</p>'))
    assert 'lock_length' in ks(P('Candado 1,1 m', '<p>largo 1,20 m</p>')) and not ks(P('Candado 105 cm', '<p>1,05 m</p>'))
    assert 'elec_body_extra' in ks(P('Motor 48v', '<p>motor de 52V. Incluye motor 48V</p>')) and 'lock_length_extra' in ks(P('Candado -105cm', '<p>1,20 metros; 105 cm</p>'))
    assert 'warranty_term' in ks(P('x', '<p>garantía 6 meses</p>')) and 'warranty_term' in ks(P('x', '<p>гарантия 6 месяцев</p>'), 'ru') and 'warranty_term' in ks(P('x', '<p>2 years warranty</p>'), 'en')
    assert not ks(P('x', '<p>garantía de 3 años</p>')) and not ks(P('x', '<p>Garantie 3 Jahre</p>'), 'de') and not ks(P('x', '<p>3-year warranty</p>'), 'en') and not ks(P('x', '<p>гарантия 36 месяцев</p>'), 'ru')
    assert 'template_empty' in ks(P('x', '<p>Este recambio ha sido diseñado para cumplir la función descrita.</p>'))
    assert 'template_other' in ks(P('Cargador 36V', '<p>Mejora la adherencia y la estabilidad</p>')) and not ks(P('Neumático 10', '<p>Mejora la adherencia y la estabilidad</p>'))
    assert 'helmet_data' in ks(P('Casco X', '<p>bonito</p>', ['sub:cascos'])) and not ks(P('Casco X', '<p>Norma EN 1078, talla 54-58 cm</p>', ['sub:cascos']))
    assert 'bike_specs' in ks(P('Bici', '<p>bonita</p>', ['tipo:bicicletas'])) and 'compat_voltage' in ks(P('Cargador 48V', '<p>Compatible con Xiaomi M365</p>'))
    assert not typos([dict(title='Original ' * 1)] * 14 + [dict(title='Originals x')])
    assert 'tyre_size_title_body' not in ks(P('Neumático 10x2,125-6,5', '<p>medida 10x2,125-6,5; a diferencia de la de 10x2,125-6 que lleva otro modelo.</p>')) and 'tyre_size_title_body' in ks(P('Rueda 10x2,5-6,5/B44', '<p>10x2,5-6,1/B44 y 10x2,5-6,5/B44</p>')) and not ks(P('Cargador conector DC 5,5x2,5mm', '<p>conector 5,5x2,5 o 5,5x2,1</p>'))
    assert 'tyre_size_title_body' in ks(P('Neumático 10x2,125-6,5', '<p>medida 10x2,125-6</p>')) and not ks(P('Neumático 10x2,125-6,5', '<p>10x2,125-6,5</p>')) and not ks(P('Neumático 10x2,5', '<p>10x2,5-6,5</p>'))
    assert 'etrto_title' in ks(P('Neumático 29x2,35 - 57-222', '<p>x</p>')) and 'etrto_title' not in ks(P('Neumático 29x2,35 - 57-622', '<p>x</p>'))
    assert 'series_voltage' in ks(P('Batería 48V 13Ah', '<p>pack 10S6P</p>')) and 'series_voltage' not in ks(P('Batería 36V 13Ah', '<p>pack 10S6P</p>')) and 'series_voltage' not in ks(P('BMS 13S 48V', '<p>x</p>'))
    assert 'cam_video' not in ks(P('Cámara de aire 10x2', '<p>Excelente resistencia, diseñada para ofrecer una excelente durabilidad.</p>'))
    assert 'cam_video' in ks(P('Cámara de rueda 10x2', '<p>Cámara con resolución 1080p</p>')) and 'cam_video' not in ks(P('Cámara 10x2', '<p>Cámara de aire con válvula</p>'))
    assert 'color_title_incluye' in ks(P('Casco verde', '<p>Incluye: 1x casco beis negro</p>')) and 'color_title_incluye' not in ks(P('Casco verde', '<p>Incluye: 1x casco verde</p>'))
    assert 'typo_glue' in ks(P('Piña paraEcoxtrem', '<p>x</p>')) and 'hyphen_minus' in ks(P('Sirena -70dB', '<p>x</p>')) and 'brand_cut' in ks(P('x', '<p>Fabricadas a medida por reforzada</p>'))
    assert 'junk_qmark' in ks(P('x', '<p>Incluye 1x A?B</p>')) and 'title_no_type' in ks(dict(P('48V 21A 500W', '<p>x</p>'), product_type='Controladora'))
    assert 'code_title_body' in ks(P('Casco CP06 Sport', '<p>Casco CP07 Sport muy bueno</p>')) and 'code_title_body' not in ks(P('Casco CP06 Sport', '<p>Casco CP06 Sport muy bueno</p>'))
    assert 'bullets_dup' in ks(P('Funda', '<ul><li>Flexible: a</li><li>Flexible: b</li></ul>')) and 'bullets_dup' not in ks(P('Funda', '<ul><li>Flexible: a</li><li>Seguro: b</li></ul>'))
    assert 'template_phrase_type' in ks(dict(P('Funda de tela', '<p>Confiable: asegura una comunicación estable entre los componentes electrónicos</p>'), product_type='Cubre cable')) and 'template_phrase_type' not in ks(dict(P('Controladora 48V', '<p>comunicación estable entre los componentes</p>'), product_type='Controladora'))
    assert 'bike_word_scooter' in ks(P('Intermitente Xiaomi', '<p>Ideal para bicicletas</p>', ['catalogo:patinete'])) and 'bike_word_scooter' not in ks(P('Intermitente Xiaomi', '<p>Ideal para bicicletas</p>', ['catalogo:ebike']))
    assert 'truncated_li' in ks(P('Motor', '<ul><li>Incluye: 1x Motor para &amp;amp; 1x Caja</li></ul>')) and 'truncated_li' not in ks(P('Motor', '<ul><li>Incluye: 1x Motor para Ecoxtrem &amp;amp; 1x Caja</li></ul>'))
    assert typos([dict(title='Original ' * 1)] * 14 + [dict(title='Oirginal x')]) .get('oirginal') == 'original'
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__':
    a = sys.argv[1:]
    if '--selftest' in a: selftest(); sys.exit(0)
    langs = LANGS
    if '--langs' in a: i = a.index('--langs'); langs = a[i + 1].split(','); del a[i:i + 2]
    r = run(a[0], langs)
    if len(a) > 1: json.dump(r, open(a[1], 'w'), ensure_ascii=False)
    tot = collections.Counter()
    for l, v in r.items(): c = collections.Counter(f"{x['cls']}:{x['kind']}" for x in v); tot.update(c); print(l, sum(c.values()), dict(c))
    nA = sum(v for k, v in tot.items() if k.startswith('A:')); print('TOTAL A=%d B=%d' % (nA, sum(tot.values()) - nA), dict(tot)); sys.exit(1 if nA else 0)

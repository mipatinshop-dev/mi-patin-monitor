"""cat_rules.py (25.12): rules for error classes the proofreaders kept finding that check_all did not see.
check(l, e, p) -> list of (cls, kind, field, msg); called from desc_vs_es.product(). Selftest: python3 -I cat_rules.py --selftest
Kinds: tyre_dash, compat_otros_lost, waterproof_raw, el_semicolon, label_fija, label_form_ru, de_marke_compuesto, en_tire, cifras_coma_pegadas,
       term_bad, model_case, marca_smg, trato_informal."""
import re, os, json, sys
HERE = os.path.dirname(os.path.abspath(__file__))
tag = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', (h or '').replace('&amp;', '&'))).strip()
LI = re.compile(r'<li[^>]*>(.*?)</li>', re.S)
lis = lambda h: [tag(x) for x in LI.findall(h or '')]
try: TERMS = json.load(open(os.path.join(HERE, 'terms_bad.json')))   # {lang: {wrong word: right word}}  mined from proofreader pairs, whole word
except Exception: TERMS = {}

# ---- 1. tyre size: the hyphen of «9,5x2,5-6,1» must survive
SIZE = re.compile(r'(?<![\w.,])(\d+(?:[.,]\d+)?)\s?[x×]\s?(\d+(?:[.,]\d+)?)\s?[-–]\s?(\d+(?:[.,]\d+)?)(?![\d])')
def _n(x): return x.replace(',', '.')
def tyre_dash(et, bt):
    out = []
    for m in SIZE.finditer(et):
        a, b, c = map(_n, m.groups())
        has_dash = any(_n(t.group(1)) == a and _n(t.group(2)) == b and _n(t.group(3)) == c for t in SIZE.finditer(bt))
        gap = re.search(r'(?<![\w.,])' + re.escape(a).replace(r'\.', '[.,]') + r'\s?[x×]\s?' + re.escape(b).replace(r'\.', '[.,]') + r'\s+' + re.escape(c).replace(r'\.', '[.,]') + r'(?![\d])', bt)
        if gap and not has_dash: out.append(m.group(0))
    return out[:2]


# ---- 1b. article codes / ETRTO / other hyphenated tokens: «CT002-C», «54-305», «70/65-6,5» must keep their hyphen
HYPH = re.compile(r'(?<![\w.,/-])((?:\d+(?:[.,]\d+)?(?:[x×/]\d+(?:[.,]\d+)?)*)|(?:[A-Za-z]+\d+[A-Za-z]*))-(\d+(?:[.,]\d+)?|[A-Za-z]{1,2})(?![\w-])')
def dash_lost(et, bt):
    out = []
    for m in HYPH.finditer(et):
        a, b = m.groups()
        if not re.search(r'\d', a) or len(a) + len(b) < 4 or re.fullmatch(r'\d{1,2}', a) and re.fullmatch(r'\d{1,3}', b) and False: continue
        ra, rb = re.escape(a).replace(r'\.', '[.,]'), re.escape(b).replace(r'\.', '[.,]')
        if re.search(r'(?<![\w.,/-])' + ra + r'-' + rb + r'(?![\w-])', bt, re.I): continue
        if re.search(r'(?<![\w.,/-])' + ra + r'\s' + rb + r'(?![\w-])', bt, re.I): out.append(m.group(0))
    return out[:2]

# ---- 1c. multi-word model names keep ES capitals («Crossover Dual Max 2», not «Crossover dual max 2»)
PHRASE = re.compile(r'(?<![\w])(?=((?:[A-Z][A-Za-z0-9]+ ){1,3}[A-Z0-9][A-Za-z0-9]*)(?![\w]))')
def phrase_case(et, bt):
    for m in PHRASE.finditer(et):
        ph = m.group(1)
        if ph.isupper() or len(ph) < 8 or len(ph.split()) < 3 or re.search(r'[.!?:;]\s$', et[max(0, m.start() - 2):m.start()]): continue
        if re.search(re.escape(ph), bt): continue
        found = re.search(re.escape(ph), bt, re.I)
        if found and found.group(0).split()[1:] != ph.split()[1:]: return f'«{found.group(0)}» vs ES «{ph}»'   # only words after the first: a lower-cased first word is a common noun («display»)
    return None

# ---- 2. «entre otros» in the ES compatibility list must not vanish
ES_OTROS = re.compile(r'(?i)\b(entre otros|y otros(?: modelos| patinetes)?|y m[aá]s modelos|etc\.)(?=\W|$)')
OTROS = {'en': r'other|more|etc|among|including|e\.g', 'de': r'andere|weitere|u\. ?a\.|usw|etc|unter anderem|uvm|und mehr', 'fr': r'autres|etc|notamment|parmi', 'it': r'altri|altre|ecc|tra cui|fra cui|e altro', 'pt': r'outros|outras|etc|entre|incluindo', 'nl': r'andere|onder meer|o\.a\.|enz|etc|en meer', 'pl': r'inn|itp|m\.in|między innymi|i więcej|itd', 'el': r'άλλ|κ\.λπ|μεταξύ|και πολλ', 'hr': r'drug|ostal|itd|između ostalog|među ostalima|i više|i druge', 'bg': r'друг|др\.|и т\.н|наред с|сред', 'cs': r'další|jiné|jiných|atd|mimo jiné|aj\.|a více|mj\.', 'hu': r'más|további|egyéb|stb|többek|és még|illetve', 'ro': r'alte|altele|etc|printre|și altele|inclusiv', 'sv': r'andra|bland annat|m\.fl|etc|osv|bl\.a|med flera', 'ru': r'друг|и т\.д|и т\.п|прочи|среди|в том числе|и ещё|и др\.', 'uk': r'інш|та ін|серед|тощо|і т\.д|і т\.п|зокрема|та інші', 'nb': r'andre|blant annet|osv|bl\.a|m\.fl|etc|med flere', 'tr': r'diğer|ve benzeri|vb\.|vs\.|dahil|ve daha|arasında|başka', 'ar': r'غيرها|أخرى|اخرى|وغير|بين|من بينها|وأكثر|إلخ|وسواها|آخر'}
def compat_otros(l, et_body, bt_body):
    if l not in OTROS: return False
    for li in lis(et_body):
        if re.match(r'(?i)compatible', li) and ES_OTROS.search(li):
            i = next((k for k, x in enumerate(lis(et_body)) if x == li), 0); tl = lis(bt_body)
            if len(tl) == len(lis(et_body)):
                return not re.search(OTROS[l], tl[i], re.I)
    return False

# ---- 3. waterproof left raw
def waterproof_raw(l, es, bt):
    return l != 'en' and re.search(r'(?i)(?:conector\w*|connettore|conetor|connecteur|stecker\w*|steker\w*|connector|kontakt\w*|csatlakoz\w*|złącz\w*|konektor\w*|konnektör\w*|разъ[её]м\w*|роз.ем\w*|конектор\w*|съединител\w*|σύνδεσμος|βύσμα\w*|موصل|وصلة|stik\w*|kontakten|kontakt)\s(?<![\w-])waterproof(?![\w)-])', bt) is not None

# ---- 4. Greek «;» is a question mark: a list separator must be «·»
def el_semicolon(bt):
    return re.search(r'(?<=[A-Za-z0-9)])\s?;\s?(?=[A-Za-z0-9])|(?<=[A-Za-z0-9)]);(?=\s|$)', bt) is not None

# ---- 5. fixed bullet labels = the majority translation of that ES label in the catalogue
LAB = lambda t: (re.match(r'^([^:<>\d.]{3,45}):', t) or [None, None])[1]
def label_form_ru(l, bb):
    if l not in ('ru', 'uk'): return None
    ls = [LAB(x) for x in lis(bb)[:4]]; ls = [x for x in ls if x and ' ' not in x]
    noun = [x for x in ls if re.search(r'(ость|ість|ность)$', x) and x.lower() not in ('совместимость', 'сумісність')]; adv = [x for x in ls if re.search(r'о$', x)]
    return f'{noun} next to {adv}' if noun and adv else None

# ---- 6. German brand+Geräte compound needs the hyphen
DE_COMP = re.compile(r'\b((?:Xiaomi|Ninebot|Segway|Kukirin|KuKirin|Kugoo|Dualtron|Cecotec|SmartGyro|NIU|Niu)(?: (?:Mi ?\d\w*|M365|Pro|Max|Essential|1S))*) (Ger(?:ä|ae)te(?:n)?)\b')
def de_comp(bt): m = DE_COMP.search(bt); return m.group(0) if m else None

# ---- 7. en: one spelling
def en_tire(l, bt): return l == 'en' and re.search(r'(?i)\btires?\b', bt) is not None

# ---- 8. decimals glued with a comma list: «2,5, 6,5» where ES says «2.5 y 6.5»
def cifras_coma(l, et, bt):
    if l in ('en', 'ar'): return None
    for m in re.finditer(r'(?<![\d.,])(\d+[.,]\d+) y (\d+[.,]\d+)(?![\d])', et):
        a, b = m.groups()
        if re.search(r'(?<![\d.,])' + re.escape(a.replace('.', ',')) + r', ' + re.escape(b.replace('.', ',')) + r'(?![\d])', bt) or re.search(r'(?<![\d.,])' + re.escape(a) + r', ' + re.escape(b) + r'(?![\d])', bt): return m.group(0)
    return None

# ---- 10. brand/model spelling = ES (case)
TOK = re.compile(r'(?<![\w])([A-Za-z]*[A-Z][A-Za-z]*[A-Z0-9][A-Za-z0-9]*|[A-Z][a-z]+[A-Z][A-Za-z0-9]*|[A-Za-z]+\d[A-Za-z0-9]*)(?![\w])')
def model_case(es_all, bt_all):
    ef = {}
    for t in TOK.findall(es_all):
        if len(t) >= 4: ef.setdefault(t.lower(), set()).add(t)
    ef = {k: v for k, v in ef.items() if not any(f.isupper() for f in v) and any(re.search(r'[a-z][A-Z]|[A-Z][A-Z][a-z]|[A-Za-z]\d', f) for f in v)}
    for t in re.findall(r'(?<![\w])[A-Za-z][A-Za-z0-9]{3,}(?![\w])', bt_all):
        k = t.lower()
        if len(t) >= 4 and k in ef and t not in ef[k]: return f'«{t}» vs ES «{sorted(ef[k])[0]}»'
    return None

# ---- 11. smartGyro (not SMG) when the ES title says smartGyro
def marca_smg(et, bt_all): return bool(re.search(r'(?i)smartgyro', et)) and re.search(r'\bSMG\b', bt_all) is not None

# ---- 12. informal address in languages where the shop uses the formal form (hu, ro): word lists mined from proofreader pairs
INFORMAL = {'hu': r'\b(?:ellenőrizd|cseréld|igazítsd|közlekedhess|alkalmazkodj|tárcsád|féktárcsád|rollered|rolleredé|modelled|modelledet|motorod|típusodat|készülékednek)\b',
            'ro': r'(?:^|(?<=[.:!?] ))[Vv]erifică(?:-ți)?(?= (?:dacă|modelul|dimensiunea|compatibilitatea|că|înainte|cu|tipul|mărimea))|\bverifică-ți\b|\btale\b|\bscooterului tău\b'}
def trato(l, html_):
    if l not in INFORMAL: return None
    for frag in re.split(r'<[^>]+>', (html_ or '').replace('&amp;', '&')):
        m = re.search(INFORMAL[l], frag.strip())
        if m: return m.group(0)
    return None

# ---- 13. mined wrong terms (whole word, per language)
def terms(l, bt_all):
    out = []
    for w, r in (TERMS.get(l) or {}).items():
        if re.search(r'(?<![\w-])' + re.escape(w) + r'(?![\w-])', bt_all): out.append(f'«{w}» → «{r}»')
    return out[:3]

def check(l, e, p):
    R = []
    if l == 'es': return R
    et, bt = e.get('title') or '', p.get('title') or ''; eb, bb = e.get('body_html') or '', p.get('body_html') or ''
    etx, btx = tag(eb), tag(bb); ea, ba = et + ' ' + etx, bt + ' ' + btx
    x = tyre_dash(ea, ba)
    if x: R.append(('A', 'tyre_dash', 'body', f'hyphen of the size lost: {x}'))
    x = dash_lost(ea, ba)
    if x: R.append(('A', 'dash_lost', 'body', f'hyphen of the code/size lost: {x}'))
    m = phrase_case(ea, ba)
    if m: R.append(('A', 'phrase_case', 'body', m))
    if compat_otros(l, eb, bb): R.append(('A', 'compat_otros_lost', 'body', 'ES «entre otros / y otros» missing in the translated compatibility list'))
    if waterproof_raw(l, ea, ba): R.append(('A', 'waterproof_raw', 'body', 'waterproof left untranslated'))
    if l == 'el' and el_semicolon(ba): R.append(('A', 'el_semicolon', 'body', '«;» between model names (a question mark in Greek): use «·»'))
    m = label_form_ru(l, bb)
    if m: R.append(('A', 'label_form_ru', 'body', m))
    if l == 'de' and de_comp(ba): R.append(('A', 'de_marke_compuesto', 'body', f'{de_comp(ba)} → hyphen compound'))
    if en_tire(l, ba): R.append(('A', 'en_tire', 'body', 'tire (the catalogue says tyre)'))
    m = cifras_coma(l, etx, btx)
    if m: R.append(('A', 'cifras_coma_pegadas', 'body', f'numbers run together like a decimal: {m}'))
    m = model_case(ea, ba)
    if m: R.append(('A', 'model_case', 'body', m))
    if marca_smg(et, ba): R.append(('A', 'marca_smg', 'body', 'SMG instead of smartGyro'))
    m = trato(l, '<p>' + bt + '</p>' + bb)
    if m: R.append(('A', 'trato_informal', 'body', f'informal form «{m}»'))
    for m in terms(l, ba): R.append(('A', 'term_bad', 'body', m))
    return R

def selftest():
    P = lambda t, b: dict(title=t, body_html=b)
    k = lambda l, e, p: {x[1] for x in check(l, e, p)}
    e = P('Neumático 9,5x2,5-6,1', '<ul><li>Seguro: ok</li><li>Compatible: Kukirin G4 (2025), Ninebot F25E II, entre otros.</li><li>Incluye: 1x Neumático &amp; 1x Caja</li></ul>')
    ok = P('Tyre 9.5x2.5-6.1', '<ul><li>Safe: ok</li><li>Compatible: Kukirin G4 (2025), Ninebot F25E II, among others.</li><li>Includes: 1x Tyre &amp; 1x Box</li></ul>')
    assert not k('en', e, ok), k('en', e, ok)
    assert 'tyre_dash' in k('en', e, dict(ok, title='Tyre 9.5x2.5 6.1')) and 'tyre_dash' in k('de', e, P('Reifen 9,5x2,5 6,1', ok['body_html'])) and 'tyre_dash' not in k('de', e, P('Reifen 9,5x2,5-6,1', ok['body_html']))
    assert 'compat_otros_lost' in k('en', e, dict(ok, body_html=ok['body_html'].replace(', among others', ''))) and 'compat_otros_lost' not in k('de', e, dict(ok, body_html=ok['body_html'].replace('among others', 'unter anderem')))
    assert 'dash_lost' in k('en', P('x', '<ul><li>Incluye: 1x Rueda 70/65-6,5 &amp; 1x Soporte CT002-C</li></ul>'), P('x', '<ul><li>Includes: 1x Wheel 70/65 6,5 &amp; 1x Bracket CT002-C</li></ul>')) and 'dash_lost' not in k('en', P('x', '<ul><li>Incluye: 1x Rueda 70/65-6,5 &amp; 1x Soporte CT002-C</li></ul>'), P('x', '<ul><li>Includes: 1x Wheel 70/65-6,5 &amp; 1x Bracket CT002-C</li></ul>'))
    assert 'dash_lost' in k('de', P('x', '<p>Tubo 54-305 y soporte CT002-C</p>'), P('x', '<p>Schlauch 54 305 und Halter CT002 C</p>')) and 'dash_lost' not in k('de', P('x', '<p>Autonomía 30-40 km</p>'), P('x', '<p>Reichweite 30 bis 40 km</p>'))
    assert 'phrase_case' in k('en', P('Cargador Crossover Dual Max 2', '<p>x</p>'), P('Charger Crossover dual max 2', '<p>x</p>')) and 'phrase_case' not in k('en', P('Cargador Crossover Dual Max 2', '<p>x</p>'), P('Charger Crossover Dual Max 2', '<p>x</p>'))
    ew = P('Conector', '<p>Conector waterproof de 4 pines</p>')
    assert 'waterproof_raw' in k('it', ew, P('Connettore', '<p>connettore waterproof a 4 pin</p>')) and 'waterproof_raw' not in k('it', ew, P('Connettore', '<p>connettore impermeabile a 4 pin</p>'))
    assert 'el_semicolon' in k('el', e, P('x', '<p>Mi 5 Max; Dualtron</p>')) and 'el_semicolon' not in k('el', e, P('x', '<p>Mi 5 Max· Dualtron. Είναι αυτό; Ναι</p>'))
    assert 'de_marke_compuesto' in k('de', e, P('x', '<p>für Xiaomi Mi5 Geräten</p>')) and 'de_marke_compuesto' not in k('de', e, P('x', '<p>für Xiaomi-Geräte und Mi5-Geräten</p>'))
    assert 'en_tire' in k('en', e, P('Tire', '<p>x</p>')) and 'en_tire' not in k('en', e, ok)
    eh = P('Neumático', '<p>La anchura es 2.5 y 6.5 pulgadas</p>')
    assert 'cifras_coma_pegadas' in k('hu', eh, P('Gumi', '<p>szélessége 2,5, 6,5 hüvelyk</p>')) and 'cifras_coma_pegadas' not in k('hu', eh, P('Gumi', '<p>szélessége 2,5 és 6,5 hüvelyk</p>'))
    em = P('Rueda ZCougar 2022', '<p>x</p>')
    assert 'model_case' in k('en', em, P('Wheel Zcougar 2022', '<p>x</p>')) and 'model_case' not in k('en', em, P('Wheel ZCougar 2022', '<p>x</p>')) and 'model_case' not in k('en', P('Roktar ROKTAR', '<p>x</p>'), P('Roktar Roktar', '<p>x</p>'))
    es_ = P('Display smartGyro RAPTOR', '<p>x</p>')
    assert 'marca_smg' in k('ar', es_, P('SMG RAPTOR', '<p>x</p>')) and 'marca_smg' not in k('ar', es_, P('smartGyro RAPTOR', '<p>x</p>'))
    assert 'trato_informal' in k('hu', e, P('x', '<p>ellenőrizd, hogy a tárcsád</p>')) and 'trato_informal' not in k('hu', e, P('x', '<p>ellenőrizze, hogy a tárcsája</p>'))
    assert 'trato_informal' in k('ro', e, P('x', '<p>Verifică modelul înainte.</p>')) and 'trato_informal' not in k('ro', e, P('x', '<p>Verificați modelul. Sistemul verifică starea.</p>'))
    assert label_form_ru('ru', '<ul><li>Безопасно: a</li><li>Эффективность: b</li></ul>') and not label_form_ru('ru', '<ul><li>Безопасно: a</li><li>Эффективно: b</li></ul>')
    TERMS.setdefault('nb', {})['Trygt:'] = 'Sikkert:'
    assert 'term_bad' in k('nb', e, P('x', '<ul><li>Trygt: a</li></ul>')) and 'term_bad' not in k('nb', e, P('x', '<ul><li>Sikkert: a</li></ul>'))
    TERMS.setdefault('nl', {})['stuuranslag'] = 'stuuraanslag'
    assert 'term_bad' in k('nl', e, P('x', '<p>stuuranslag defect</p>')) and 'term_bad' not in k('nl', e, P('x', '<p>stuuraanslag defect</p>'))
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest()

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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works also under python3 -I
LANGS = "en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
FR = {'en': ('front', 'rear|back'), 'pt': ('diant|frontal|frente', 'tras'), 'fr': ('avant', 'arrière'), 'de': ('vorder|vorne|front', 'hinter|hinten|heck|rück'), 'it': ('anterior|davanti', 'posterior|dietro'), 'nl': ('voor', 'achter'), 'el': ('μπροστ|εμπρός|εμπρόσ|πρόσθι', 'πίσω|οπίσθ'), 'hr': ('prednj', 'stražnj'), 'bg': ('предн', 'задн|заден'), 'pl': ('przed|przód', 'tyln|tył'), 'cs': ('předn', 'zadn'), 'hu': ('első|elülső|elöl', 'hátsó|hátul'), 'ro': ('față|faţă|frontal|fata', 'spate|posterior'), 'sv': ('fram|front', 'bak'), 'ru': ('передн', 'задн'), 'uk': ('передн', 'задн'), 'nb': (r'foran|fremre|front|\bfor(?:hjul|gaffel|dekk|brems|lys|skjerm|lykt)|\bforreste', r'\bbak\b|\bbakre|\bbak(?:hjul|gaffel|lys|brems|dekk|skjerm|lykt|motor\w*)'), 'tr': (r'\bön', 'arka'), 'ar': ('أمام|امام|أمامي', 'خلف|خلفي')}
LR = {'en': ('left', 'right'), 'pt': ('esquerd', 'direit'), 'fr': ('gauche', 'droit'), 'de': ('link', 'recht'), 'it': ('sinistr', 'destr'), 'nl': ('link', 'recht'), 'el': ('αριστερ', 'δεξι'), 'hr': ('lijev', 'desn'), 'bg': ('ляв|лев', 'десен|дясн|десн'), 'pl': ('lew', 'praw'), 'cs': ('lev', 'prav'), 'hu': (r'\bbal', 'jobb'), 'ro': ('stâng|stang', 'drept|dreapt'), 'sv': ('vänster', 'höger'), 'ru': ('лев', 'прав'), 'uk': ('лів', 'прав'), 'nb': ('venstre', 'høyre'), 'tr': (r'\bsol', r'\bsağ'), 'ar': ('يسار|أيسر|يسرى|اليسار', 'يمين|أيمن|يمنى|اليمين')}
SCRIPT = {'ru': r'[а-яё]', 'uk': r'[а-яіїєґ]', 'bg': r'[а-я]', 'el': r'[α-ωά-ώ]', 'ar': r'[\u0600-\u06ff]'}
# unit aliases (canonical -> regex alternatives, longest first)
U = {'wh': r'Wh|Втг|Вт ?г\b|Вт·?год|Вт\*год|Вт ?· ?год|Вт·?ч|Вт\*ч|واط ?ساعة|واط/ساعة', 'w': r'W|Вт|واط|وات|watt?s?|βατ', 'ah': r'Ah|A ?في ?الساعة|А ?в ?час|А·?год|Агод|А\*год|أمبير في الساعة|А·?ч|А\*ч|Ач|А⋅ч|أمبير ?ساعة|أمبير/ساعة|Αh', 'v': r'V|В|فولت|فلت|volt|βολτ', 'mm': r'mm|мм|مم|ملم|ملّم|χιλ\.?', 'cm': r'cm|см|سم|εκ\.?', 'kmh': r'km ?/ ?(?:saat|س)|km ?/ ?(?:h|sa|s|ó|godz|hod|tim|t|ora|ore|u|uur)\b|км ?/ ?час|χλμ ?/ ?ώρα|km ?/ ?h|km/u|км ?/ ?ч|км ?/ ?год|كم ?/ ?س|χλμ ?/ ?ώ|kph|km h-1|km ?/ ?ساعة|كم ?/ ?ساعة|كم/س', 'km': r'km|км|كم|χλμ\.?', 'kg': r'kg|кг|كغ|كجم|كلغ|χλγ\.?|κιλά', 'in': r'"|″|”|inch(?:es)?|zoll|pouces?|pollici|polegadas?|cali|palců|hüvelyk|inç|дюйм\w*|цол\w*|ιντσ\w*|بوصة|tum|tommer?|inci|inčа?|inča|colii|inches|coli|\u2033'}
UNITS = '|'.join(f'(?P<{k}>{v})' for k, v in U.items())
PAIR = re.compile(r'(?:(?<![\d.,A-Za-z])|(?<=[xX×]))(\d+(?:[.,]\d+)?)\s*-?\s*(?:' + UNITS + r')(?![A-Za-zÀ-ɏА-Яа-яёЁ\u0620-\u064a])', re.I)
ARD = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
def norm_num(s):
    s = s.translate(ARD)
    if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', s): s = re.sub(r'[.,]', '', s)
    s = s.replace(',', '.')
    if '.' in s: s = s.rstrip('0').rstrip('.')
    return s
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def numset(t):
    t = re.sub(r'(?<=\d),(?=\dS\b)', ' ', t)   # «M365,1S» = list, not 365.1
    t = re.sub(r'(?<=\d)[\u00a0\u202f](?=\d{3}\b)', '', t.translate(ARD))
    return collections.Counter(norm_num(x) for x in re.findall(r'(?<![A-Za-z]0)(?<![A-Za-z]00)\d+(?:[.,]\d+)*', re.sub(r'(?<=[A-Za-z])0\d+', ' ', t)))
_GP = False
_PRE = r'para|for|pour|für|fuer|per|voor|dla|pentru|för|til|για|для|de|con|with|avec|mit|met|y|and|et|und'
TRUNC_LI = re.compile(r'(?i)\b(?:' + _PRE + r')\s*(?:&amp;amp;|&amp;|&)\s+\d*x?\s|(?:\b(?:' + _PRE + r')|[,&;:])\s*$|(?:&amp;amp;|&amp;)\s*$')
_ATT = set()
GEAR = re.compile(r'(?i)cas{1,2}ett?e|kassette|cassetta|kazet|касс|casete|pi[ñn]on|palanca de cambio|cambio|desviador|velocidades|speed|fach|vitesses|marce|biegów|rychlost|växl|ritm|szintű|transmisi')
def unit_near(n, k, t):
    """number n is in the text and a unit of kind k follows within 14 chars (ranges «500–800 W», «от 500 до 800 W»)."""
    t = t.translate(ARD)
    return bool(re.search(r'(?<![\d.,A-Za-z])' + re.escape(n).replace('\\.', '[.,]') + r'(?![\d])(?:\s*(?:[–\-—/]|до|bis|to|à|až|do|έως|حتى|إلى)\s*\d+(?:[.,]\d+)?)?\D{0,14}?(?:' + U[k] + r')(?![A-Za-zА-Яа-я])', t, re.I)) if k in U else False
def pairs(t):
    t = re.sub(r'(?<=\d)[\u00a0\u202f](?=\d{3}\b)', '', t.translate(ARD)); out = set()
    for m in PAIR.finditer(t):
        k = m.lastgroup
        n = norm_num(m.group(1)); lim = {'v': 200, 'w': 20000, 'ah': 200, 'wh': 20000}.get(k, 10**9)
        if float(n) <= lim and not (k == 'v' and re.search(r'(?i)\d\s*v\b(?!olt)', m.group(0)) and _GP): out.add((n, k))
    return out
_LAB = lambda t: bool(re.match(r'^[^:<>\d.]{3,25}:\s', t))
_LAB45 = lambda t: bool(re.match(r'^[^:<>\d.]{3,45}:', t))   # a label in the first 45 chars: ES labels may be longer than the translated ones
def bullet_stale(a, b):
    """old bullet of a previous product version: the translated li (not one of the last two) has a «Label: » where the ES li at the same index has none."""
    return [('A', 'li_stale', 'body', f'bullet {k+1}: {y[:60]}') for k, (x, y) in enumerate(zip(a, b)) if k < len(a) - 2 and _LAB(y) and not _LAB45(x) and ':' not in x[:45]][:1]
_MT = lambda t: collections.Counter(w.lower() for w in re.findall(r'(?<![A-Za-z0-9])(?:[A-Z][A-Za-z0-9]{2,}|[A-Za-z]*\d[A-Za-z0-9]*)', t.replace('&amp;', '')))
def compat_extra(a, b):
    """«Compatible» bullet: a model token appears more often in the translation than in the ES list (models added from a stale list)."""
    out = []
    for x, y in zip(a, b):
        if not re.match(r'(?i)compatible', x): continue
        ex, ty = _MT(x), _MT(y)
        more = sorted(t for t in ty if ty[t] > ex[t] and ex[t] >= 1 and len(t) >= 3)
        if more: out.append(('A', 'compat_models_extra', 'body', f'models added vs ES: {more[:6]} | {y[:60]}')); break
    return out
def lis_p(h): return [txt(x) for x in re.findall(r'<p[^>]*>(.*?)</p>', h or '', re.S)]
def lis(h): return [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', h or '', re.S)]
BRANDS = 'xiaomi ninebot segway kaabo kugoo vsett dualtron cecotec smartgyro navee niu zero inokim minimotors kukirin ewheel pure apollo wispeed nami eu es mi mijia lidl ducati fiido'.split()
MODS = 'pro max plus lite mini essential sport advance advanced gen2 gen3'.split()
ALIAS = {'smg': 'smartgyro', 'mi': 'mi'}
def mtoks(title):
    out = set()
    title = re.sub(r'(?i)\b(mi|m|es|f|g|x|t)\s+(\d)', r'\1\2', title)
    title = re.sub(r'(?i)\b([a-z]+\d+[a-z]?)(pro|max|plus|lite|mini)\b', r'\1 \2', title)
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
    eL = bool(re.search(r'izquierd', el) or re.search(r'(?<![\w])L(?![\w])', es)); eR = bool(re.search(r'derech', el) or re.search(r'(?<![\w])R(?![\w])', es))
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
    _att = _ATT   # numbers written with a unit stay checked
    if l == 'ar' and strict: ka -= ({str(i) for i in range(13)} - _att); kb -= ({str(i) for i in range(13)} - _att)   # Arabic writes small counts of the title as words («قطعتان»)
    if not strict: ka -= ({str(i) for i in range(13)} - _att); kb -= ({str(i) for i in range(13)} - _att)   # counts up to 12 in prose may be written as words («siete velocidades», «tres hilos»); sizes/units are checked as pairs
    if l == 'ar': ka -= ({str(i) for i in range(13)} - _att); kb -= ({str(i) for i in range(13)} - _att)   # Arabic writes counts up to 12 as words («أربعة»)
    return sorted(ka - kb), sorted(kb - ka)

BR2 = 'xiaomi ninebot segway kaabo kugoo vsett dualtron cecotec smartgyro navee niu inokim minimotors kukirin zwheel ecoxtrem wispeed bafang urho zyclon ewheel'.split()
FOREIGN = re.compile(r'forklift|gabelstapler|chariot[s]? [ée]l[ée]vateur|carrell[oi] elevator|vilič|вилоч|навантажувач|wózk\w* widłow|targonc|stivuitor|motorcycle|motorrad|motocicl|motorfiets|мотоцикл|motocykl|motorcykel|motosiklet|دراج[ةه] نار|μοτοσικλ|industrial|industri[ae]l|промышлен|промисл|průmysl|\bipari|industrie|endüstri|صناعي|βιομηχαν', re.I)
CABLE = re.compile(r'cable|kabel(?!los)|câble|cavo|(?<![a-z])kabl(?!osuz)|кабел|καλώδ|كابل|kábel|cablu|kaapel|kabelio|çablu|kablo(?!suz)|\bwire(?!less)', re.I)
VEH_ES = re.compile(r'patín|patin\b|patinet[ae]|scooter|monopat|vehículo|\bmoto\b', re.I)
VEH_X = re.compile(r'scooter|patinet|trottinet|monopattin|elektrische step|hulajnog|koloběž|e-?roller|elektroroller|самокат|πατίν|سكوتر|\bromobil|(?<![a-z])roller\b|sparkcykel|sparkesykkel|elektromos roller|trotinet|скутер|електросамокат|step\b|kolobě', re.I)
SIZES = re.compile(r'(?<![\w/-])(XXXL|XXL|XL|XS|S|M|L)(?![\w/-])')
GENERIC = re.compile(r'(?:various|different|several|verschiedene[nr]?|unterschiedliche[nr]?|différents|plusieurs|diversi|vari|verschillende)[^\w.]+(?:[\w-]+[^\w.]+){0,3}(?:models?|modèles|modelle|modelli|modellen)|various models|different models|several models|diversos modelos|vários modelos|diferentes modelos|différents modèles|plusieurs modèles|divers modèles|verschiedene[nr]? Modell|diversi modelli|vari modelli|verschillende modellen|διάφορα μοντέλα|διαφορετικά μοντέλα|različite modele|razne modele|различни модели|różnych modeli|różne modele|různé modely|různých modelů|különböző modell|diferite modele|diverse modele|olika modeller|разных моделей|различных моделей|різних моделей|ulike modeller|forskjellige modeller|çeşitli model|farklı model|نماذج مختلفة|موديلات مختلفة|طرازات مختلفة', re.I)
def sents(t): return {re.sub(r'\W+', ' ', x.lower()).strip() for x in re.split(r'(?<=[.!?])\s+', t) if len(x) > 40}
def sentences(t): return len([x for x in re.split(r'(?<=[.!?])\s+', t) if len(x) > 20])
def extra(l, e, p, et, bt, etx, btx):
    R = []
    se, sb = set(SIZES.findall(et)), set(SIZES.findall(bt))
    if se and se != sb and re.search(r'casco|chaleco|talla|camiseta|guante|sudadera|gorro|sombrero|pantal[oó]n|ropa|\(\d+-\d+\s?cm', et, re.I): R.append(('A', 'size_title', 'title', f'ES {sorted(se)} / {l} {sorted(sb)} | {bt[:60]}'))
    eb = {w for w in BR2 if re.search(r'\b' + w + (r'\b' if w == 'integra' else ''), etx.lower() + ' ' + et.lower())}; tb = {w for w in BR2 if re.search(r'\b' + w + (r'\b' if w == 'integra' else ''), btx.lower() + ' ' + bt.lower())}
    if 'kugoo' in eb or 'kukirin' in eb: eb = eb | {'kugoo', 'kukirin'}
    if re.search(r'(?i)\bmi\s?\d|m365|\bessential\b|\b1s\b|\bpro ?2\b', etx + ' ' + et): eb = eb | {'xiaomi'}
    if re.search(r'(?i)\bg\d{2}\b|\bmax\b|\bf\d{2}|zt3|kickscooter|segway', etx + ' ' + et): eb = eb | {'ninebot', 'segway'}
    if tb - eb: R.append(('A', 'brand_body_extra', 'body', f'brands not in ES: {sorted(tb - eb)}'))
    me = {t for t in mtoks(etx) if re.search(r'\d', t) and len(t) >= 3 and not re.fullmatch(r'\d+(?:v|w|ah|wh|mm|kg|km)\w*(?:-\w+)?', t) and not re.fullmatch(r'(?:es|de|en)?\d+(?:[.,]\d+)?x\d+(?:[.,]\d+)?|x\d+', t)}; mt = mtoks(btx) | mtoks(bt)
    if len(me) >= 2 and len(me - mt) * 2 >= len(me) and l not in SCRIPT_L: R.append(('A', 'compat_models_lost', 'body', f'ES models {sorted(me)[:6]} missing: {sorted(me - mt)[:6]}'))
    if btx and FOREIGN.search(btx) and not FOREIGN.search(etx) and not re.search(r'industri|motocicl|\bmoto\b|carretill', etx, re.I): R.append(('A', 'extra_topic_text', 'body', FOREIGN.search(btx).group(0)))
    if btx and CABLE.search(btx) and etx and not CABLE.search(etx) and not CABLE.search(et) and not re.search(r'(?i)hilo|adaptador|conector|cord[oó]n|cuerda|candado|antirrobo|punta|terminal|enchufe|toma', etx + ' ' + et): R.append(('A', 'cable_phrase_extra', 'body', CABLE.search(btx).group(0)))
    etv = re.sub(r'[^.]*(no se indica|no una pieza|no es una pieza)[^.]*\.', '', etx)
    if btx and VEH_X.search(btx) and etx and not VEH_ES.search(etv) and not VEH_ES.search(et): R.append(('A', 'vehicle_word_extra', 'body', VEH_X.search(btx).group(0)))
    if etx and btx and sentences(btx) >= sentences(etx) + 2 and len(btx) > 1.25 * len(etx): R.append(('B', 'sentences_extra', 'body', f'ES {sentences(etx)} sentences, {l} {sentences(btx)}'))
    mc = re.search(r'Compatible(?: con)?:\s*([^.]{8,400})\.', etx)
    if mc and btx:
        norm = lambda x: re.sub(r'[^a-z0-9]+', '', x.lower())
        mc_text = re.sub(r'\([^)]*\)', '', mc.group(1))
        items = [x.strip() for x in re.split(r'[;,]| y ', mc_text) if len(norm(x)) >= 3 and not re.search(r'otros|indicad|ficha', x, re.I) and x.strip()[:1].isupper()]
        nb = norm(btx + bt)
        lost = [x for x in items if norm(x) not in nb and norm(x.split()[-1]) not in nb and norm(re.split(r'\s(?:con|para|sin|en|de)\s', x)[0]) not in nb]
        if len(items) >= 2 and len(lost) * 2 >= len(items): R.append(('A', 'compat_list_lost', 'body', f'ES lists {len(items)} models, {len(lost)} missing: {lost[:4]}'))
    # (selftest in selftest(): «K2 Pro y K2 XL con conexión de 5 pines» → items cut before «con …»)
    def real_es(x):   # a sentence left in Spanish: enough lowercase words, not a model list («Compatible: ...»)
        if x.startswith('compatible') or x.startswith('compatibile'): return False
        return len([w for w in x.split() if w.islower() and not re.search(r'\d', w) and len(w) > 2]) >= 5
    left = {x for x in sents(btx) & sents(etx) if real_es(x)} if l != 'es' else set()
    if left: R.append(('A', 'es_sentence_left', 'body', 'Spanish sentence left: ' + sorted(left)[0][:70]))
    if GENERIC.search(btx) and not GENERIC.search(etx) and not re.search(r'varios modelos|distintos modelos|diferentes modelos|diversos modelos|variedad de (?:modelos|patinetes)|(?:varios|diversos|distintos|diferentes|m[uú]ltiples) (?:\w+ )?(?:frenos|patinetes|monopatines|scooters)|otros modelos|varios patinetes|m[uú]ltiples modelos|diversas? marcas|diversas? (?:de )?marcas|distintas marcas', etx, re.I) and (me or re.search('no se indica', etx, re.I)): R.append(('A', 'generic_models', 'body', GENERIC.search(btx).group(0) + ' instead of ES models ' + str(sorted(me)[:4])))
    if re.search(r'\w\?\w', bt + ' ' + (p['body_html'] or '')) and not re.search(r'\w\?\w', et + ' ' + (e['body_html'] or '')): R.append(('A', 'junk', 'title/body', 'question mark inside word (broken character)'))
    return R
SCRIPT_L = {'ru', 'uk', 'bg', 'el', 'ar'}
def product(l, e, p):
    global _GP, _ATT; _GP = bool(GEAR.search(e.get('title') or '')); _ATT = {n for n, u in pairs(txt(e['body_html'] or '')) | pairs(txt(p['body_html'] or '')) | pairs(e['title'] or '') | pairs(p['title'] or '')} | set(re.findall(r'(?<![\w.,])(\d+)[ \u00a0]?(?:[AaАаVvВвWw]|Вт|мм|mm|cm|kg|кг)\b', txt(e['body_html'] or '') + ' ' + txt(p['body_html'] or '')))
    """list of (cls, kind, field, msg) for one product in lang l"""
    R = []; et, bt = e['title'], p['title'] or ''; eb, bb = e['body_html'] or '', p['body_html'] or ''
    _en = set(re.findall(r'\d{4,}', re.sub(r'(?<=\d)\.(?=\d{3}(?!\d))', '', et + ' ' + txt(eb))))   # «2 000» (thousands with a plain space, sv/ru/cs...) = ES «2000»: joined only when ES has exactly that number
    _th = lambda t: re.sub(r'(?<![\w.,])(\d{1,3}) (\d{3})(?![\d\w])', lambda m: m.group(1) + m.group(2) if (m.group(1) + m.group(2)) in _en else m.group(0), t)
    if _en: bt, bb = _th(bt), _th(bb); p = dict(p, title=bt, body_html=bb)
    etx, btx = txt(eb), txt(bb)
    # empty / truncated / untranslated / junk
    if len(bt.strip()) < 6: R.append(('A', 'empty', 'title', f'«{bt}»'))
    if etx and not btx: R.append(('A', 'empty', 'body', 'description empty, ES has text'))
    if bt.strip() and bt.strip() == et.strip() and len(re.findall(r'\b(trasero|trasera|delantero|delantera|cargador|rueda|cámara|freno|pastilla|neumático|llave|candado|casco)\b' if l in ('pt', 'it', 'ro', 'fr') else r'\b(de|para|con|del|y|trasero|trasera|delantero|delantera|cargador|rueda|cámara|freno|pastilla|neumático|llave|candado|casco)\b', re.sub(r'\([A-Z]{2,3}\)', '', et).lower())) >= 1 and l != 'es': R.append(('A', 'untranslated', 'title', bt[:70]))
    if btx and etx == btx and len(btx) > 60: R.append(('A', 'untranslated', 'body', btx[:70]))
    if etx and btx and len(etx) > 80:
        lp = lambda h: (lis_p(h) or [txt(h)])[-1]
        if re.search(r'[.!?)»"”。]$', lp(eb)) and not re.search(r'[.!?)»"”。:;]$', lp(bb)): R.append(('A', 'truncated', 'body', '…' + lp(bb)[-40:]))
    if JUNK.search(bt + ' ' + bb): R.append(('A', 'junk', 'title/body', JUNK.search(bt + ' ' + bb).group(0)))
    if bb and not tags_ok(bb): R.append(('A', 'junk', 'body', 'unbalanced html tags'))
    if re.search(r'[\s\-/,(]$', bt) and not re.search(r'[\s\-/,(]$', et): R.append(('A', 'truncated', 'title', bt[-30:]))
    if l in SCRIPT:
        n = len(re.findall(SCRIPT[l], bt.lower())); 
        if len(et) > 14 and n == 0 and re.search(r'\b(de|para|con|del|y|trasero|trasera|delantero|delantera|cargador|rueda|cámara|freno|batería|casco|candado|llave|negro|blanco|funda|soporte)\b', re.sub(r'\([A-Z]{2,3}\)', '', et).lower()): R.append(('A', 'untranslated', 'title', 'no ' + l + ' letters: ' + bt[:60]))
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
        if l == 'ar': mi = [x for x in mi if not (x.isdigit() and int(x) <= 12)]   # Arabic writes small counts as words («أربعة»)
        if mi or ex: R.append(('A', 'num_body', 'body', f'missing {mi[:8]} extra {ex[:8]}'))
        _nb = numset(btx); _pb = {n for n, u in pairs(btx)}; miss = sorted(x for x in pairs(etx) - pairs(btx) if not unit_near(x[0], x[1], btx) and not (x[1] == 'mm' and re.search(r'(?i)\bB' + re.escape(x[0]) + r'(?!\d)', btx + ' ' + bt)) and not (x[1] == 'in' and x[0] in _nb and x[0] not in _pb))   # inch sign may be dropped; number present without its unit sign (6.5 vs 6,5") = not a lost fact
        if miss: R.append(('A', 'unit', 'body', 'ES pairs missing: ' + ' '.join(f'{n}{u}' for n, u in miss[:8])))
    _nt = numset(bt); _pt = {n for n, u in pairs(bt)}; mp = sorted(x for x in pairs(et) - pairs(bt) if not unit_near(x[0], x[1], bt) and not (x[1] == 'mm' and re.search(r'(?i)\bB' + re.escape(x[0]) + r'(?!\d)', bt)) and not (x[1] == 'in' and x[0] in _nt and x[0] not in _pt))
    if mp: R.append(('A', 'unit', 'title', 'ES pairs missing: ' + ' '.join(f'{n}{u}' for n, u in mp[:6]) + ' | ' + bt[:60]))
    # bullets
    a, b = lis(eb), lis(bb)
    if a or b:
        if len(a) != len(b): R.append(('A', 'bullets_count', 'body', f'ES {len(a)} bullets, {l} {len(b)}'))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                mi, ex = cmp_numbers(numset(x), numset(y), l, False)
                if mi or ex: R.append(('A', 'bullets_num', 'body', f'bullet {i+1}: missing {mi} extra {ex} | {y[:60]}')); break
            R += bullet_stale(a, b) + compat_extra(a, b)
    # sides
    for s in check_side(l, et, bt): R.append(('A', 'side_title', 'title', f'{s}: {bt[:70]}'))
    if etx and btx and len(etx) > 40:
        for s in check_side(l, etx, btx): R.append(('A', 'side_body', 'body', s))
    # model tokens
    _mx = lambda x: re.sub(r'(?i)(?<!\w)(?:m[aá]x|maks|макс|μεγ)\.', ' ', x)   # «max.» = maximum (abbreviation with a full stop), not the Max model
    ma, mb = mtoks(_mx(et)), mtoks(_mx(bt))
    if l in PRO_PREP and 'pro' not in ma: mb.discard('pro')
    for t in list(mb - ma):   # agglutinated suffix («Mi3-hoz», «K2-höz»)
        b = t.split('-')[0]
        if '-' in t and b in ma: mb.discard(t); mb.add(b)
    mb -= {t for t in mb - ma if t in ('es', 'eu')}
    # 24.12 noise rules (each has a case in selftest): hyphen compounds, bare unit tokens, packN, translated words, bracket brands, non-Latin brand names
    ma = {t for t in ma if '-' not in t}; mb = {t for t in mb if '-' not in t}
    UNITTOK = re.compile(r'\d+v\d*a?|\d+mm|b\d+|\d+w|(?:paket|pakiet|pack|pak|confezione|set|sada|kit)\d|\d+')
    ma = {t for t in ma if not UNITTOK.fullmatch(t)}; mb = {t for t in mb if not UNITTOK.fullmatch(t)}
    NOISE = {'essential', 'mini', 'eu', 'sport', 'minimotors', 'kugoo', 'kukirin'} | (set(BRANDS) if l in SCRIPT else set())
    ma -= NOISE; mb -= NOISE
    mb = {t for t in mb if t in ma or not any(t.startswith(a) or a.startswith(t) for a in ma)}
    canon = lambda t: re.sub(r'^mi(?=\d)', 'm', t)   # ES «M4 Ultra» = Xiaomi «Mi4 Ultra»
    ma = {canon(t) for t in ma}; mb = {canon(t) for t in mb}
    if re.search(r'(?i)\bm[aá]s\b', et): mb.discard('plus')   # Spanish «más» = plus
    if re.search(r'(?i)ligera|ultraligera|light|lite', et): mb.discard('lite')
    SIZEDROP = re.compile(r'\d.*|x\d+\w*|dc\d+')   # sizes / pack counts / connector codes are checked as numbers
    ma = {t for t in ma if not SIZEDROP.fullmatch(t)}; mb = {t for t in mb if not SIZEDROP.fullmatch(t)}
    if l in SCRIPT or l in ('el', 'bg'): ma -= {'pro', 'max', 'plus', 'lite', 'gen2', 'gen3'}; mb -= {'pro', 'max', 'plus', 'lite', 'gen2', 'gen3'}
    _tl = re.sub(r'[\s\-]+', '', bt.lower()); mb = mb | {t for t in ma if t in _tl}   # token written together with the next word / with a suffix (Hungarian «Xiaomihoz», «M41Tank»)
    xb = {t for t in mb - ma if t in BRANDS and t not in ('eu', 'es')}   # added brand = harmless, B
    if (ma - mb) or ((mb - ma) - xb): R.append(('A', 'model_title', 'title', f'missing {sorted(ma-mb)} extra {sorted(mb-ma)} | {bt[:70]}'))
    elif xb: R.append(('B', 'brand_added', 'title', f'extra {sorted(xb)} | {bt[:70]}'))
    R += extra(l, e, p, et, bt, etx, btx)
    import lang_id
    wl = lang_id.wrong_language(l, bt + ' . ' + (p['body_html'] or ''))
    if wl: R.append(('A', 'wrong_language', 'title/body', wl))
    btx_m = re.sub(r'(?i)\b[a-z]\s?\d+(?:[.,]\d+)?\s?(?:cm|mm|kg)\b', ' ', btx)   # «T 30,5 cm» = a size, not a model
    mb_extra = {t for t in mtoks(btx_m) if re.fullmatch(r'[a-z]{1,3}\d+[a-z]?', t) and len(t) >= 2} - {t for t in mtoks(etx + ' ' + et)} - {t for t in mtoks(et)}
    mb_extra = {t for t in mb_extra if not any(x.startswith(t) or t.startswith(x) for x in mtoks(etx + ' ' + et))}
    _es_flat = re.sub(r'\s+', '', (etx + et).lower()); mb_extra = {t for t in mb_extra if t not in _es_flat and not (re.fullmatch(r'm\d{1,2}', t) and re.search(r'\d\s?mm', etx + et))}
    if mb_extra and btx and etx: R.append(('A', 'model_extra_body', 'body', f'models not in ES text: {sorted(mb_extra)[:5]}'))
    lab = [re.split(r'[:：]', x, 1)[0].strip().lower() for x in lis(p['body_html'] or '') if re.search(r'[:：]', x[:40])]
    dl = {x for x in lab if lab.count(x) > 1 and len(x) > 2}
    efw = [x.split(' ')[0].strip(':').lower() for x in lis(e['body_html'] or '') if x]   # ES itself repeats a lead word («Compatible con…», «Compatible: …») -> translations repeat the label too
    if lis(e['body_html'] or '') and not lis(p['body_html'] or '') and (p['body_html'] or '').strip(): R.append(('A', 'no_ul', 'body', f'ES has {len(lis(e["body_html"]))} bullets, {l} has none'))
    if dl and len(efw) == len(set(efw)): R.append(('B', 'bullets_dup', 'body', f'repeated bullet labels: {sorted(dl)[:3]}'))
    TLI = TRUNC_LI
    tb_ = [x for x in lis(p['body_html'] or '') if TLI.search(x) or (l in PRO_PREP and re.search(r'(?<![\w\d])(?<!\d )(?-i:pro)\s*(?:&amp;amp;|&amp;|&)\s+\d*x?\s|(?-i:\bpro)\s*$', x) and not re.search(r'(?i:\w*\d\w*|xiaomi|ninebot|niu|kukirin|kugoo|segway|dualtron|cecotec|smartgyro|ecoxtrem|kqi\w*|air|max)\s(?-i:pro)\s*(?:&amp;amp;|&amp;|&|$)', x))]
    if l == 'nl' and re.search(r'(?i)(?:delanter|traser)\w*\s*(?:&amp;amp;|&amp;|&)', e['body_html'] or ''): tb_ = [x for x in tb_ if not re.search(r'(?i)\b(?:voor|achter)\s*(?:&amp;amp;|&amp;|&)', x)]   # nl voor/achter = front/rear
    if tb_ and not [x for x in lis(e['body_html'] or '') if TLI.search(x)]: R.append(('A', 'truncated_li', 'body', tb_[0][:90]))
    # lengths
    if len(et) > 8 and not (0.35 <= len(bt) / len(et) <= 2.0 if len(et) > 14 else len(bt) <= 3 * len(et) + 10): R.append(('B', 'length_title', 'title', f'ES {len(et)} / {l} {len(bt)}: {bt[:60]}'))
    if len(etx) > 60 and btx and not (0.4 < len(btx) / len(etx) < 2.4): R.append(('B', 'length_body', 'body', f'x{len(btx)/len(etx):.2f}'))
    try:
        import cat_rules   # 25.12 classes found by the proofreaders (tyre size hyphen, «entre otros», waterproof, el «;», ru/uk label form, de Marke-Geräte, en tire, comma numbers, model case, SMG, hu/ro formal, mined terms)
        R += cat_rules.check(l, e, p)
    except ImportError: pass
    return R
def type_issues(ES, langs, snap):
    """translated product_type must be the same for all products of one ES type (majority vote)"""
    out = collections.defaultdict(list)
    for l in langs:
        f = f'{snap}/products-{l}.json'
        if not os.path.exists(f): continue
        P = {p['id']: p for p in json.load(open(f))}; grp = collections.defaultdict(list)
        for i, e in ES.items():
            if i in P and e.get('product_type'): grp[e['product_type']].append((i, P[i].get('product_type', '')))
        for t, items in grp.items():
            c = collections.Counter(x for _, x in items); top, n = c.most_common(1)[0]
            if len(items) >= 5 and n / len(items) >= 0.6:
                for i, x in items:
                    if x != top: out[l].append(dict(cls='A', kind='type_inconsistent', field='product_type', id=i, handle=ES[i]['handle'], msg=f'ES «{t}»: «{x}» but {n} of {len(items)} products have «{top}»'))
    return out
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
    out = {}; dupes = collections.defaultdict(list); EXC = load_exc()
    for e in ES.values():
        for c, k, f, m in es_internal(e): out.setdefault('es', []).append(dict(cls=c, kind=k, field=f, id=e['id'], handle=e['handle'], msg=m))
    c = collections.Counter(e['title'].strip().lower() for e in ES.values())
    for e in ES.values():
        if c[e['title'].strip().lower()] > 1: out.setdefault('es', []).append(dict(cls='B', kind='es_dup_title', field='title', id=e['id'], handle=e['handle'], msg=e['title'][:70]))
    for l, v in type_issues(ES, langs, snap).items(): out.setdefault(l, []).extend(v)
    for l in langs:
        f = f'{snap}/products-{l}.json'
        if not os.path.exists(f): out.setdefault(l, []).append(dict(cls='A', kind='empty', field='file', id=0, handle='', msg='snapshot file missing')); continue
        P = json.load(open(f)); seen = {}; ids = set()
        for p in P:
            e = ES.get(p['id'])
            if not e: continue
            ids.add(p['id'])
            for c_, k, fl, m in product(l, e, p):
                if is_exc(EXC, p['id'], k, l): continue
                out.setdefault(l, []).append(dict(cls=c_, kind=k, field=fl, id=p['id'], handle=e['handle'], msg=m))
            t = (p['title'] or '').strip().lower()
            if t: seen.setdefault(t, []).append(p['id'])
        for t, idl in seen.items():
            if len(idl) > 1 and len({ES[i]['title'].strip().lower() for i in idl}) > 1:
                for i in idl: out.setdefault(l, []).append(dict(cls='A', kind='dup_title', field='title', id=i, handle=ES[i]['handle'], msg=f'{t[:60]} also: ' + ' '.join(ES[j]['handle'] for j in idl if j != i)[:80]))
        miss = set(ES) - ids
        if miss: out.setdefault(l, []).append(dict(cls='A', kind='empty', field='product', id=0, handle='', msg=f'{len(miss)} ES products absent in {l}'))
    return out
import os as _os
def load_exc():
    try:   # once the blanket exceptions were migrated into decisions.json (hash memory), the old file no longer hides anything
        if any(x.get('by') == 'migrated' for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'decisions.json')))): return []
    except Exception: pass
    p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'desc_exceptions.json')
    try: return json.load(open(p))
    except Exception: return []
def is_exc(exc, pid, kind, l): return any(int(x['id']) == int(pid) and x['kind'] == kind and l in x['langs'] for x in exc)
def selftest():
    assert is_exc([{'id': 1, 'kind': 'k', 'langs': ['de']}], 1, 'k', 'de') and not is_exc([{'id': 1, 'kind': 'k', 'langs': ['de']}], 1, 'k', 'fr') and not is_exc([], 1, 'k', 'de')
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
    bad('num_body', body_html=good['body_html'].replace('2 kg', '25 kg'))
    bad('empty', body_html='')
    bad('truncated', body_html=good['body_html'].replace('Garantie.', 'Gar'))
    bad('untranslated', body_html=e['body_html'])
    bad('spanish', title='Hinterer Schlauch con el Xiaomi KQi2 Pro 36V 10,5 Ah para la rueda')
    bad('spanish', body_html=good['body_html'] + '<p>Comprueba el patinete</p>')
    bad('junk', body_html=good['body_html'] + '{{ x }}')
    bad('junk', body_html=good['body_html'] + '<p>offen')
    bad('size_title', title='Hinterer Schlauch Xiaomi KQi2 Pro 36V 10.5 Ah L') if False else None
    e3 = dict(e, title='Casco Urban - S (51-54cm)'); g3 = dict(good, title='Helm Urban - S (51-54cm)')
    assert not [x for x in product('de', e3, g3) if x[1] == 'size_title'] and [x for x in product('de', e3, dict(g3, title='Helm Urban - L (51-54cm)')) if x[1] == 'size_title']
    bad('brand_body_extra', body_html=good['body_html'] + '<p>Passend für Dualtron</p>')
    bad('extra_topic_text', body_html=good['body_html'] + '<p>Ideal für Gabelstapler</p>')
    bad('es_sentence_left', body_html=good['body_html'] + '<p>Cuenta con balanceo integrado para mantener todas las celdas equilibradas.</p>') if False else None
    S5 = '<p>Ofrece un rendimiento potente y fiable para mantener la calidad.</p>'; e5 = dict(e, body_html=S5 + e['body_html'])
    assert 'es_sentence_left' in {x[1] for x in product('de', e5, dict(good, body_html=S5 + good['body_html']))}
    e6 = dict(e, body_html='<p>Cargador. Compatible con: Dualtron Togo, Dualtron Speedway 4, Ice Q4 y otros modelos indicados en la ficha. Comprueba.</p>')
    e7 = dict(e6, body_html='<p>Compatible con: SmartGyro K2 Pro y K2 XL con conexión de 5/4 pines.</p>')
    assert 'compat_list_lost' not in {x[1] for x in product('en', e7, dict(good, body_html='<p>Compatible with: SmartGyro K2 Pro and K2 XL with 5-pin connection.</p>'))} and 'compat_list_lost' in {x[1] for x in product('en', e7, dict(good, body_html='<p>Charger for fast charging.</p>'))}
    assert 'compat_list_lost' in {x[1] for x in product('de', e6, dict(good, body_html='<p>Ladegerät für schnelles Laden.</p>'))} and 'compat_list_lost' not in {x[1] for x in product('de', e6, dict(good, body_html='<p>Ladegerät. Kompatibel mit: Dualtron Togo, Dualtron Speedway 4, Ice Q4 und weitere.</p>'))}
    assert not [x for x in product('de', dict(e, body_html='<p>Batería Xiaomi M365,1S y Mi3.</p>', title='Bat'), dict(good, title='Bat', body_html='<p>Akku Xiaomi M365, 1S und Mi3.</p>')) if x[1] == 'num_body']
    assert not [x for x in product('en', dict(e, title='Maneta Xiaomi Mi4pro'), dict(good, title='Brake lever Xiaomi Mi4 Pro')) if x[1] == 'model_title'] and not [x for x in product('ru', dict(e, title='Llave Xiaomi mi3'), dict(good, title='Отвёртка Xiaomi Mi 3')) if x[1] == 'model_title']
    assert not [x for x in product('pt', dict(e, title='Controladora 60V para Dualtron'), dict(good, title='Controladora 60V para Dualtron')) if x[1] == 'untranslated'] and [x for x in product('pt', dict(e, title='Cargador 60V para Dualtron'), dict(good, title='Cargador 60V para Dualtron')) if x[1] == 'untranslated']
    assert not [x for x in product('en', dict(e, body_html='<p>Luz de la patineta.</p>'), dict(good, body_html='<p>Light of the electric scooter.</p>')) if x[1] == 'vehicle_word_extra']
    assert [x for x in product('en', dict(e, body_html='<p>Luz de la pieza.</p>'), dict(good, body_html='<p>Light of the electric scooter.</p>')) if x[1] == 'vehicle_word_extra']
    assert not [x for x in product('de', dict(e, title='Motor original 48V 600W max. Niu KQi2 pro'), dict(good, title='Original Motor 48V 600W max. Niu KQi2 Pro')) if x[1] == 'model_title']
    assert not [x for x in product('el', dict(e, title='Pinza de freno Izquierda-delantera o derecha-trasera'), dict(good, title='Δαγκάνα φρένου Αριστερό-μπροστινό ή δεξί-πίσω')) if x[1] == 'side_title']
    assert [x for x in product('el', dict(e, title='Pinza de freno izquierda'), dict(good, title='Δαγκάνα φρένου δεξιά')) if x[1] == 'side_title']
    assert not [x for x in product('pl', dict(e, body_html='<p>Mango en forma de T de 30,5 cm.</p>'), dict(good, body_html='<p>Uchwyt w kształcie T 30,5 cm.</p>')) if x[1] == 'model_extra_body']
    assert not [x for x in product('en', dict(e, body_html='<p>Compatible con una variedad de modelos Xiaomi M365 y Mi3.</p>'), dict(good, body_html='<p>Compatible with various models Xiaomi M365 and Mi3.</p>')) if x[1] == 'generic_models']
    assert 'generic_models' in {x[1] for x in product('de', e, dict(good, body_html=good['body_html'] + '<p>Passt für verschiedene Modelle.</p>'))}
    bad('cable_phrase_extra', body_html=good['body_html'] + '<p>Das Kabel ist robust</p>')
    bad('vehicle_word_extra', body_html=good['body_html'].replace('E-Scooter', 'Fahrzeug') + '<p>Passt auf verschiedene E-Scooter</p>') if False else None
    e4 = dict(e, title='Chaleco URHO', body_html='<p>Chaleco reflectante para ciclistas con buena visibilidad nocturna.</p>'); g4 = dict(id=1, title='Warnweste URHO', body_html='<p>Warnweste für Radfahrer mit guter Sichtbarkeit. Kompatibel mit verschiedenen E-Scooter Modellen.</p>')
    assert 'vehicle_word_extra' in {x[1] for x in product('de', e4, g4)}
    bad('junk', body_html=good['body_html'].replace('500 W', '500?W'))
    assert 'wrong_language' in {x[1] for x in product('tr', e, dict(good, title='Manetă de frână cu sonerie Xiaomi', body_html='<p>Manetă de frână cu sonerie, neagră, compatibilă cu scooterul electric Xiaomi. Combină într-o singură piesă maneta cu care acționezi frâna și soneria pentru siguranță. Piesa se montează ușor pe ghidonul scooterului, rezistă la utilizare zilnică și se livrează cu toate șuruburile necesare pentru montaj, fără modificări suplimentare ale vehiculului dumneavoastră.</p>'))}
    assert 'wrong_language' not in {x[1] for x in product('de', e, good)}
    assert 'model_extra_body' in {x[1] for x in product('ar', dict(e, title='Botonera Ninebot ZT3 Pro', body_html='<p>Botonera compatible con Ninebot ZT3 Pro</p>'), dict(good, title='لوحة Ninebot ZT3 Pro', body_html='<p>متوافق: Ninebot F3 Pro E</p>'))}
    assert 'bullets_dup' in {x[1] for x in product('pl', e, dict(good, body_html=good['body_html'] + '<ul><li>Elastyczna: a</li><li>Elastyczna: b</li></ul>'))}
    assert numset('pastilla RT009 S') == numset('pastilla RT009 S'.replace('RT009', 'RT010')) and '9' not in numset('RT009') and '009' not in numset('RT009')
    assert 'no_ul' in {x[1] for x in product('de', e, dict(good, body_html='<p>' + txt(good['body_html']) + '</p>'))} and 'no_ul' not in {x[1] for x in product('de', e, good)}
    assert 'truncated_li' in {x[1] for x in product('de', e, dict(good, body_html=good['body_html'] + '<ul><li>Incluye: 1x Motor 48V para &amp;amp; 1x Caja Individual</li></ul>'))}
    assert 'truncated_li' not in {x[1] for x in product('de', e, dict(good, body_html=good['body_html'] + '<ul><li>Incluye: 1x Kit para Mi4 pro &amp;amp; 1x Caja Individual</li></ul>'))}
    assert 'truncated_li' in {x[1] for x in product('cs', e, dict(good, body_html=good['body_html'] + '<ul><li>Obsahuje: 1x Motor pro &amp;amp; 1x Krabice</li></ul>'))}
    assert 'truncated_li' not in {x[1] for x in product('cs', e, dict(good, body_html=good['body_html'] + '<ul><li>Obsahuje: 1x Sada pro Mi4 pro &amp;amp; 1x Krabice</li></ul>'))}
    assert not [x for x in product('sv', dict(e, title='Motor', body_html='<ul><li>Hasta 2.000 veces</li></ul>'), dict(good, title='Motor', body_html='<ul><li>Upp till 2 000 gånger</li></ul>')) if x[1] in ('bullets_num', 'num_body')]
    assert not [x for x in product('de', dict(e, title='Neumático 80/65-6', body_html='<p>Cubierta de medida 80/65-6 válida para vehículos.</p>'), dict(good, title='Reifen 80/65-6', body_html='<p>Reifen 80/65-6 für Fahrzeuge.</p>')) if x[1] == 'unit']
    assert not [x for x in product('fr', dict(e, title='Junta 20M - 80mm', body_html='<p>x</p>'), dict(good, title='Joint 20x80mm', body_html='<p>x</p>')) if x[1] == 'unit'] and [x for x in product('fr', dict(e, title='Junta 20M - 80mm', body_html='<p>x</p>'), dict(good, title='Joint 20x60mm', body_html='<p>x</p>')) if x[1] == 'unit']
    assert not [x for x in product('nl', dict(e, title='Display Niu KQi300P (DE)'), dict(good, title='Display Niu KQi300P (DE)')) if x[1] == 'untranslated']
    es_l = '<ul><li>Seguro: a</li><li>Absorbe golpes</li><li>Compatible: SmartGyro Crossover Dual Pro, Rockway V2.0, SpeedWay PRO.</li><li>Incluye: 1x Kit</li></ul>'
    ok_l = '<ul><li>Safe: a</li><li>Absorbs shocks</li><li>Compatible: SmartGyro Crossover Dual Pro, Rockway V2.0, SpeedWay PRO.</li><li>Includes: 1x Kit</li></ul>'
    es_l2 = es_l.replace('<li>Seguro: a</li>', '<li>Comprueba antes de comprar: es un juego de piezas</li>')
    assert 'li_stale' not in {x[1] for x in product('de', dict(e, title='Kit', body_html=es_l2), dict(good, title='Kit', body_html=ok_l.replace('<li>Safe: a</li>', '<li>Prüfe vor dem Kauf: es ist ein Satz</li>').replace('Absorbs shocks', 'Absorbs shocks')))}
    kk = lambda h: {x[1] for x in product('en', dict(e, title='Kit', body_html=es_l), dict(good, title='Kit', body_html=h))}
    assert not ({'li_stale', 'compat_models_extra'} & kk(ok_l))
    assert 'li_stale' in kk(ok_l.replace('<li>Absorbs shocks</li>', '<li>Durable: shocks</li>'))
    assert 'compat_models_extra' in kk(ok_l.replace('Rockway V2.0,', 'Rockway, Rockway V2.0, Crossover Dual,'))
    assert not [x for x in product('sv', dict(e, title='Motor 2000 W', body_html='<p>Motor 2000 W</p>'), dict(good, title='Motor 2 000 W', body_html='<p>Motor 2 000 W</p>')) if x[1] in ('num_title', 'num_body')]
    assert 'truncated_li' not in {x[1] for x in product('de', e, dict(good, body_html=good['body_html'] + '<ul><li>Incluye: 1x Kit KuKirin G3 Pro &amp;amp; 1x Caja</li></ul>'))}
    assert 'truncated_li' not in {x[1] for x in product('de', e, dict(good, body_html=good['body_html'] + '<ul><li>Incluye: 1x Motor 48V para Ecoxtrem &amp;amp; 1x Caja Individual</li></ul>'))}
    eb = dict(e, title='Llanta 6,5" y bisel 52mm'); assert 'unit' not in {x[1] for x in product('en', eb, dict(good, title='Rim 6.5" B52'))}
    assert 'unit' not in {x[1] for x in product('de', dict(e, title='Hinterer Akku 500W y 800W', body_html=e['body_html']), dict(good, title='Hinterer Akku 500–800 W'))}
    assert 'unit' in {x[1] for x in product('de', dict(e, title='Akku 500W'), dict(good, title='Akku 500'))}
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

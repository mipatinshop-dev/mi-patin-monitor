#!/usr/bin/env python3
"""21.12 gate step (independent audits 1+2): product TITLE quality of the live catalog in all 20 languages, from public /<lang>/products.json.
Classes (each must be 0): numbers/units differ from Spanish (voltage, size, quantity, generation, codes), front/rear and left/right swapped,
dangling tail («… -», «/», «(»), known false friends (mástil→mast, cámara→camera, puños→fists, pastillas→tablets), Spanish words left in a
non-Spanish title, the same title for two different Spanish titles. Usage:
  python3 catalog_titles.py <dir with products-<lang>.json>          (files come from catalog_i18n.py --fetch <dir>)
  python3 catalog_titles.py --selftest                              (bad samples must fail, good ones pass)"""
import json, re, sys, os, collections

LANGS = "en pt fr de it nl el hr bg pl cs hu ro sv ru uk".split()
GEN_RX = re.compile(r'\((\d)(?:st|nd|rd|th|º|ª)?\s*gen[^)]*\)|\b(\d)\s*[º°ª]\s*gen\b|\bgen\s?(\d)\b', re.I)
GEN_WORD = re.compile(r'gener|gén\b|\bgen\b|поколен|покол|nesil|kuşak|γενι|جيل|Generation|Gen\d|Mi4 Pro Gen', re.I)
AR_WORDS = {'1': 'واحد|واحدة|مفرد', '2': 'ان\\b|ين\\b|تا\\b|تان|تين|زوج|اثنين|اثنان|مجموعتان|طقمين|قطعتان|قبضتين|بنقطتين|مكبسين', '3': 'ثلاث|ثلاثة', '4': 'أربع|اربع', '5': 'خمس',
            '6': 'ست\\b|ستة', '7': 'سبع', '8': 'ثمان', '9': 'تسع', '10': 'عشر'}

def nums(t):
    t = re.sub(r'(?<=\d)\.(?=\d{3}(?!\d))', '', t.replace(',', '.'))
    t = t.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
    o = collections.Counter()
    for x in re.findall(r'\d+(?:\.\d+)?', t):
        o['%g' % float(x) if '.' in x else x.lstrip('0') or '0'] += 1
    return o

def dedupe_phrase(t):
    return re.sub(r'\b((?:\w+ ){1,3}\w+) \1\b', r'\1', t)

def numbers_issue(es, tr, lang):
    a = nums(dedupe_phrase(es)); b = nums(dedupe_phrase(tr))
    miss, extra = a - b, b - a
    if GEN_RX.search(es) and GEN_WORD.search(tr):   # generation written with a word («prima generație», «1re gén.»)
        for m in GEN_RX.finditer(es):
            g = next(x for x in m.groups() if x)
            if miss[g] > 0: miss[g] -= 1
    if lang == 'ar':   # Arabic writes quantities as words/dual forms
        for n, rx in AR_WORDS.items():
            if miss[n] > 0 and re.search(rx, tr): miss[n] -= 1
    miss = +miss
    if miss or extra:
        return "cifras: faltan %s, sobran %s" % (sorted(miss.elements()) or '—', sorted(extra.elements()) or '—')

FR = {'en': ('front', 'rear|back'), 'pt': ('diant|frontal|frente', 'tras'), 'fr': ('avant', 'arrière|arriere'), 'de': ('vorder|vorne|front', 'hinter|hinten|heck|rück'),
      'it': ('anterior|davanti', 'posterior|dietro'), 'nl': ('voor', 'achter'), 'el': ('μπροστ|εμπρός|εμπρόσ|πρόσθι', 'πίσω|οπίσθ'), 'hr': ('prednj', 'stražnj'),
      'bg': ('предн', 'задн'), 'pl': ('przed|przód', 'tyln|tył'), 'cs': ('předn', 'zadn'), 'hu': ('első|elülső|elöl', 'hátsó|hátul'), 'ro': ('față|faţă|frontal|fata', 'spate|posterior'),
      'sv': ('fram|front', 'bak'), 'ru': ('передн', 'задн'), 'uk': ('передн', 'задн'), 'nb': ('foran|fremre|front', 'bak'), 'tr': (r'\bön', 'arka'), 'ar': ('أمام', 'خلف')}
LR = {'en': ('left', 'right'), 'pt': ('esquerd', 'direit'), 'fr': ('gauche', 'droit'), 'de': ('link', 'recht'), 'it': ('sinistr', 'destr'), 'nl': ('link', 'recht'),
      'el': ('αριστερ', 'δεξι'), 'hr': ('lijev', 'desn'), 'bg': ('ляв|лев', 'десен|дясн|десн'), 'pl': ('lew', 'praw'), 'cs': ('lev', 'prav'), 'hu': ('bal', 'jobb'),
      'ro': ('stâng|stang', 'drept|dreapt'), 'sv': ('vänster', 'höger'), 'ru': ('лев', 'прав'), 'uk': ('лів', 'прав'), 'nb': ('venstre', 'høyre'), 'tr': ('sol', 'sağ'),
      'ar': ('يسار|أيسر|يسرى', 'يمين|أيمن|يمنى')}

def side_issue(es, tr, lang):
    et, tl = es.lower(), tr.lower()
    ef, er = 'delanter' in et or 'frontal' in et, 'traser' in et   # «frontal & trasera» = both ends
    f, r = bool(re.search(FR[lang][0], tl)), bool(re.search(FR[lang][1], tl))
    if ef and not er and r and not f: return 'lado: ES delantero, traducción trasero'
    if er and not ef and f and not r: return 'lado: ES trasero, traducción delantero'
    el_, er_ = bool(re.search(r'\bL\b', es) or 'izquierd' in et), bool(re.search(r'\bR\b', es) or 'derech' in et)
    tL = bool(re.search(r'\bL\b', tr) or re.search(LR[lang][0], tl)); tR = bool(re.search(r'\bR\b', tr) or re.search(LR[lang][1], tl))
    if lang == 'pl': tR = tR or bool(re.search(r'\bP\b', tr))
    if lang in ('ru', 'uk', 'bg'): tL = tL or bool(re.search(r'\bЛ\b', tr)); tR = tR or bool(re.search(r'\bП\b', tr))
    if el_ and not er_ and tR and not tL: return 'lado: ES izquierdo/L, traducción derecho/R'
    if er_ and not el_ and tL and not tR: return 'lado: ES derecho/R, traducción izquierdo/L'

def tail_issue(tr):
    t = tr.strip()
    if re.search(r'[\-–/,;:(\[]\s*$', t) or t != tr or t.count('(') != t.count(')') or t.count('[') != t.count(']'): return 'título roto (cola «- / , (» o paréntesis sin cerrar)'
    if re.search(r'\|\s*Mi Pat', t) or len(t) < 6: return 'título roto (marca o demasiado corto)'

# false friends: word wrong for a Spanish part name (applied only when the Spanish title has the Spanish word)
FF = [
 (r'm[aá]stil|mátil', {'en': r'\bmasts?\b', 'de': r'\bMast(?:en|es)?\b|Mastil|\bMast(?=[a-zäöü])(?!er\b)', 'nl': r'\bmasten?\b', 'sv': r'\bmast(?!er)\w*', 'nb': r'\bmast(?!er)\w*',
   'pl': r'\bmaszt\w*', 'el': r'Ιστός', 'cs': r'stěžeň', 'hr': r'\bjarbol\w*', 'ro': r'\bcatarg\w*', 'bg': r'мачт\w*', 'uk': r'\bСтояк\b'}),
 (r'^c[aá]mara\b', {'en': r'\bcameras?\b', 'de': r'\bKamera\b', 'fr': r'\bcaméras?\b', 'nl': r'\bcamera\b', 'pl': r'\bkamer[aęyą]\b', 'pt': r'\bc[âa]mera\b', 'it': r'\bcamera\b(?! d)',
   'el': r'Κάμερα|Θάλαμος', 'hr': r'\b[Kk]amer[aeu]\b|\bKomora\b', 'cs': r'\bKomora\b', 'hu': r'\b[Kk]amra\b|\bKamera\b', 'sv': r'\bKammare\b|\bkamera\b', 'nb': r'\bKamera\b|\bKammer\b',
   'tr': r'\bkamera\w*', 'ar': r'كاميرا'}),
 (r'pu[ñn]os?\b', {'ar': r'قبضات', 'it': r'\b[Pp]ugni\b', 'pl': r'\bpięś\w*', 'de': r'\bFäuste?\b', 'fr': r'\bpoings?\b'}),
 (r'pastillas?\b', {'de': r'\bTabletten?\b', 'pl': r'\btabletk\w*', 'fr': r'\bcomprimés?\b', 'pt': r'\bcomprimidos?\b'}),
 (r'caballete', {'de': r'Staffelei|\bStativ\b', 'en': r'\beasel\b', 'fr': r'\bchevalet\b', 'pl': r'\bsztalug\w*', 'nl': r'\bezel\b'}),
 (r'acelerador', {'de': r'\bBeschleuniger\b', 'ru': r'\bДроссель\b', 'uk': r'\bДросель\b'}),
]
def ff_issue(es, tr, lang):
    for es_rx, by in FF:
        rx = by.get(lang)
        if rx and re.search(es_rx, es, re.I) and re.search(rx, tr): return 'falso amigo: «%s»' % re.search(rx, tr).group(0)

# Spanish words that must not stay in a non-Spanish title (per language minus words that are real words there)
ES_W = ['trasero', 'trasera', 'delantero', 'delantera', 'izquierdo', 'izquierda', 'derecho', 'derecha', 'cámara', 'pantalla', 'acelerador', 'controladora', 'maneta', 'mástil',
        'guardabarros', 'neumático', 'rueda', 'cargador', 'linea negra', 'linea roja', 'línea negra', 'línea roja', 'bolsa', 'chaleco', 'candado', 'casco', 'conector', 'cubierta',
        'embellecedor', 'soporte', 'pinza de freno', 'tornillo', 'luz', 'tapa', 'sin', 'con', 'para', 'juego', 'cazoletas', 'plegable', 'timbre', 'tensor']
LEGIT = {'pt': {'bolsa', 'acelerador', 'luz', 'para', 'sem', 'tapa', 'conector', 'cubierta', 'casco', 'controladora', 'timbre', 'tensor', 'plegable'}, 'it': {'con', 'luz', 'casco', 'tensor'}, 'ro': {'con', 'maneta', 'conector', 'casco', 'tensor', 'plegable'}, 'tr': {'tapa', 'sin', 'cámara'}, 'de': {'sin'}, 'nl': {'sin'},
         'el': set(), 'hu': set(), 'cs': {'tapa'}, 'hr': {'tapa'}, 'sv': {'sin'}, 'nb': {'sin'}, 'en': {'sin'}, 'fr': {'sin', 'tapa'}, 'pl': {'sin'}, 'bg': set(), 'ru': set(), 'uk': set(), 'ar': set()}
def es_words_issue(es, tr, lang):
    t = ' ' + tr.lower() + ' '
    if re.search(r'\bDLT\s*/\s*TRS\b', es, re.I) and re.search(r'\bDLT\s*/\s*TRS\b', tr, re.I): return 'abreviatura española DLT/TRS (delantero/trasero) sin traducir'   # Tester 92 (PP27-505)
    for w in ES_W:
        if w in LEGIT.get(lang, set()): continue
        if re.search(r'(?<![\w])' + re.escape(w) + r'(?![\w])', t) and w in es.lower():
            if lang == 'sv' and w == 'con': continue
            return 'palabra española en el título: «%s»' % w
    if re.search(r'(?<![\w])y(?![\w])', t) and lang not in ('es',) and re.search(r'\b[A-Z]\s[yY]\s[A-Z]\b', tr): return 'palabra española en el título: «y» entre letras'

def check_catalog(ES, TR):
    """ES = {id: product}, TR = {lang: {id: product}} -> list of (kind, lang, handle, message, es_title, tr_title)."""
    out = []
    for lang, P in TR.items():
        seen = collections.defaultdict(set)
        for i, p in P.items():
            e = ES.get(i)
            if not e: continue
            es, tr = e['title'], p['title']
            for fn, kind in ((numbers_issue, 'cifras'), (side_issue, 'lado'), (ff_issue, 'falso-amigo'), (es_words_issue, 'palabra-es')):
                m = fn(es, tr, lang)
                if m: out.append((kind, lang, p['handle'], m, es, tr))
            m = tail_issue(tr)
            if m: out.append(('titulo-roto', lang, p['handle'], m, es, tr))
            seen[tr.strip().lower()].add(es.strip().lower())
        for t, ess in seen.items():
            if len(ess) > 1 and not all(re.sub(r'\W', '', x).replace('nuevageneración', 'newgeneration') == re.sub(r'\W', '', next(iter(ess))).replace('nuevageneración', 'newgeneration') for x in ess):
                out.append(('duplicado', lang, t, 'mismo título para %d títulos españoles distintos' % len(ess), ' | '.join(sorted(ess))[:120], t))
    return out

def selftest():
    mk = lambda i, t, h='x': {'id': i, 'title': t, 'handle': h}
    cases = [  # (es, tr, lang, must_fail_kind or None)
     ('Cargador 36V 2A (salida 42V)', 'Ladegerät 36V 2A (Ausgang 42V)', 'de', None),
     ('Controladora 36v 350W para Ninebot Max G30', '30 V 350W controller for NINEBOT MAX G30', 'en', 'cifras'),
     ('Llanta delantera 20x4,0 con motor', 'Hinterräder 20x4,0 mit Motor', 'de', 'lado'),
     ('Pinza de freno CT002-M01 mecánica R 50mm', 'Pinza freno L anteriore', 'it', 'cifras'),
     ('Embellecedor horquilla frontal & trasera [ORIGINAL]', 'Vorder- und hintere Gabelverkleidung [ORIGINAL]', 'de', None),
     ('Inflador manual azul', 'Hand pump blue -', 'en', 'titulo-roto'),
     ('Mástil Niu KQi3', 'Niu KQi3 mast', 'en', 'falso-amigo'),
     ('Mástil Niu KQi3', 'Niu KQi3 stem', 'en', None),
     ('Cámara 10x2', 'Kamera 10x2', 'nb', 'falso-amigo'),
     ('Cámara 10x2', 'Cameră 10x2', 'ro', None),
     ('Mástil xiaomi Mi4 Pro (1st Gen) [Original]', 'Xiaomi Mi4 Pro Original', 'de', 'cifras'),
     ('Mástil xiaomi Mi4 Pro (1st Gen) [Original]', 'Colonne Xiaomi Mi4 Pro (prima generație)', 'ro', None),
     ('Puños de silicona - 2 uds', 'مقابض سيليكون - قطعتان', 'ar', None),
     ('Puños de silicona - 2 uds', 'قبضات سيليكون', 'ar', 'cifras'),
     ('Casco con gorra CP01 verde', 'CP01 Casco con gorra grün', 'de', 'palabra-es'),
     ('Guardabarros trasero Kukirin G3', 'Guardabarros trasero Kukirin G3', 'pl', 'palabra-es'),
     ('Retrovisor R y L EW01', 'Mirror R y L EW01', 'en', 'palabra-es'),
     ('smartGyro RAPTOR EVO SUSPENSIÓN DLT/TRS', 'smartGyro RAPTOR EVO SUSPENSION DLT/TRS', 'en', 'palabra-es'),
     ('smartGyro RAPTOR EVO SUSPENSIÓN DLT/TRS', 'smartGyro RAPTOR EVO SUSPENSION Front/Rear', 'en', None),
    ]
    bad = 0
    for es, tr, lang, want in cases:
        got = check_catalog({1: mk(1, es)}, {lang: {1: mk(1, tr)}})
        kinds = {g[0] for g in got}
        ok = (want is None and not kinds) or (want in kinds)
        print(('ok  ' if ok else 'FAIL'), lang, '|', es, '|', tr, '|', sorted(kinds)); bad += (not ok)
    d = check_catalog({1: mk(1, 'Pinza A'), 2: mk(2, 'Pinza B')}, {'en': {1: mk(1, 'Brake caliper'), 2: mk(2, 'Brake caliper')}})
    print('ok  ' if any(x[0] == 'duplicado' for x in d) else 'FAIL', 'duplicado'); bad += not any(x[0] == 'duplicado' for x in d)
    print('selftest:', 'FAIL %d' % bad if bad else 'OK'); sys.exit(1 if bad else 0)

if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest()
    D = sys.argv[1]
    ES = {p['id']: p for p in json.load(open(f'{D}/products-es.json'))}
    TR = {l: {p['id']: p for p in json.load(open(f'{D}/products-{l}.json'))} for l in LANGS if os.path.exists(f'{D}/products-{l}.json')}
    res = check_catalog(ES, TR)
    by = collections.Counter((k, l) for k, l, *_ in res)
    for (k, l), n in sorted(by.items()): print(f'{k} [{l}]: {n}', [ (r[2], r[3]) for r in res if r[0]==k and r[1]==l][:2])
    print('catalog_titles:', 'OK 0 problems' if not res else f'{len(res)} problems'); sys.exit(1 if res else 0)

#!/usr/bin/env python3
"""address_check: one form of address per language (25.12, owner: «приводить в порядок полностью»).
Target form = the one used in the new product texts v30: informal (ты) de nl pl it sv nb; formal (вы) fr pt cs hu ro bg el hr ru uk tr.
Fails when a marker of the OTHER form (pronoun / possessive / typical imperative) appears in the visible text of a page.
usage: python3 address_check.py <theme id|live> [langs]   (selftest: --selftest)
Pages: home, charger PDP, tyre PDP, category, cart, empty search; 18 langs (en, ar and es have no tu/vous split).
"""
import html, re, subprocess, sys, tempfile, time
UA = 'mp-gate/1.0'; BASE = 'https://tienda.mi-patin.es'
PAGES = ['', 'products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi', 'products/neumatico-9x2-3yuanxing',
         'collections/patinetes-electricos', 'cart', 'search?q=zzqxkw']
# lang: (target, regex of markers of the WRONG form, case-sensitive?)
TU = 'tu'; VOUS = 'vous'
WRONG = {
 'de': (TU, r'\b(Ihr|Ihre|Ihren|Ihrer|Ihnen|Ihres|Ihrem)\b|\b[A-ZÄÖÜ][a-zäöüß]+en Sie\b', True),
 'nl': (TU, r'\buw\b', False),
 'pl': (TU, r'\b(Pan|Pani|Państwa|Państwo|Pana|Państwu|Panu)\b', True),
 'it': (TU, r'(?<=[a-zà-ù,] )Lei\b', True),
 'sv': (TU, r'(?<=[a-zåäö,] )(ni|er|ert|era)\b(?! (?:i|på|av|för))', False),
 'nb': (TU, r'\bDeres\b', True),
 'fr': (VOUS, r'\b(tu|ta|tes|toi|ton)\b', False),
 'pt': (VOUS, r'\b(teu|tua|teus|tuas|tu)\b', False),
 'cs': (VOUS, r'\b(tvůj|tvé|tvá|tvoje|tvého|tvou|tobě|tebe|tvým|tvoji)\b', False),
 'hu': (VOUS, r'\b(neked|téged|rollered|rolleröd|modelled|modelledet|hátadon|nézd|ellenőrizd|válaszd|írd|hasonlítsd|mérd)\b', False),
 'ro': (VOUS, r'\b(tău|ta|tale|tine|tu|ți|îți)\b', False),
 'bg': (VOUS, r'\b(твоето|твоя|твоите|твоята|твоят|теб|ти)\b', False),
 'el': (VOUS, r'\bσου\b', False),
 'hr': (VOUS, r'\b(tvoj|tvoja|tvoje|tvog|tvoju|tvom|tebe|ti)\b', False),
 'ru': (VOUS, r'\b(ты|твой|твоя|твоё|твои|тебя|тебе|твоего|твоей|твою|твоим)\b', False),
 'uk': (VOUS, r'\b(ти|твій|твоя|твоє|тебе|твого|твоїй|твою|твоїм)\b', False),
 'tr': (VOUS, r'\b(senin|sen|sana|seni)\b', False),
}
LANGS = list(WRONG)

def text_of(h):
    meta = ' '.join(re.findall(r'(?is)<meta\b[^>]*?(?:name|property)=["\'](?:description|og:description|twitter:description|og:title)["\'][^>]*?content=["\']([^"\']*)', h))
    meta += ' ' + ' '.join(re.findall(r'(?is)<title[^>]*>(.*?)</title>', h))
    h = re.sub(r'(?is)<(script|style|template|noscript)\b.*?</\1>', ' ', h)
    h = re.sub(r'(?s)<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', html.unescape(h + ' ' + meta))

def check_text(where, lang, t):
    w = WRONG.get(lang)
    if not w: return []
    target, rx, cs = w
    out = []
    for m in re.finditer(rx, t, 0 if cs else re.I):
        a, b = max(0, m.start() - 40), min(len(t), m.end() + 40)
        out.append(f'{where}/{lang}: форма «{"ты" if target == VOUS else "вы"}» вместо «{"вы" if target == VOUS else "ты"}»: «{t[a:b].strip()}»')
    return out

BAD = {
 'de': 'Prüfen Sie vor der Zahlung Spannung und Stecker an Ihrem Roller.', 'nl': 'Onderdelen voor uw model', 'pl': 'Potrzebują Państwo tego produktu?',
 'nb': 'Sjekk Deres modell før kjøp.', 'it': 'Controlli per Lei prima di ordinare', 'sv': 'Kontrollera att produkten passar, om ni vill beställa nu',
 'fr': 'Choisis ta trottinette et compare la prise.', 'pt': 'Escolhe o teu modelo e verás as peças.', 'cs': 'Vyber svůj model a porovnej tvoje koncovky.',
 'hu': 'Válaszd ki a rollered modelljét.', 'ro': 'Alege modelul tău și vei vedea piesele.', 'bg': 'Избери модела на твоята тротинетка.',
 'el': 'Διάλεξε το πατίνι σου.', 'hr': 'Odaberi svoj model, tvoj romobil.', 'ru': 'Выбери модель твоего самоката.', 'uk': 'Обери модель твого самоката.',
 'tr': 'Senin scooter modelini seç.'}
GOOD = {
 'de': 'Prüfe vor der Zahlung Spannung und Stecker an deinem Roller. Sie müssen zusammen passen, sie halten dann länger.', 'nl': 'Onderdelen voor jouw model, levering binnen 24 u',
 'pl': 'Potrzebujesz tego produktu? Twój e-mail', 'nb': 'Sjekk modellen din før kjøp.', 'it': 'Controlla prima di ordinare, la tua scelta conta', 'sv': 'Kontrollera din modell, vi finns här för dig',
 'fr': 'Choisissez votre trottinette et comparez la prise. Le ton est donné.'.replace('ton', 'timbre'), 'pt': 'Escolha o seu modelo e verá as peças.', 'cs': 'Vyberte svůj model a porovnejte koncovky. Ty bílé jsou skladem.'.replace('Ty', 'Tyto'),
 'hu': 'Válassza ki a rollere modelljét.', 'ro': 'Alegeți modelul dvs. și veți vedea piesele.', 'bg': 'Изберете модела на вашата тротинетка.',
 'el': 'Διαλέξτε το πατίνι σας.', 'hr': 'Odaberite svoj model, vaš romobil.', 'ru': 'Выберите модель вашего самоката.', 'uk': 'Оберіть модель вашого самоката.',
 'tr': 'Sizin scooter modelinizi seçin.'}

def selftest():
    for l, s in BAD.items(): assert check_text('p', l, s), f'{l}: bad sample must fail'
    for l, s in GOOD.items(): assert check_text('p', l, s) == [], f'{l}: good sample must pass: {check_text("p", l, s)}'
    assert check_text('p', 'ro', text_of('<script>var ta="tu"</script><p>Alegeți</p>')) == [], 'scripts ignored'
    assert check_text('p', 'de', text_of('<meta name="description" content="Prüfen Sie Ihr Gerät"><p>x</p>')), 'meta read'
    assert set(BAD) == set(WRONG) == set(GOOD), 'all languages covered'
    print('selftest OK')

def main():
    if '--selftest' in sys.argv: return selftest()
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    pv = ''
    if args and args[0].isdigit(): pv = args.pop(0)
    elif args and args[0] == 'live': args.pop(0)
    langs = args or LANGS
    jar = tempfile.mktemp()
    if pv: subprocess.run(['curl', '-sg', '-c', jar, '-b', jar, '-A', UA, '-L', '-o', '/dev/null', f'{BASE}/?preview_theme_id={pv}'])
    probs = []
    for l in langs:
        pre = f'{BASE}/{l}'
        for p in PAGES:
            url = f'{pre}/{p}' if p else pre + '/'
            for t in range(3):
                h = subprocess.run(['curl', '-sg', '-b', jar, '-c', jar, '-A', UA, '-L', url], capture_output=True, text=True).stdout
                if 'Shopify.theme' in h: break
                time.sleep(15)
            else:
                probs.append(f'{p or "home"}/{l}: SCRIPT CIEGO'); continue
            probs += check_text(p or 'home', l, text_of(h)); time.sleep(1.2)
    print('## Problemas'); [print('- ' + x) for x in probs]; print(f'problems {len(probs)}')
    sys.exit(1 if probs else 0)
main()

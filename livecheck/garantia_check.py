#!/usr/bin/env python3
"""garantia_check: the word «legal» must not stand next to «3 años/years/…» (22.12, owner: «гарантия 3 года» without «законная»).
usage: python3 garantia_check.py <theme id|live> [langs]   (selftest: --selftest)
Pages: home, product (scooter + helmet), category, cart, 20 langs. Text only (scripts/styles/JSON-LD stripped).
Fails if a «legal» word of the language appears within 45 chars of the digit 3 (or Arabic-Indic ٣).
"""
import html, os, re, subprocess, sys, tempfile, time
UA = 'mp-gate/1.0'; BASE = 'https://tienda.mi-patin.es'
LANGS = 'es en de fr it pt nl el hr bg pl cs hu ro sv ru uk nb tr ar'.split()
PAGES = ['', 'products/patinete-niu-kqi-300p-es-bk', 'products/qido-urban-negro', 'collections/patinetes-electricos', 'cart']
LEGAL = {
 'es': 'legal', 'en': 'legal|statutory', 'de': 'gesetzlich|Gewährleistung', 'fr': 'légale?s?', 'it': 'legale', 'pt': 'legal', 'nl': 'wettelijk',
 'el': 'νόμιμ|νομικ', 'hr': 'zakonsk', 'bg': 'законн', 'pl': 'ustawow', 'cs': 'zákonn', 'hu': 'jogszabályi|törvényes', 'ro': 'legală|legal',
 'sv': 'lagstadgad', 'ru': 'законн', 'uk': 'законн', 'nb': 'lovfestet|lovpålagt', 'tr': 'yasal', 'ar': 'قانوني|قانونية'}

def text_of(h):
    meta = ' '.join(re.findall(r'(?is)<meta\b[^>]*?(?:name|property)=["\'](?:description|og:description|twitter:description|og:title)["\'][^>]*?content=["\']([^"\']*)', h))
    meta += ' ' + ' '.join(re.findall(r'(?is)<title[^>]*>(.*?)</title>', h))
    h = re.sub(r'(?is)<(script|style|template|noscript)\b.*?</\1>', ' ', h)
    h = re.sub(r'(?s)<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', html.unescape(h + ' ' + meta))

def check_text(where, lang, t):
    out = []
    rx = LEGAL.get(lang)
    if not rx: return out
    for m in re.finditer(rx, t, re.I):
        a, b = max(0, m.start() - 45), min(len(t), m.end() + 45)
        ctx = t[a:b]
        if re.search(r'[3٣]', ctx): out.append(f'{where}/{lang}: «{ctx.strip()}»')
    return out

def selftest():
    assert check_text('p', 'es', 'Envío rápido y 3 años de garantía legal.'), 'must fail'
    assert check_text('p', 'de', '3 Jahre gesetzliche Gewährleistung'), 'must fail'
    assert check_text('p', 'ru', 'Быстрая доставка и законная гарантия 3 года.'), 'must fail'
    assert check_text('p', 'ar', 'ضمان قانوني لمدة 3 سنوات'), 'must fail'
    assert check_text('p', 'es', 'Envío rápido y 3 años de garantía.') == []
    assert check_text('p', 'de', '3 Jahre Garantie') == []
    assert check_text('p', 'fr', 'Garantie 3 ans pour tous les produits de la boutique en ligne, sans exception ni condition. Droit légal de rétractation') == [], 'far apart ok'
    assert check_text('p', 'ru', 'Гарантия 3 года') == []
    assert check_text('p', 'tr', text_of('<p>Yasal bildirim İletişim Kapat Scooter&#39;lar</p>')) == [], 'entity digit is not a 3'
    assert check_text('p', 'de', text_of('<meta name="description" content="mit App und 3 Jahren gesetzlicher Gewährleistung"><p>x</p>')), 'meta description must be read'
    assert check_text('p', 'de', text_of('<meta name="description" content="mit App und 3 Jahren Garantie"><p>x</p>')) == []
    # footer link «Garantía legal» (name of the legal page, no «3 años» next to it) is allowed (coordinator 23.12)
    assert check_text('p', 'es', 'Ayuda Envíos Devoluciones Garantía legal Preguntas frecuentes Contacto') == []
    assert check_text('p', 'de', 'Hilfe Versand Rücksendungen Gesetzliche Gewährleistung Häufige Fragen') == []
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
        pre = BASE if l == 'es' else f'{BASE}/{l}'
        for p in PAGES:
            url = f'{pre}/{p}'.rstrip('/') if p else pre + '/'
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

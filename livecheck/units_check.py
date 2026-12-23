#!/usr/bin/env python3
"""units_check: in ru, uk and ar the unit after a number in spec chips/tables must be Latin (V, A, Ah, mAh, W, Wh, mm, cm, m, kg, km, km/h, lm, in). 23.12 owner decision.
usage: python3 units_check.py <theme id|live> [langs]   (selftest: --selftest)
Reads the spec list items <li><span>label</span> <b>value</b> of PDPs (scooter, charger, tyre)."""
import html, re, subprocess, sys, tempfile, time
UA = 'mp-gate/1.0'; BASE = 'https://tienda.mi-patin.es'
LANGS = ['ru', 'uk', 'ar']
PAGES = ['products/patinete-niu-kqi-300p-es-bk', 'products/elektrosamokat-niu-kqi2-pro-es-gy', 'products/qido-urban-negro']
BAD = re.compile(r'[0-9٠-٩][0-9.,]*\s?(?:дюйм\w*|мАч|мАг|А·ч|А·год|Ач|Ах|лм|мм|см|кг|км/ч|км|Втч|Вт|В|А|м|М|بوصة|مم|سم|كم/س|كم|كغ|فولت|واط ساعة|واط|أمبير)(?![\w\u0400-\u04FF\u0600-\u06FF])')

def values(h):
    return [html.unescape(re.sub(r'<[^>]+>', '', v)).strip() for v in re.findall(r'(?is)<li><span>[^<]*</span>\s*<b>(.*?)</b>', h)]

def check_values(where, lang, vals):
    return [f'{where}/{lang}: «{v}»' for v in vals if BAD.search(v)]

def selftest():
    assert check_values('p', 'ru', ['300 Вт']), 'must fail'
    assert check_values('p', 'ru', ['25 км/ч']), 'must fail'
    assert check_values('p', 'uk', ['7,6 Ач']), 'must fail'
    assert check_values('p', 'ar', ['36 فولت']), 'must fail'
    assert check_values('p', 'ru', ['300 W', '25 km/h', '48 V', '7,6 Ah', 'Серый']) == []
    assert check_values('p', 'ar', ['36V', '10 in', 'أسود']) == []
    assert values('<ul><li><span>x</span> <b>300 Вт</b></li></ul>') == ['300 Вт']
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
        for p in PAGES:
            url = f'{BASE}/{l}/{p}'
            for t in range(3):
                h = subprocess.run(['curl', '-sg', '-b', jar, '-c', jar, '-A', UA, '-L', url], capture_output=True, text=True).stdout
                if 'Shopify.theme' in h: break
                time.sleep(15)
            else:
                probs.append(f'{p}/{l}: SCRIPT CIEGO'); continue
            probs += check_values(p, l, values(h)); time.sleep(1.2)
    print('## Problemas'); [print('- ' + x) for x in probs]; print(f'problems {len(probs)}')
    sys.exit(1 if probs else 0)
main()

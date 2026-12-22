#!/usr/bin/env python3
"""ar_equip_check: «Nuestra selección» block (helmet + reflective vest) on vehicle / helmet / vest product pages.
usage: PREVIEW=<theme id> python3 ar_equip_check.py [langs]   (selftest: ar_equip_check.py --selftest)
Fails if: block missing on a scooter page, «Liquid error», own type recommended (helmet page offering a helmet), card without price, untranslated heading in non-ES.
"""
import os, re, subprocess, sys, tempfile, time
UA = 'mp-gate/1.0'
BASE = 'https://tienda.mi-patin.es'
PAGES = {'patinete': 'products/patinete-niu-kqi2-pro-es-gy', 'casco': 'products/cp05-urban-negro-m', 'chaleco': 'products/chaleco-reflectante-ewrv004'}
LANGS = 'es en de fr it pt nl el hr bg pl cs hu ro sv ru uk nb tr ar'.split()

def check_html(kind, lang, h):
    out = []
    flat = h.replace('\n', ' ')
    if 'Liquid error' in flat: out.append('Liquid error')
    m = re.search(r'class="mp-equip".*?</div>\s*(?:<style|<script|<div class="mp-kit-|<product-recommendations|$)', flat, re.S)
    blk = re.search(r'class="mp-equip".*', flat)
    if not blk: return [f'{kind}/{lang}: bloque mp-equip ausente']
    blk = blk.group(0)[:6000]
    titles = re.findall(r'mp-kit__t">([^<]*)<', blk)
    if kind == 'patinete' and len(titles) < 2: out.append(f'{kind}/{lang}: menos de 2 productos ({len(titles)})')
    if kind == 'casco' and any('Casco' in t or 'casco' in t for t in titles): out.append(f'{kind}/{lang}: recomienda un casco en la página de un casco')
    if kind == 'chaleco' and any('haleco' in t for t in titles): out.append(f'{kind}/{lang}: recomienda un chaleco en la página de un chaleco')
    if not titles: out.append(f'{kind}/{lang}: sin tarjetas')
    if '<span class="mp-kit__p">' not in blk: out.append(f'{kind}/{lang}: tarjeta sin precio')
    hh = re.search(r'mp-equip__h"[^>]*>([^<]*)<', blk)
    if lang != 'es' and hh and hh.group(1).strip() == 'Nuestra selección': out.append(f'{kind}/{lang}: título sin traducir')
    return out

def selftest():
    good = '<div class="mp-equip"><h2 class="mp-equip__h" style="x">Our picks</h2><a class="mp-kit__t">Casco QIDO</a><a class="mp-kit__t">Chaleco</a><span class="mp-kit__p">10 €</span></div>'
    assert check_html('patinete', 'en', good) == [], check_html('patinete', 'en', good)
    assert check_html('patinete', 'en', '<div>nada</div>'), 'missing block must fail'
    assert check_html('casco', 'en', good.replace('Chaleco', 'Casco CP05')), 'helmet on helmet page must fail'
    assert check_html('patinete', 'de', good.replace('Our picks', 'Nuestra selección')), 'untranslated must fail'
    assert check_html('patinete', 'en', good + 'Liquid error: x'), 'liquid error must fail'
    print('selftest OK')

def main():
    if '--selftest' in sys.argv: return selftest()
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    pv = os.environ.get('PREVIEW', '').strip()
    if args and (args[0].isdigit() or args[0] == 'live'):
        pv = args.pop(0) if args[0].isdigit() else (args.pop(0) and '')
    langs = args or LANGS
    jar = tempfile.mktemp()
    if pv: subprocess.run(['curl', '-sg', '-c', jar, '-b', jar, '-A', UA, '-L', '-o', '/dev/null', f'{BASE}/?preview_theme_id={pv}'])
    probs = []
    for kind, path in PAGES.items():
        for l in langs:
            url = f'{BASE}/{path}' if l == 'es' else f'{BASE}/{l}/{path}'
            for t in range(3):
                h = subprocess.run(['curl', '-sg', '-b', jar, '-c', jar, '-A', UA, '-L', url], capture_output=True, text=True).stdout
                if 'Shopify.theme' in h: break
                time.sleep(15)
            else:
                probs.append(f'{kind}/{l}: SCRIPT CIEGO (sin Shopify.theme)'); continue
            probs += check_html(kind, l, h); time.sleep(1.2)
    print('## Problemas'); [print('- ' + p) for p in probs]; print(f'problems {len(probs)}')
    sys.exit(1 if probs else 0)
main()

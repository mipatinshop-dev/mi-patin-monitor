#!/usr/bin/env python3
"""25.12 «- Compatible: …» / «- Incluye: …» glued INSIDE another <li> (v4 pipeline defect, 117 products x 20 langs).
fix(set_dir) splits them into their own <li>; find(set_dir) lists remaining ones (used as check_all rule «li_pegado»). Selftest: li_glue.py --selftest"""
import re, json, sys, os
LAB = {'es': ['Compatible', 'Incluye'], 'en': ['Compatible', 'Compatible with', 'Includes'], 'de': ['Kompatibel', 'Kompatibel mit', 'Enthalten'],
 'fr': ['Compatible', 'Inclut'], 'it': ['Compatibile', 'Compatibile con', 'Include'], 'pt': ['Compatível', 'Inclui'], 'pl': ['Kompatybilność', 'Kompatybilne', 'Kompatybilne z', 'W zestawie'],
 'nl': ['Compatibel', 'Inclusief'], 'el': ['Συμβατότητα', 'Συμβατό με', 'Περιλαμβάνει'], 'hr': ['Kompatibilno', 'Kompatibilno s', 'Uključuje'], 'bg': ['Съвместимост', 'Съвместимо с', 'Включва'],
 'cs': ['Kompatibilita', 'Obsahuje'], 'hu': ['Kompatibilitás', 'Tartalma'], 'ro': ['Compatibil', 'Include'], 'sv': ['Kompatibel', 'Ingår'], 'ru': ['Совместимость', 'В комплекте'],
 'uk': ['Сумісність', 'Сумісний', 'У комплекті'], 'nb': ['Kompatibel', 'Inkluderer'], 'tr': ['Uyumlu', 'İçerik'], 'ar': ['متوافق', 'يتضمن']}
def rx(l): return re.compile(r'[ \t]*\n?[ \t]*- (?=(?:' + '|'.join(re.escape(x) for x in sorted(LAB[l], key=len, reverse=True)) + r')[ ]?:)')
def fix_body(l, h):
    out = []; pos = 0; R = rx(l)
    for m in R.finditer(h):
        pre = h[:m.start()]
        if pre.rfind('<li>') > pre.rfind('</li>'):
            out.append(h[pos:m.start()] + '</li>\n<li>'); pos = m.end()
        elif '<ul' in h and h.find('<ul') > m.start():   # glued inside the intro paragraph (before the list): own paragraph
            out.append(h[pos:m.start()] + '\n\n'); pos = m.end()
    out.append(h[pos:]); return ''.join(out)
def find_body(l, h):
    n = 0
    for m in rx(l).finditer(h):
        pre = h[:m.start()]
        if pre.rfind('<li>') > pre.rfind('</li>') or ('<ul' in h and h.find('<ul') > m.start()): n += 1
    return n
def fix(d):
    n = 0
    for l in LAB:
        f = f'{d}/products-{l}.json'
        if not os.path.exists(f): continue
        P = json.load(open(f))
        for p in P:
            t = fix_body(l, p['body_html'])
            if t != p['body_html']: p['body_html'] = t; n += 1
        json.dump(P, open(f, 'w'), ensure_ascii=False)
    return n
def find(d):
    r = {}
    for l in LAB:
        f = f'{d}/products-{l}.json'
        if os.path.exists(f): r[l] = [(p['id'], find_body(l, p['body_html'])) for p in json.load(open(f)) if find_body(l, p['body_html'])]
    return r
def selftest():
    bad = '<ul><li>Cómodo: suave.\n- Compatible: Ninebot G30. - Incluye: 1x Caja</li></ul>'
    assert find_body('es', bad) == 2
    g = fix_body('es', bad); assert g == '<ul><li>Cómodo: suave.</li>\n<li>Compatible: Ninebot G30.</li>\n<li>Incluye: 1x Caja</li></ul>', g
    assert find_body('es', g) == 0 and fix_body('es', g) == g
    ok = '<ul><li>Uno - Compatible</li><li>Compatible: X</li></ul>'; assert find_body('es', ok) == 0   # «- Compatible» without colon, other li: untouched
    assert find_body('de', '<li>x. - Kompatibel: Y</li>') == 1
    print('selftest OK')
if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest()
    else: print('fixed', fix(sys.argv[1]))

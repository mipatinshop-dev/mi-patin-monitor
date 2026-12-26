#!/usr/bin/env python3
"""tr_hold_check: theme translations must hold after copying/publishing a theme.

Why: a duplicated theme does NOT reliably carry data-only keys (shopify.checkout.*,
customer_accounts.*, shopify.page_titles.*) registered on the source (26.12: bd lost
the ro cart title and fell back to 'tau').

Usage:
  tr_hold_check.py EXPORT.json SAVED_DIR      compare (exit 1 on any missing/changed key)
  tr_hold_check.py --selftest

EXPORT.json = result of the Shopify GraphQL query
  { translatableResource(resourceId:"gid://shopify/OnlineStoreTheme/<id>"){ translations(locale:"<loc>"){ key value } } }
saved to a file, one file per language, named EXPORT_<loc>.json (or a single file when
SAVED_DIR holds only one <loc>.tsv). SAVED_DIR holds <loc>.tsv (key<TAB>value), the saved
reference per language (17 languages: es en pt-PT fr de it nl el hr bg pl cs hu ro sv ru uk).
Usage with several languages: tr_hold_check.py --dir EXPORT_DIR SAVED_DIR  (EXPORT_DIR/<loc>.json).
"""
import json, sys, os

def load_export(path):
    d = json.load(open(path, encoding='utf-8'))
    tr = d['data']['translatableResource']['translations']
    return {t['key']: t['value'] for t in tr}

def load_saved(path):
    out = {}
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if '\t' in ln:
            k, v = ln.split('\t', 1)
            out[k] = v
    return out

def compare(saved, live):
    miss = [k for k in saved if k not in live]
    diff = [k for k in saved if k in live and live[k] != saved[k]]
    return miss, diff

def selftest():
    s = {'a': 'x', 'b': 'y'}
    bad = 0
    for live, want in (({'a': 'x', 'b': 'y', 'c': 'z'}, 0), ({'a': 'x'}, 1), ({'a': 'x', 'b': 'Z'}, 1)):
        m, d = compare(s, live)
        if (len(m) + len(d) > 0) != bool(want):
            bad += 1; print('FALLO', live)
    print(f'tr_hold selftest: 3 casos, {bad} fallos'); return 1 if bad else 0

def main(a):
    if a and a[0] == '--selftest': return selftest()
    if len(a) == 3 and a[0] == '--dir':
        pairs = [(os.path.splitext(f)[0], os.path.join(a[1], f), os.path.join(a[2], os.path.splitext(f)[0] + '.tsv'))
                 for f in sorted(os.listdir(a[1])) if f.endswith('.json')]
    elif len(a) == 2 and os.path.isfile(a[0]):
        loc = os.path.splitext(os.path.basename(a[0]))[0].split('_')[-1]
        pairs = [(loc, a[0], os.path.join(a[1], loc + '.tsv'))]
    else:
        print(__doc__); return 2
    total = 0
    for loc, ex, sv in pairs:
        if not os.path.isfile(sv): print(f'· {loc}: sin referencia guardada'); continue
        m, d = compare(load_saved(sv), load_export(ex))
        print(f'· {loc}: {len(m)} faltan, {len(d)} cambiadas')
        for k in (m + d)[:5]: print('   ', k)
        total += len(m) + len(d)
    print(f'## Traducciones del tema ({total})'); return 1 if total else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

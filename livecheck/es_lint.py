#!/usr/bin/env python3
"""25.12 lint of the SPANISH source (and brand/model case in all languages).
Usage: es_lint.py <snapdir> [out.json] | --selftest
 case_brand   token with digit/inner capital or following a model token written in a minority casing vs the catalogue majority («kukirin», «Zt3 pro»)
 de_el        «de el» (must be «del») 
 accent_lost  Spanish word without the accent whose accented form dominates the Spanish corpus («Guia», «mastil»)
 gender_adj   «amarillo» etc. is NOT checked here (context needed)"""
import json, re, sys, os, collections, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strict_frag as S
def strip(w): return ''.join(c for c in unicodedata.normalize('NFD', w) if unicodedata.category(c) != 'Mn')
TOK = re.compile(r"(?<![A-Za-z0-9ÁÉÍÓÚáéíóúñÑüÜ])([A-Za-zÁÉÍÓÚáéíóúñÑüÜ0-9][A-Za-zÁÉÍÓÚáéíóúñÑüÜ0-9+]*)(?![A-Za-z0-9ÁÉÍÓÚáéíóúñÑüÜ])")
MODELWORDS = {'pro', 'max', 'lite', 'plus', 'mini', 'ultra', 'air', 'sport', 'eco', 'evo', 'xl', 'ii', 'iii'}
def fields(p): return [('T', p['title']), ('B', S.txt(p['body_html']))]
def lint(ES, others=None):
    cnt = collections.defaultdict(collections.Counter)      # lower -> casing -> n (model-like tokens only)
    low = collections.Counter(); allw = collections.Counter()
    def modellike(toks, i):
        w = toks[i]
        if re.search(r'\d', w) and re.search(r'[A-Za-z]', w): return True
        if re.search(r'[a-z][A-Z]', w): return True                      # KuKirin, smartGyro
        if w.lower() in MODELWORDS and i > 0 and re.search(r'\d', toks[i - 1]): return True   # «Zt3 pro»
        return False
    docs = []
    for p in ES:
        for f, t in fields(p):
            toks = [m.group(1) for m in TOK.finditer(t)]
            docs.append((str(p['id']), f, toks))
            for w in toks: allw[w] += 1
            for i, w in enumerate(toks):
                if modellike(toks, i): cnt[w.lower()][w] += 1
    canon = {}
    for lw, c in cnt.items():
        # canonical = most frequent casing; for words after a model token prefer capitalised (Pro)
        w, n = c.most_common(1)[0]; tot = sum(c.values())
        if tot >= 3 and n / tot >= 0.8 and len(c) > 1: canon[lw] = w
    out = []
    for i, f, toks in docs:
        for k, w in enumerate(toks):
            lw = w.lower()
            if lw in canon and w != canon[lw] and modellike(toks, k): out.append((i, f, 'case_brand', w, canon[lw]))
    # brand words with inner capital typed all-lowercase / Capitalised: kukirin -> KuKirin
    camel = {w.lower(): w for w, n in allw.items() if re.search(r'[a-z][A-Z]', w) and n >= 5}
    for i, f, toks in docs:
        for w in toks:
            if w.lower() in camel and w != camel[w.lower()] and not re.search(r'[a-z][A-Z]', w): out.append((i, f, 'case_brand', w, camel[w.lower()]))
    for p in ES:
        for f, t in fields(p):
            for m in re.finditer(r'(?i)\bde el\b', t): out.append((str(p['id']), f, 'de_el', m.group(0), 'del'))
    acc = collections.defaultdict(collections.Counter)
    for w, n in allw.items():
        if w.islower() or w[0].isupper(): acc[strip(w.lower())][w.lower()] += n
    bad = {}
    for k, c in acc.items():
        (w1, n1) = c.most_common(1)[0]
        if n1 >= 5 and strip(w1) != w1:
            for w2, n2 in c.items():
                if w2 == strip(w2) and w2 != w1 and n2 * 10 <= n1: bad[w2] = w1
    for i, f, toks in docs:
        for w in toks:
            if w.lower() in bad and not re.search(r'\d', w): out.append((i, f, 'accent_lost', w, bad[w.lower()]))
    return sorted(set(out))
def main():
    a = sys.argv[1:]
    if '--selftest' in a: return selftest()
    ES = json.load(open(os.path.join(a[0], 'products-es.json'))); r = lint(ES)
    print(len(r), collections.Counter(x[2] for x in r))
    if len(a) > 1: json.dump([dict(id=x[0], field=x[1], kind=x[2], frag=x[3], fix=x[4]) for x in r], open(a[1], 'w'), ensure_ascii=False, indent=0)
def selftest():
    mk = lambda i, t, b: {'id': i, 'title': t, 'body_html': b}
    ES = [mk(str(n), 'Luz Ninebot ZT3 Pro', '<p>Compatible con KuKirin G2 Pro y guía del patinete.</p>') for n in range(6)]
    ES += [mk('90', 'Luz Ninebot Zt3 pro', '<p>Guia para kukirin G2 pro, rueda de el patinete. La guía es guía y guía y guía y guía.</p>')]
    r = lint(ES); kinds = {(x[2], x[3]) for x in r}
    for need in [('case_brand', 'Zt3'), ('case_brand', 'pro'), ('case_brand', 'kukirin'), ('de_el', 'de el'), ('accent_lost', 'Guia')]: assert need in kinds, (need, kinds)
    assert not [x for x in r if x[0] != '90'], r
    print('selftest OK')
if __name__ == '__main__': main()

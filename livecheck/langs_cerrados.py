#!/usr/bin/env python3
"""Idiomas ocultos (24 idiomas -> 17): las URLs antiguas /ar /tr /nb no pueden dar 404 (solo lectura, 1 petición/3 s).
Pasa si cada URL acaba en 200 (tras seguir redirecciones) y NO es una página de error.
uso: python3 langs_cerrados.py            LOCS=ar,tr,nb  PATHS=/,/collections/ruedas
     python3 langs_cerrados.py --selftest
código: 0 bien, 1 problemas, 2 a ciegas (429/challenge)."""
import os, sys, time, urllib.request, urllib.error
BASE = os.environ.get('STORE') or 'https://tienda.mi-patin.es'
UA = 'mp-livecheck/1.1'

def judge(url, status, final, body):
    if status in (429, 403) or (body and 'Just a moment' in body[:3000]):
        return 'BLIND'
    if status != 200:
        return f'{url}: HTTP {status} (esperado 200 tras redirección)'
    if body and ('<title>404' in body[:3000] or 'Página no encontrada' in body[:5000]):
        return f'{url}: página de error 404 en {final}'
    return ''

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, r.geturl(), r.read(20000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, url, ''

def selftest():
    bad = 0
    for args, want in [(('u', 404, 'u', ''), 'HTTP 404'), (('u', 200, 'u', '<title>404 Not Found'), '404'),
                       (('u', 200, 'u', '<title>Home'), ''), (('u', 429, 'u', ''), 'BLIND')]:
        got = judge(*args)
        ok = (got == want) if want in ('', 'BLIND') else (want in got)
        if not ok: bad += 1; print('selftest FALLO', args, got)
    print(f'langs_cerrados selftest: 4 casos, {bad} fallos'); return 1 if bad else 0

def main():
    locs = [x for x in os.environ.get('LOCS', 'ar,tr,nb').split(',') if x]
    paths = [x for x in os.environ.get('PATHS', '/,/collections/ruedas,/collections/frenos,/pages/envios').split(',') if x]
    probs, blind = [], 0
    for l in locs:
        for p in paths:
            u = f'{BASE}/{l}{p if p != "/" else ""}'
            st, fin, body = fetch(u); time.sleep(3)
            j = judge(u, st, fin, body)
            if j == 'BLIND': blind += 1
            elif j: probs.append(j)
            print(('OK  ' if not j else 'MAL ') + u, st, fin)
    for x in probs: print('PROBLEMA', x)
    print(f'{len(probs)} problemas, {blind} a ciegas')
    return 1 if probs else (2 if blind else 0)

if __name__ == '__main__':
    sys.exit(selftest() if '--selftest' in sys.argv else main())

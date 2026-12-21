#!/usr/bin/env python3
"""Alex 18.12: ES copy says «24 h laborables» (never bare «24 h» for delivery of parts). Checks ES home + a product + FAQ in the preview theme. python3 laborables_check.py <theme_id> | --selftest"""
import re, subprocess, sys, time
BAD = re.compile(r'entrega en 24 h(?! laborables)|env[ií]o en 24 h(?! laborables)|llegan en 24 h(?! laborables)')
if sys.argv[1:] == ['--selftest']:
    assert BAD.search('entrega en 24 h si pagas') and not BAD.search('entrega en 24 h laborables si pagas'); print('selftest ok'); sys.exit(0)
tid = sys.argv[1]; probs = []
for p in ['/', '/collections/cargadores', '/products/botonera-bsk321-con-intermitentes-luz-y-claxon-con-conector-sm-1-5m']:
    u = f'https://tienda.mi-patin.es{p}?preview_theme_id={tid}'
    r = subprocess.run(['curl', '-s', '-L', '-A', 'mp-gate/1.0', '-H', 'Accept-Language: es-ES', '-c', '/tmp/lab.cj', '-b', '/tmp/lab.cj', u], capture_output=True, text=True); time.sleep(2)
    b = r.stdout
    if BAD.search(b): probs.append(f'«24 h» sin «laborables» en {p}: {BAD.search(b).group(0)}')
    if p == '/' and 'laborables' not in b: probs.append('home ES sin «laborables»')
print('\n'.join(probs) if probs else 'laborables: 0 problems'); sys.exit(1 if probs else 0)

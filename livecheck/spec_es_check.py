#!/usr/bin/env python3
"""21.12 audit: ES spec chips must not show English orientation words (Left/Right/Front/Rear). Samples ES products whose title has izquierd/derech/delanter/traser.
python3 spec_es_check.py <theme_id> [products-es.json] | --selftest"""
import json, re, subprocess, sys, time
BAD = re.compile(r'\b(Left|Right|Front|Rear)\b|\d\.\d+ (in|V|A|Ah|m)\b|Tube type')   # 24.12 ES-10: decimal point / «in» / English value in ES chips
def chips(html):
    m = re.search(r'mp-key__chips.{0,3000}?</ul>', html, re.S)
    return re.findall(r'<span>([^<]*)</span> <b>([^<]*)</b>', m.group(0)) if m else []
if sys.argv[1:] == ['--selftest']:
    assert any(BAD.search(v) for _, v in chips('<ul class="mp-key__chips"><li><span>Posición</span> <b>Left, Trasera</b></li></ul>'))
    assert any(BAD.search(v) for _, v in chips('<ul class="mp-key__chips"><li><span>Diámetro</span> <b>6.1 in</b></li></ul>'))
    assert not any(BAD.search(v) for _, v in chips('<ul class="mp-key__chips"><li><span>Posición</span> <b>Izquierda, Trasera</b></li><li><span>D</span> <b>6,1 pulgadas</b></li></ul>')); print('selftest ok'); sys.exit(0)
tid = sys.argv[1]; src = sys.argv[2] if len(sys.argv) > 2 else '/mnt/project-files/mi-patin/audit/catalog-1220/products-es.json'
P = [p for p in json.load(open(src)) if re.search(r'izquierd|derech|delanter|traser|neum[aá]tico|cargador|llanta|rueda', p['title'], re.I)]
P = P[::max(1, len(P) // 40)][:40]; probs = []
for p in P:
    r = subprocess.run(['curl', '-s', '-L', '-A', 'mp-gate/1.0', '-H', 'Accept-Language: es-ES', '-c', '/tmp/spec.cj', '-b', '/tmp/spec.cj', f'https://tienda.mi-patin.es/products/{p["handle"]}?preview_theme_id={tid}'], capture_output=True, text=True); time.sleep(2)
    for k, v in chips(r.stdout):
        if BAD.search(v): probs.append(f'{p["handle"]}: «{k}: {v}» en inglés')
print('\n'.join(probs) if probs else 'spec_es: 0 problems'); sys.exit(1 if probs else 0)

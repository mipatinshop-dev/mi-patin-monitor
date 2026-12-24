#!/usr/bin/env python3
"""Charger output voltage vs the BATTERY of every model it is listed for (modelo: tags), table = audit/cargadores-baterias/tabla-modelo-voltios-1224.json
(model -> nominal V list + source url; filled by the shop-errors thread). Rule (owner thread 24.12):
 A carga_sobre_bateria : charger output > full-charge voltage of the model's battery (cells = round(V/3.65), 4.2 V per cell, +1.5 V tolerance) and the table row has a source url -> hide (mp-oculto) + question to eWheel
 B carga_sin_fuente    : model has no source in the table -> list only, never hide
Active chargers only (tag mp-oculto skipped). usage: cargadores_tabla.py products-es.json [tabla.json] | --selftest ; exit 1 if any A."""
import json, re, sys, os
def N(s): return re.sub(r'[^a-z0-9]', '', s.lower())
OUT = [25.2, 29.4, 42, 54.6, 58.8, 63, 67.2, 84]
def out_volt(t):
    m = re.search(r'salida\s*([\d.,]+)\s*v', t, re.I) or re.search(r'(?<![\d.,])([\d]+[.,]\d+|\d{2})\s*v\b', t, re.I)
    if not m: return None
    o = float(m.group(1).replace(',', '.'))
    return o if any(abs(o - x) <= 1.6 for x in OUT) or 'salida' in m.group(0).lower() else None
def max_charge(v): return round(v / 3.65) * 4.2
def check(P, table):
    T = {N(r['modelo']): r for r in table}; A = []; B = []
    for p in P:
        tg = p.get('tags') or []
        if 'tipo:cargadores' not in tg or 'mp-oculto' in tg: continue
        o = out_volt(p['title'])
        if not o: continue
        sku = p['variants'][0].get('sku') if p.get('variants') else ''
        for t in tg:
            if not t.startswith('modelo:'): continue
            r = T.get(N(t[7:]))
            if not r or not r.get('v') or not r.get('url'): B.append((p['id'], sku, t[7:], 'sin fuente')); continue
            for v in r['v']:
                if o > max_charge(v) + 1.5: A.append((p['id'], sku, t[7:], f'charger {o} V > full charge {max_charge(v):.1f} V of the {v} V battery ({r["url"][:60]})')); break
    return A, B
def selftest():
    P = lambda t, m: [dict(id=1, title=t, tags=['tipo:cargadores', 'modelo:' + m], variants=[dict(sku='S')])]
    tab = [dict(modelo='Cecotec Bongo Serie S', v=[36], url='http://x'), dict(modelo='Ninebot MAX G3 E', v=[46.8], url='http://x'), dict(modelo='Dualtron Speedway 5', v=[59.2], url='http://x'), dict(modelo='Kaabo X', v=None, url='')]
    assert check(P('Cargador 48v (salida 54,6v) 2A', 'Cecotec Bongo Serie S'), tab)[0]
    assert not check(P('Cargador 48v (salida 54,6v) 2A', 'Ninebot MAX G3 E'), tab)[0]
    assert not check(P('Cargador premium 60v (salida 66,4v) 2A', 'Dualtron Speedway 5'), tab)[0]
    a, b = check(P('Cargador 48v (salida 54,6v) 2A', 'Kaabo X'), tab); assert not a and b
    hid = P('Cargador 48v (salida 54,6v) 2A', 'Cecotec Bongo Serie S'); hid[0]['tags'].append('mp-oculto'); assert check(hid, tab) == ([], [])
    assert not check(P('Cargador Xiaomi Mi3 36V 1,3A', 'Cecotec Bongo Serie S'), tab)[0]   # nominal only: output unknown, not judged
    print('selftest ok')
if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest(); sys.exit(0)
    tab = json.load(open(sys.argv[2] if len(sys.argv) > 2 else '/mnt/project-files/mi-patin/audit/cargadores-baterias/tabla-modelo-voltios-1224.json'))
    A, B = check(json.load(open(sys.argv[1])), tab)
    print('A carga_sobre_bateria:', len(A), '| B sin fuente:', len(B))
    for x in A[:20]: print('  A', *x)
    sys.exit(1 if A else 0)

#!/usr/bin/env python3
"""limites_envio.py — el dinero en los BORDES (auditoría nº 5, 24.12.2026), con carritos reales por la Storefront API, sin navegador y sin pedidos:
  1) umbral de envío gratis al céntimo (99,99 / 100,00 / 100,01 € …) en ES, Baleares, FR y PT;
  2) pedido mínimo al céntimo en MT, CY y TR (149,99 no se puede enviar, 150,00 sí);
  3) recargo de pedido pequeño (+2,12 € por debajo de 6,05 €) con los importes reales más cercanos al borde;
  4) Ceuta y Melilla cerradas;
  5) vehículo + recambio: un solo método = tarifa del vehículo (tabla eWheel) + paquetería del recambio si el carrito no llega al envío gratis;
  6) un código de descuento inexistente no cambia ni el subtotal ni el envío.
Los importes exactos se componen con productos reales (casi todos acaban en ,95; unos pocos en ,12 ,43 ,71… permiten el céntimo).
Uso: python3 limites_envio.py [OUT]   |   --selftest      salida 0 = bien, 1 = problemas, 2 = el script quedó ciego."""
import collections
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envio_paises import D, RECARGO, expected, judge, q  # noqa: E402

# (destino, céntimos buscados)
BORDES = [('ES', 9999), ('ES', 10000), ('ES', 10001), ('FR', 14999), ('FR', 15000), ('FR', 15001),
          ('ES-PM', 19999), ('ES-PM', 20000), ('ES-PM', 20001), ('PT', 9999), ('PT', 10000),
          ('MT', 14999), ('MT', 15000), ('CY', 29999), ('CY', 30000), ('TR', 14999), ('TR', 15000)]
CERRADOS = ['ES-CE', 'ES-ML', 'ES-GC']
CALLE = {'MT': 'Triq ir-Repubblika 58', 'CY': 'Ledra 100', 'TR': 'Istiklal Caddesi 100', 'FR': '10 Rue de Rivoli', 'ES-PM': 'Carrer de Sant Miquel 10'}
# tarifa eWheel de 1 vehículo (EUR): destino -> (patinete, bicicleta); None = eWheel no lo envía
VEHICULO = {'ES': (0, 0), 'PT': (0, 0), 'FR': (15, 60), 'DE': (15, 40), 'IT': (25, 80)}
CODIGO_FALSO = 'MP-NO-EXISTE-2026'


def resolver(precios, objetivo, tope=25):
    """precios = {céntimos: unidades disponibles}. Devuelve {céntimos: unidades} que suma EXACTAMENTE objetivo, o None."""
    dp = {0: (0, None, None)}
    for precio in sorted(precios, reverse=True):
        for _ in range(min(precios[precio], tope)):
            nuevo = {}
            for c, (n, _a, _b) in list(dp.items()):
                c2 = c + precio
                if c2 <= objetivo and (c2 not in dp or dp[c2][0] > n + 1) and (c2 not in nuevo or nuevo[c2][0] > n + 1):
                    nuevo[c2] = (n + 1, c, precio)
            if not nuevo:
                break
            dp.update(nuevo)
    if objetivo not in dp:
        return None
    res, c = collections.Counter(), objetivo
    while c:
        _n, prev, precio = dp[c]
        res[precio] += 1
        c = prev
    return dict(res)


def cercanos(precios, borde):
    """Importe real más alto por debajo del borde y más bajo en o por encima (céntimos), con 1–3 artículos baratos."""
    sumas = {0}
    baratos = sorted(p for p in precios if p < borde + 300)
    for _ in range(3):
        sumas |= {s + p for s in sumas for p in baratos if s + p < borde + 300}
    sumas.discard(0)
    bajo = max((s for s in sumas if s < borde), default=None)
    alto = min((s for s in sumas if s >= borde), default=None)
    return bajo, alto


def juzgar_vehiculo(key, clase, tarifa, opciones, paquete=0.0):
    """Carrito vehículo + recambio: exactamente 1 método y su precio = tarifa del vehículo + paquetería del recambio
    (paquete = tarifa de paquetería que toca por el subtotal del carrito; 0 si supera el umbral de envío gratis)."""
    if tarifa is not None:
        tarifa = round(tarifa + paquete, 2)
    got = ', '.join(f'«{t}» {p:.2f} €' for t, p in opciones) or 'ninguno'
    if tarifa is None:
        return '' if not opciones else f'{key} {clase}+recambio: eWheel no envía este vehículo aquí, pero hay método ({got})'
    if len(opciones) != 1:
        return f'{key} {clase}+recambio: {len(opciones)} métodos ({got}); esperado 1 de {tarifa:.2f} €'
    if abs(opciones[0][1] - tarifa) > 0.011:
        return f'{key} {clase}+recambio: envío {opciones[0][1]:.2f} €, esperado {tarifa:.2f} € ({got})'
    return ''


def juzgar_codigo(base, con):
    """base / con = (subtotal, total, opciones, [(código, aplicable)]). El código falso no debe cambiar nada ni figurar como aplicable."""
    out = []
    if any(ap for _c, ap in con[3]):
        out.append(f'el código inexistente «{CODIGO_FALSO}» figura como aplicable')
    if abs(base[0] - con[0]) > 0.001 or abs(base[1] - con[1]) > 0.001:
        out.append(f'el código inexistente cambia el importe: {base[0]:.2f}/{base[1]:.2f} € -> {con[0]:.2f}/{con[1]:.2f} €')
    if base[2] != con[2]:
        out.append(f'el código inexistente cambia el envío: {base[2]} -> {con[2]}')
    return out


def selftest():
    fails = 0

    def chk(name, cond):
        nonlocal fails
        if not cond:
            fails += 1
            print('SELFTEST FAIL', name)
    precios = {1271: 2, 1839: 1, 2054: 1, 2281: 2, 2895: 2, 3395: 1, 3495: 1, 4395: 1, 195: 4, 495: 4, 595: 2}
    for t in (9999, 10000, 10001):
        s = resolver(precios, t)
        chk(f'resolver {t}', s is not None and sum(k * v for k, v in s.items()) == t and all(v <= precios[k] for k, v in s.items()))
    chk('resolver imposible', resolver({495: 3, 595: 2}, 605) is None)
    chk('cercanos 6,05', cercanos({195: 4, 495: 4, 595: 2, 695: 1}, 605) == (595, 690))
    ES, MT = D['ES'], D['MT']
    env = lambda p: [('Envío estándar · 24 h laborables', p)]
    # borde del envío gratis: 99,99 paga, 100,00 y 100,01 gratis
    chk('99,99 paga', judge('ES', ES, 99.99, env(3.95)) == '')
    chk('99,99 gratis = fallo', judge('ES', ES, 99.99, env(0.0)) != '')
    chk('100,00 gratis', judge('ES', ES, 100.00, env(0.0)) == '')
    chk('100,00 cobrado = fallo (umbral en 100,01)', judge('ES', ES, 100.00, env(3.95)) != '')
    # borde del mínimo
    chk('MT 149,99 sin método', judge('MT', MT, 149.99, []) == '')
    chk('MT 149,99 con método = fallo', judge('MT', MT, 149.99, env(19.95)) != '')
    chk('MT 150,00 con método', judge('MT', MT, 150.00, env(19.95)) == '')
    chk('MT 150,00 sin método = fallo', judge('MT', MT, 150.00, []) != '')
    # recargo
    chk('5,95 con recargo', judge('ES', ES, 5.95, env(6.07)) == '')
    chk('5,95 sin recargo = fallo', judge('ES', ES, 5.95, env(3.95)) != '')
    chk('6,90 sin recargo', judge('ES', ES, 6.90, env(3.95)) == '')
    chk('6,90 con recargo = fallo', judge('ES', ES, 6.90, env(6.07)) != '')
    chk('expected borde recargo', expected(ES, 6.04) == 6.07 and expected(ES, 6.05) == 3.95)
    # vehículo + recambio
    chk('veh ok', juzgar_vehiculo('FR', 'patinete', 15, [('Envío', 15.0)]) == '')
    chk('veh gratis = fallo', juzgar_vehiculo('FR', 'patinete', 15, [('Envío', 0.0)]) != '')
    chk('veh precio de recambio = fallo', juzgar_vehiculo('FR', 'patinete', 15, [('Envío', 4.95)]) != '')
    chk('veh dos métodos = fallo', juzgar_vehiculo('FR', 'bicicleta', 60, [('A', 60.0), ('B', 4.95)]) != '')
    chk('veh + paquetería bajo el umbral', juzgar_vehiculo('IT', 'patinete', 25, [('Envío', 34.95)], 9.95) == '')
    chk('veh sin la paquetería = fallo', juzgar_vehiculo('IT', 'patinete', 25, [('Envío', 25.0)], 9.95) != '')
    chk('veh ES gratis', juzgar_vehiculo('ES', 'bicicleta', 0, [('Envío', 0.0)]) == '')
    # código falso
    b = (59.95, 63.90, [('E', 3.95)], [])
    chk('código ok', juzgar_codigo(b, (59.95, 63.90, [('E', 3.95)], [(CODIGO_FALSO, False)])) == [])
    chk('código aplicable = fallo', juzgar_codigo(b, (59.95, 63.90, [('E', 3.95)], [(CODIGO_FALSO, True)])) != [])
    chk('código baja el precio = fallo', juzgar_codigo(b, (49.95, 53.90, [('E', 3.95)], [(CODIGO_FALSO, False)])) != [])
    chk('código quita el envío = fallo', juzgar_codigo(b, (59.95, 59.95, [('E', 0.0)], [(CODIGO_FALSO, False)])) != [])
    print(f'limites_envio selftest: {"OK" if not fails else str(fails) + " fallos"}')
    return 1 if fails else 0


PQ = 'query($q:String!,$c:String){products(first:250,query:$q,after:$c){pageInfo{hasNextPage endCursor} nodes{handle tags variants(first:1){nodes{id availableForSale price{amount}}}}}}'


def catalogo():
    """[(id, céntimos, handle, clase)] de productos en venta; clase = 'patinete' | 'bicicleta' | ''."""
    out = []
    for qs in ('available_for_sale:true variants.price:<8', 'available_for_sale:true variants.price:>=8 variants.price:<20',
               'available_for_sale:true variants.price:>=20 variants.price:<60', 'available_for_sale:true variants.price:>=60 variants.price:<200',
               'available_for_sale:true tag:"tipo:patinetes"', 'available_for_sale:true tag:"tipo:bicicletas"'):
        cur = None
        for _ in range(3):
            p = ((q(PQ, {'q': qs, 'c': cur}).get('data') or {}).get('products')) or {}
            for n in p.get('nodes', []):
                v = n['variants']['nodes'][0]
                if v['availableForSale']:
                    clase = 'patinete' if 'tipo:patinetes' in n['tags'] else 'bicicleta' if 'tipo:bicicletas' in n['tags'] else ''
                    out.append((v['id'], round(float(v['price']['amount']) * 100), n['handle'], clase))
            if not (p.get('pageInfo') or {}).get('hasNextPage'):
                break
            cur = p['pageInfo']['endCursor']
    return out


M = ('mutation($i:CartInput!){cartCreate(input:$i){cart{cost{subtotalAmount{amount} totalAmount{amount}} discountCodes{code applicable} '
     'deliveryGroups(first:5){nodes{deliveryOptions{title estimatedCost{amount}}}}} userErrors{message code}}}')


def carrito(key, lineas, codigo=None, esperar=True):
    dest, cc = D[key], key.split('-')[0]
    addr = {'address1': CALLE.get(key, 'Calle Mayor 1'), 'city': dest[1], 'zip': dest[0], 'countryCode': cc, 'firstName': 'Prueba', 'lastName': 'Livecheck'}
    if dest[2]:
        addr['provinceCode'] = dest[2]
    inp = {'lines': [{'merchandiseId': i, 'quantity': n} for i, n in lineas], 'buyerIdentity': {'countryCode': cc},
           'delivery': {'addresses': [{'address': {'deliveryAddress': addr}, 'selected': True}]}}
    if codigo:
        inp['discountCodes'] = [codigo]
    c = None
    for _ in range(3):
        c = ((q(M, {'i': inp}).get('data') or {}).get('cartCreate') or {}).get('cart')
        if not c:
            return None
        opts = [(o['title'], float(o['estimatedCost']['amount'])) for g in c['deliveryGroups']['nodes'] for o in g['deliveryOptions']]
        if opts or not esperar:
            break
        time.sleep(4)
    return (float(c['cost']['subtotalAmount']['amount']), float(c['cost']['totalAmount']['amount']), opts,
            [(d['code'], d['applicable']) for d in c['discountCodes']])


def lineas_de(sol, por_precio):
    """{céntimos: unidades} -> [(id, 1)]: una unidad de productos distintos del mismo precio (si la API recorta una cantidad por stock, deja el carrito sin métodos)."""
    out = []
    for precio, n in sol.items():
        out += [(vid, 1) for vid in por_precio[precio][:n]]
    return out


def main():
    out_dir = next((a for a in sys.argv[1:] if not a.startswith('-')), 'livecheck-out')
    cat = catalogo()
    piezas = [x for x in cat if not x[3]]
    if len(piezas) < 200:
        print('SCRIPT CIEGO: la Storefront API no dio el catálogo'); return 2
    por_precio = collections.defaultdict(list)
    for vid, cts, _h, _c in piezas:
        por_precio[cts].append(vid)
    disp = {p: len(v) for p, v in por_precio.items()}
    probs, notes, filas, hechos, ciegos = [], [], [], 0, 0

    def fila(prueba, esperado, obtenido, mal):
        filas.append((prueba, esperado, obtenido, 'FALLO' if mal else 'OK'))
        print(('BAD ' if mal else 'OK  ') + f'{prueba} | esperado: {esperado} | obtenido: {obtenido}', flush=True)

    def txt(opts):
        return ', '.join(f'{t} {p:.2f} €' for t, p in opts) or 'sin método de envío'

    def exp_txt(dest, sub):
        e = expected(dest, sub)
        return 'sin método de envío' if e is None else f'envío {e:.2f} €'

    def probar(key, cts, nombre):
        nonlocal hechos, ciegos
        sol = resolver(disp, cts)
        if not sol:
            notes.append(f'{key} {cts / 100:.2f} €: no hay combinación de productos con ese importe exacto'); return
        r = carrito(key, lineas_de(sol, por_precio), esperar=expected(D[key], cts / 100) is not None)
        if not r:
            ciegos += 1; notes.append(f'NO VERIFICADO {key} {cts / 100:.2f} €: la API no creó el carrito'); return
        hechos += 1
        sub, _tot, opts, _d = r
        if round(sub * 100) != cts:   # la API recortó una línea (stock): ese carrito viene sin métodos y no prueba nada
            hechos -= 1; ciegos += 1
            notes.append(f'NO VERIFICADO {key}: se buscaba {cts / 100:.2f} € y el carrito salió de {sub:.2f} € (stock)'); return
        p = judge(key, D[key], sub, opts)
        if p:
            probs.append(p)
        fila(f'{nombre} {key} {sub:.2f} €', exp_txt(D[key], sub), txt(opts), p)

    for key, cts in BORDES:
        probar(key, cts, 'mínimo' if D[key][5] and cts <= D[key][5] * 100 else 'umbral gratis')
    borde = round(RECARGO[0] * 100)
    bajo, alto = cercanos(disp, borde)
    exactos = [c for c in (borde - 1, borde, borde + 1) if resolver(disp, c)]
    for cts in exactos:
        probar('ES', cts, 'recargo pedido pequeño')
    for cts in (bajo, alto):
        if cts:
            for key in ('ES', 'FR'):
                probar(key, cts, 'recargo pedido pequeño')
    medio = next((p for p in sorted(disp) if 2500 <= p <= 6000), None)
    for key in CERRADOS:
        r = carrito(key, [(por_precio[medio][0], 1)], esperar=False)
        if not r:
            ciegos += 1; notes.append(f'NO VERIFICADO {key}: la API no creó el carrito'); continue
        hechos += 1
        p = judge(key, D[key], r[0], r[2])
        if p:
            probs.append(p)
        fila(f'destino cerrado {key} {r[0]:.2f} €', 'sin método de envío', txt(r[2]), p)
    # vehículo + recambio
    pieza = (por_precio[medio][0], 1)
    for clase, idx in (('patinete', 0), ('bicicleta', 1)):
        veh = [x for x in cat if x[3] == clase]
        if not veh:
            notes.append(f'{clase}: ninguno en venta ahora, vehículo + recambio sin probar'); continue
        for key, tar in VEHICULO.items():
            # los patinetes tienen versión ES (homologada) y versión EU: cada una solo se envía a su zona
            cand = [v for v in veh if clase != 'patinete' or (('-es-' in v[2] + '-') == (key == 'ES'))] or veh
            r = None
            for v in cand[:3]:
                r = carrito(key, [(v[0], 1), pieza])
                if r and (r[2] or tar[idx] is None):
                    break
            if not r:
                ciegos += 1; notes.append(f'NO VERIFICADO {key} {clase}+recambio: la API no creó el carrito'); continue
            hechos += 1
            if r[0] < 100:
                notes.append(f'{key} {clase}+recambio: la API no admitió el vehículo en este destino (subtotal {r[0]:.2f} €), sin juzgar'); continue
            paq = expected(D[key], r[0]) or 0.0
            p = juzgar_vehiculo(key, clase, tar[idx], r[2], paq)
            if p:
                probs.append(p)
            fila(f'{clase} + recambio {key} {r[0]:.2f} €', 'sin método' if tar[idx] is None else f'1 método, {tar[idx] + paq:.2f} € (vehículo {tar[idx]:.2f} + paquetería {paq:.2f})', txt(r[2]), p)
    # código de descuento inexistente
    base, con = carrito('ES', [pieza]), carrito('ES', [pieza], codigo=CODIGO_FALSO)
    if base and con:
        hechos += 2
        ps = juzgar_codigo(base, con)
        probs += ps
        fila(f'código inexistente «{CODIGO_FALSO}» ES', f'no aplicable; {base[0]:.2f} € + {txt(base[2])}', f'aplicable={any(a for _c, a in con[3])}; {con[0]:.2f} € + {txt(con[2])}', ps)
    else:
        ciegos += 1; notes.append('NO VERIFICADO código de descuento: la API no creó el carrito')
    rep = [f'# Límites de envío (Storefront API) {time.strftime("%Y-%m-%d %H:%M", time.gmtime())} UTC', f'{hechos} carritos',
           f'## Problemas ({len(probs)})'] + ['- ' + p for p in probs] + ['## Notas'] + ['- ' + n for n in notes] + \
          ['## Tabla', '| prueba | esperado | obtenido | |', '|---|---|---|---|'] + [f'| {a} | {b} | {c} | {d} |' for a, b, c, d in filas]
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'limites_envio.md'), 'w').write('\n'.join(rep) + '\n')
    print('\n'.join(rep[:4 + len(probs) + len(notes)]))
    if not hechos or ciegos > hechos:
        print('SCRIPT CIEGO: la API no respondió'); return 2
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(selftest() if '--selftest' in sys.argv else main())

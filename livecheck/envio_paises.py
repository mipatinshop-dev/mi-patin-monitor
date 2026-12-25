#!/usr/bin/env python3
"""Compras por país sin navegador (gratis, solo lectura): carritos reales por la Storefront API sin token.

Para cada destino comprueba lo que ve un comprador en la caja:
  - país/región fuera de la lista  -> NINGÚN método de envío (no se puede comprar);
  - pedido por debajo del mínimo (MT 150, CY 300, TR 150) -> ningún método;
  - por debajo del umbral -> exactamente 1 método con el precio de la tabla (+ recargo de pedido pequeño);
  - en el umbral o por encima -> exactamente 1 método, gratis.
Los carritos se componen en el momento con productos en stock (nada fijo que pueda pasar a borrador).
No crea pedidos ni clientes: cartCreate solo devuelve un carrito anónimo que caduca solo.

uso:  python3 envio_paises.py [OUTDIR]        (≈170 peticiones a 1 cada 1,2 s ≈ 4 min; DESTINOS=ES,FR limita)
      python3 envio_paises.py --selftest      (sin red: las reglas deben fallar con muestras malas y pasar con buenas)
código: 0 sin problemas, 1 problemas, 2 a ciegas (la API no respondió / sin productos).
Tabla = política de envío publicada en la tienda (recambios). Los vehículos los comprueba el conector (shipping check_live).
"""
import json, os, subprocess, sys, time

API = (os.environ.get('STORE') or 'https://tienda.mi-patin.es') + '/api/2025-10/graphql.json'
UA = 'mp-livecheck/1.1'
RECARGO = (6.05, 2.12)      # subtotal por debajo de 6,05 € -> +2,12 € («pedido pequeño»)
# clave: (cp, ciudad, provincia, precio, gratis_desde, mínimo)   precio None = destino cerrado
D = {
 'ES': ('28001', 'Madrid', 'M', 3.95, 100, 0), 'ES-PM': ('07001', 'Palma', 'PM', 4.95, 200, 0),
 'ES-GC': ('35001', 'Las Palmas', 'GC', None), 'ES-TF': ('38001', 'Santa Cruz', 'TF', None),
 'ES-CE': ('51001', 'Ceuta', 'CE', None), 'ES-ML': ('52001', 'Melilla', 'ML', None),
 'PT': ('1000-001', 'Lisboa', 'PT-11', 4.95, 100, 0), 'PT-20': ('9500-001', 'Ponta Delgada', 'PT-20', 30, 100, 0),
 'PT-30': ('9000-001', 'Funchal', 'PT-30', 25, 100, 0),
 'FR': ('75001', 'Paris', '', 4.95, 150, 0), 'BE': ('1000', 'Bruxelles', '', 4.95, 150, 0),
 'DE': ('10115', 'Berlin', '', 9.95, 200, 0), 'LU': ('1111', 'Luxembourg', '', 9.95, 300, 0),
 'AT': ('1010', 'Wien', '', 9.95, 750, 0), 'IT': ('00118', 'Roma', 'RM', 9.95, 750, 0),
 'NL': ('1011 AB', 'Amsterdam', '', 9.95, 750, 0), 'IE': ('D01 F5P2', 'Dublin', 'D', 19.95, 100, 0),
 'MT': ('VLT 1111', 'Valletta', '', 19.95, 600, 150), 'CY': ('1010', 'Nicosia', '', 49.95, 750, 300),
 'GR': ('105 57', 'Athina', '', 11.95, 750, 0), 'HR': ('10000', 'Zagreb', '', 11.95, 700, 0),
 'BG': ('1000', 'Sofia', '', 11.95, 750, 0), 'PL': ('00-001', 'Warszawa', '', 9.95, 600, 0),
 'CZ': ('110 00', 'Praha', '', 9.95, 750, 0), 'HU': ('1011', 'Budapest', '', 11.95, 750, 0),
 'RO': ('010011', 'Bucuresti', 'B', 11.95, 750, 0), 'SE': ('111 20', 'Stockholm', '', 11.95, 750, 0),
 'FI': ('00100', 'Helsinki', '', 11.95, 750, 0),
 # abiertos el 24.12.2026 (tarifas de ewheel.es/pages/politica-de-envio, comprobadas el 23.12)
 'EE': ('10111', 'Tallinn', '', 9.95, 750, 0), 'LV': ('LV-1050', 'Riga', '', 9.95, 750, 0), 'LT': ('01100', 'Vilnius', '', 9.95, 750, 0),
 'SK': ('811 01', 'Bratislava', '', 9.95, 750, 0),
 # cerrados: no están en la lista de envío de la tienda (CH TR MA RS MK cerrados el 25.12 por aduana: reabrir = volver a poner su fila con precio)
 'CH': ('8001', 'Zurich', '', None), 'TR': ('34000', 'Istanbul', '', None), 'MA': ('10000', 'Rabat', '', None),
 'RS': ('11000', 'Beograd', '', None), 'MK': ('1000', 'Skopje', '', None),
 'AD': ('AD500', 'Andorra la Vella', '', None),
 'SI': ('1000', 'Ljubljana', '', None), 'DK': ('1050', 'Kobenhavn', '', None), 'GB': ('SW1A 1AA', 'London', 'ENG', None),
 'US': ('10001', 'New York', 'NY', None), 'NO': ('0150', 'Oslo', '', None),
 'RU': ('101000', 'Moskva', '', None), 'UA': ('01001', 'Kyiv', '', None),
}

# CERRADOS=CH,TR,MA,RS,MK  -> esos destinos pasan a «cerrado» (no se puede comprar): la caja no debe ofrecer ningún método.
for _k in [x for x in os.environ.get('CERRADOS', '').split(',') if x in D]:
    D[_k] = D[_k][:3] + (None,)


def expected(dest, subtotal):
    """None = no debe ofrecerse ningún método; número = precio del único método."""
    if dest[3] is None:
        return None
    precio, gratis, minimo = dest[3], dest[4], dest[5]
    if subtotal < minimo:
        return None
    if subtotal >= gratis:
        return 0.0
    return round(precio + (RECARGO[1] if subtotal < RECARGO[0] else 0), 2)


def judge(key, dest, subtotal, options):
    """options = [(nombre, precio)] que ofrece la caja. Devuelve '' o el texto del problema."""
    exp = expected(dest, subtotal)
    got = ', '.join(f'«{t}» {p:.2f} €' for t, p in options) or 'ninguno'
    if exp is None:
        if options:
            why = 'destino cerrado' if dest[3] is None else f'pedido de {subtotal:.2f} € por debajo del mínimo de {dest[5]} €'
            return f'{key}: {why}, pero la caja ofrece envío ({got})'
        return ''
    if not options:
        return f'{key}: pedido de {subtotal:.2f} € sin ningún método de envío (esperado {exp:.2f} €)'
    if len(options) != 1:
        return f'{key}: pedido de {subtotal:.2f} € con {len(options)} métodos de envío ({got}); esperado 1 de {exp:.2f} €'
    if abs(options[0][1] - exp) > 0.011:
        return f'{key}: pedido de {subtotal:.2f} € — envío {options[0][1]:.2f} €, esperado {exp:.2f} € ({got})'
    return ''


def compose(pool, lo, hi):
    """Líneas [(id, cantidad)] cuyo total cae en [lo, hi). pool = [(id, precio, stock)] ; None si no se puede."""
    lines, total = [], 0.0
    for vid, price, stock in sorted(pool, key=lambda x: -x[1]):
        n = min(int((hi - 0.01 - total) // price), max(1, min(stock, 5)))
        if n > 0:
            lines.append((vid, n)); total = round(total + n * price, 2)
        if total >= lo:
            return lines
    return lines if lo <= total < hi else None


def selftest():
    es, mt, us, de = D['ES'], D['MT'], D['US'], D['DE']
    T = [  # (clave, destino, subtotal, opciones, ¿debe dar problema?)
        ('ES', es, 20.0, [('Envío estándar · 24 h laborables', 3.95)], False),
        ('ES', es, 4.0, [('Envío estándar (pedido pequeño)', 6.07)], False),
        ('ES', es, 4.0, [('Envío estándar', 3.95)], True),            # falta el recargo
        ('ES', es, 100.0, [('Envío gratis', 0.0)], False),
        ('ES', es, 120.0, [('Envío estándar', 3.95)], True),          # umbral gratis no aplicado
        ('ES', es, 99.99, [('Envío gratis', 0.0)], True),             # gratis antes del umbral
        ('ES', es, 20.0, [], True),                                   # sin método
        ('ES', es, 20.0, [('A', 3.95), ('B', 9.0)], True),            # dos métodos
        ('US', us, 50.0, [], False),
        ('US', us, 50.0, [('International', 30.0)], True),            # país fuera de la lista
        ('ES-GC', D['ES-GC'], 50.0, [('Envío', 22.0)], True),         # región cerrada
        ('MT', mt, 149.0, [], False),
        ('MT', mt, 149.0, [('Envío', 19.95)], True),                  # mínimo no aplicado
        ('MT', mt, 150.0, [('Envío', 19.95)], False),
        ('MT', mt, 600.0, [('Envío', 0.0)], False),
        ('DE', de, 199.0, [('Standardversand', 9.95)], False),
        ('DE', de, 199.0, [('Standardversand', 4.95)], True),         # precio de otro país
    ]
    bad = 0
    for key, dest, sub, opts, want in T:
        got = bool(judge(key, dest, sub, opts))
        if got != want:
            bad += 1; print('FALLO', key, sub, opts, '->', got)
    pool = [('a', 39.95, 9), ('b', 12.5, 3), ('c', 3.2, 50), ('d', 189.0, 6)]
    for lo, hi in ((85, 100), (100, 130), (0.5, 6.05), (135, 150), (150, 200), (735, 750), (750, 900)):
        l = compose(pool, lo, hi); tot = sum(dict((p[0], p[1]) for p in pool)[i] * n for i, n in l) if l else -1
        if not l or not (lo <= tot < hi):
            bad += 1; print('FALLO compose', lo, hi, l, tot)
    print(f'envio_paises selftest: {len(T) + 7} casos, {bad} fallos')
    return 1 if bad else 0


def q(query, variables=None):
    for k in range(3):
        r = subprocess.run(['curl', '-s', '-m', '40', '-A', UA, '-H', 'Content-Type: application/json', '--data',
                            json.dumps({'query': query, 'variables': variables or {}}), API], capture_output=True, text=True)
        time.sleep(1.2)
        try:
            d = json.loads(r.stdout)
            if d.get('data'):
                return d
        except Exception:
            pass
        time.sleep(15 * (k + 1))
    return {}


def pool_products():
    out = []
    for qs in ('available_for_sale:true variants.price:>120 variants.price:<260 -tag:"tipo:bicicletas" -tag:"tipo:patinetes"',
               'available_for_sale:true variants.price:>25 variants.price:<60 -tag:"tipo:bicicletas" -tag:"tipo:patinetes"',
               'available_for_sale:true variants.price:>7 variants.price:<15',
               'available_for_sale:true variants.price:<5'):
        d = q('query($q:String!){products(first:25,query:$q){nodes{handle variants(first:1){nodes{id availableForSale price{amount}}}}}}', {'q': qs})
        for n in ((d.get('data') or {}).get('products') or {}).get('nodes', []):
            v = n['variants']['nodes'][0]
            if v['availableForSale']:
                out.append((v['id'], float(v['price']['amount']), 2))   # la API pública no da el stock: máx. 2 por producto
    return out


M = 'mutation($i:CartInput!){cartCreate(input:$i){cart{cost{subtotalAmount{amount}} deliveryGroups(first:5){nodes{deliveryOptions{title estimatedCost{amount}}}}} userErrors{message code}}}'


def cart(key, dest, lines):
    cc = key.split('-')[0]
    addr = {'address1': 'Calle Mayor 1', 'city': dest[1], 'zip': dest[0], 'countryCode': cc, 'firstName': 'Prueba', 'lastName': 'Livecheck'}
    if dest[2]:
        addr['provinceCode'] = dest[2]
    for _ in range(3):   # los métodos a veces tardan: repetir si vienen vacíos y se esperaba alguno
        d = q(M, {'i': {'lines': [{'merchandiseId': i, 'quantity': n} for i, n in lines], 'buyerIdentity': {'countryCode': cc},
                        'delivery': {'addresses': [{'address': {'deliveryAddress': addr}, 'selected': True}]}}})
        c = ((d.get('data') or {}).get('cartCreate') or {}).get('cart')
        if not c:
            return None, None
        sub = float(c['cost']['subtotalAmount']['amount'])
        opts = [(o['title'], float(o['estimatedCost']['amount'])) for g in c['deliveryGroups']['nodes'] for o in g['deliveryOptions']]
        if opts or expected(dest, sub) is None:
            break
        time.sleep(4)
    return sub, opts


def main():
    out_dir = next((a for a in sys.argv[1:] if not a.startswith('-')), 'livecheck-out')
    only = [x for x in os.environ.get('DESTINOS', '').split(',') if x]
    pool = pool_products()
    if len(pool) < 8:
        print('SCRIPT CIEGO: la Storefront API no dio productos en stock'); return 2
    probs, notes, done, blind = [], [], 0, 0
    for key, dest in D.items():
        if only and key not in only:
            continue
        if dest[3] is None:
            tests = [('normal', 20, 60)]
        else:
            g, mn = dest[4], dest[5]
            tests = [('pequeño', 0.5, RECARGO[0]), ('bajo umbral', max(g - 25, mn), g), ('gratis', g, g + 60)] if not mn else \
                    [('bajo mínimo', mn - 30, mn), ('sobre mínimo', mn, mn + 40), ('bajo umbral', g - 25, g), ('gratis', g, g + 60)]
        for name, lo, hi in tests:
            lines = compose(pool, lo, hi)
            if not lines:
                notes.append(f'{key} {name}: no se pudo componer un carrito de {lo}–{hi} €'); continue
            sub, opts = cart(key, dest, lines)
            if sub is None:
                blind += 1; notes.append(f'NO VERIFICADO {key} {name}: la API no creó el carrito'); continue
            done += 1
            if not (lo <= sub < hi) and not (dest[3] is None and sub == 0):   # destino cerrado: la API ni admite el artículo
                notes.append(f'{key} {name}: el carrito salió de {sub:.2f} € (se buscaba {lo}–{hi} €); se juzga por el importe real')
            p = judge(key, dest, sub, opts)
            if p:
                probs.append(p)
            print(('BAD ' if p else 'OK  ') + f'{key} {name} subtotal={sub} -> {opts}', flush=True)
    rep = [f'# Compras por país (Storefront API) {time.strftime("%Y-%m-%d %H:%M", time.gmtime())} UTC',
           f'{done} carritos, {len(D) if not only else len(only)} destinos', f'## Problemas ({len(probs)})'] + ['- ' + p for p in probs] + ['## Notas'] + ['- ' + n for n in notes]
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'envio_paises.md'), 'w').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))
    if not done or blind > done:
        print('SCRIPT CIEGO: la API no respondió'); return 2
    return 1 if probs else 0


if __name__ == '__main__':
    if '--tabla' in sys.argv:   # la tabla para caja_paises.mjs (una sola fuente de precios)
        print(json.dumps({'recargo': RECARGO, 'destinos': D})); sys.exit(0)
    sys.exit(selftest() if '--selftest' in sys.argv else main())

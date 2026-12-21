#!/usr/bin/env python3
"""20.12 gate step (audit findings 2-6): translation quality of the live catalog in all 20 languages, from public /<lang>/products.json.
Usage: python3 catalog_i18n.py <dir_with_products-<lang>.json>   (or: python3 catalog_i18n.py --fetch <dir>  to download first, 2 s per request).
Classes (limit = max allowed items per language): leftover code {{…}}, mojibake, Polish titles without Polish letters / mid-word capitals,
tyre-tube «camera» false friends (9 languages + de), Spanish words in titles, description identical to Spanish."""
import json, re, sys, os, subprocess, time
args = sys.argv[1:]
if '--selftest' in args:   # 21.12: «Camera per pneumatico» is correct Italian for an inner tube (9 false positives in the gate)
    _it = r'\b(?:[Ff]otocamer[ae]|[Vv]ideocamer[ae]|[Tt]elecamer[ae])\b'
    good = ["Camera per pneumatico 80/65-6", "Camera compatibile con cerchi da 28", "Camera d'aria 20x1,75"]
    bad = ["Fotocamera d'aria 20x1,75", "Camera: fotocamera per bici"]
    ok = not any(re.search(_it, x) for x in good) and all(re.search(_it, x) for x in bad)
    print("CATALOG_I18N SELFTEST", "OK" if ok else "FALLO"); sys.exit(0 if ok else 1)
fetch = '--fetch' in args; args = [a for a in args if a != '--fetch']; D = args[0]; os.makedirs(D, exist_ok=True)
LANGS = "en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar".split()
B = "https://tienda.mi-patin.es"
def get(u):
    for k in range(4):
        r = subprocess.run(["curl", "-s", "-A", "mp-gate/1.0", "-w", "\n%{http_code}", u], capture_output=True, text=True)
        body, code = r.stdout.rsplit("\n", 1); time.sleep(2)
        if code == "200": return json.loads(body)
        time.sleep(60 * (k + 1))
    raise SystemExit("fetch failed: " + u)
if fetch:
    for l in ["es"] + LANGS:
        f = f"{D}/products-{l}.json"
        if os.path.exists(f): continue
        pre = "" if l == "es" else "/" + l; allp = []; p = 1
        while True:
            d = get(f"{B}{pre}/products.json?limit=250&page={p}")["products"]; allp += d
            if len(d) < 250: break
            p += 1
        json.dump(allp, open(f, "w"), ensure_ascii=False)
strip = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h or '')).strip()
ES = {p['id']: p for p in json.load(open(f'{D}/products-es.json'))}
TUBE = {i for i, p in ES.items() if re.match(r'\s*C[aá]mara', p['title'], re.I)}
CAM = {'pt': r'Câmera', 'it': r'\b(?:[Ff]otocamer[ae]|[Vv]ideocamer[ae]|[Tt]elecamer[ae])\b', 'el': r'Κάμερα', 'hr': r'\b(Kamera|Komora)\b', 'cs': r'\bKomora\b', 'hu': r'\b[Kk]amra\b', 'sv': r'\bKammare\b',
       'nb': r'\bKammer\b', 'tr': r'\bKamera\b|Kamerası', 'ar': r'كاميرا', 'de': r'\bKamera\b', 'fr': r'\b[Cc]améras?\b'}
ESW = re.compile(r'\b(trasero|trasera|delantero|delantera|guardabarros|pinza de freno|neumático|izquierd[oa]|derech[oa]|hidráulic[oa]|manillar|cargador para|con el|para el|para la)\b', re.I)
MOJI = re.compile(r'[\u2500-\u257f]|Ρ[£░]|ρ[░╕╗]')
probs = []
BROKEN = lambda t, et: len(t.strip()) < 6 or 'Mi Patín' in t or (len(et) >= 12 and len(t) < 0.35 * len(et))
def lim(name, l, items, limit=0):
    if len(items) > limit: probs.append(f"{name} [{l}]: {len(items)} (límite {limit}) p.ej. {items[:3]}")
for l in LANGS:
    f = f'{D}/products-{l}.json'
    if not os.path.exists(f): probs.append(f"falta {f}"); continue
    P = json.load(open(f)); ph, mj, plx, cam, esw, esb, brk = [], [], [], [], [], [], []
    for p in P:
        t, b = p['title'], p['body_html'] or ''; e = ES.get(p['id'])
        if re.search(r'\{\{|\}\}', t + b): ph.append(p['handle'])
        if e and BROKEN(t, e['title']): brk.append(p['handle'])
        if MOJI.search(t + b): mj.append(p['handle'])
        if l == 'pl' and (re.search(r'\b(Ladowarka|Zlacze|Blotnik|Wyjscie|Przod|Tasma|Zacisk\w*Hamulc|Zawor|Sciezka|Ogniwo?)\b|\b(ladowark|zlacz|blotnik|wyjsci|tasma)\w*', t) or re.search(r'\b[A-Z][a-z]+[A-Z][a-z]+\b', re.sub(r'\b(Xiaomi|Ninebot|SmartGyro|KuKirin|RockShox|Kugoo|Kukirin|Cecotec|MiniMotors|Dualtron|ZOOM|NIU|Navee)\b', '', t))): plx.append(p['handle'])
        if l in CAM and p['id'] in TUBE and re.search(CAM[l], t + ' ' + b): cam.append(p['handle'])
        if l in ('de', 'en', 'fr', 'it', 'nl') and e and ESW.search(t): esw.append(p['handle'])
        if e and strip(b) and strip(b) == strip(e['body_html']) and len(strip(b)) > 60: esb.append(p['handle'])
    lim('título roto (<35 % del ES, <6 car. o «Mi Patín»)', l, brk); lim('código {{…}}', l, ph); lim('mojibake', l, mj); lim('pl sin letras polacas/mayúsculas internas', l, plx, 3)
    lim('cámara = fotocámara (tubo)', l, cam); lim('palabra española en título', l, esw, 2); lim('descripción = española', l, esb, 3)
print("\n".join(probs) if probs else "catalog_i18n: 0 problems"); sys.exit(1 if probs else 0)

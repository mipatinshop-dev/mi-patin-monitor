#!/usr/bin/env python3
"""22.12 gate step (testers 01-14 + glossary audit): terminology and form-of-address classes of the live catalogue, 20 languages,
from the public /<lang>/products.json snapshot (files come from catalog_i18n.py --fetch <dir>). Each class must be 0:
  1. terms fixed by catalog_terms_tfix.py (pt freio/garfo/pneu maciça/captador de resina, it gilet rinfrescante, de Kuehlweste, fr sintérisée/Conector,
     uk світловідбиваюч, pl « y » in compat lists, hu Kg);
  2. one form of address: nl standalone «u/uw», pt tu-forms (tua/teu/verifica…), it suo/sua+noun and Verifichi/Controlli, fr tu-forms, de Sie-forms;
  3. glossary false friends (gloss_check.py + gloss/<lang>.json) restricted to the unambiguous groups in gloss_keep.json
     (disputed groups, e.g. cs/sv «reflektor», en fender/tire, «gumiabroncs»/«däck» in tyre text, are excluded on purpose).
Usage: python3 catalog_terms.py <dir with products-<lang>.json> | --selftest   (bad samples must fail, good ones pass)"""
import json, re, sys, os, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from catalog_terms_tfix import F
LANGS = "en pt fr de it nl el hr bg pl cs hu ro sv ru uk".split()
TXT = lambda h: re.sub(r'<[^>]+>', ' ', h or '')
FORM = {
    'nl': re.compile(r'(?<![\w/-])(?<![Mm]aat )[uU](?![\w/-])|(?<!\w)[Uu]w(?!\w)'),
    'pt': re.compile(r'\b(tua|teu|teus|tuas|verifica|certifica-te|tens|podes|queres)\b'),
    'it': re.compile(r'\b(suo|sua|suoi|sue)\b(?= (?:monopattino|modello|veicolo|scooter|dispositivo))|\b(Verifichi|verifichi)\b|(?:^|[.:;!?]|\n)\s*Controlli\b'),  # 26.12: «controlli» = tu-form of controllare and plural noun: only the sentence-start imperative is Lei
    'fr': re.compile(r"\b(tu|tes|toi|assure-toi|t')(?![\w-])|\b(ton|ta) (?=trottinette|modèle|véhicule|casque|appareil)"),
    'de': re.compile(r'\bSie (?:können|müssen|prüfen|achten|wählen|benötigen)\b|\bIhr(?:e|en|em|er|es)? (?=(?:Roller|Scooter|Modell|Fahrzeug|Gerät|E-Scooter))'),
}
# pt uses the formal (você) form like the theme: tu-forms are the problem. nl/it/fr(vous)/de(du): see FORM above.
FORM['pt'] = re.compile(r'\b(tua|teu|teus|tuas|certifica-te|tens|podes|queres)\b|(?:^|[.:;!?]|\n)\s*Verifica\b')  # 26.12: «verifica» only as sentence-start imperative; «a verifica», «que verifica» (3rd person) are correct
def problems(lang, p):
    out = []
    for k, v in (('title', p['title']), ('body', p['body_html'])):
        if lang in F and F[lang](v) != v: out.append(f'{lang} {p["handle"]} {k}: term fix pending')
    m = FORM.get(lang) and FORM[lang].search(TXT(p['body_html']))
    if m: out.append(f'{lang} {p["handle"]} form of address: «{m.group(0)}»')
    return out
OK = {tuple(x) for x in json.load(open(os.path.join(HERE, 'gloss_ok.json')))}  # contexts checked by hand: correct usage / titles waiting for the data thread
def gloss(snapdir):
    keep = {tuple(x) for x in json.load(open(os.path.join(HERE, 'gloss_keep.json')))}
    tmp = f'/tmp/catalog_terms_gloss_{os.getpid()}.json'
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'gloss_check.py'), snapdir, tmp], check=True, stdout=subprocess.DEVNULL)
    return [f'{x["lang"]} {x["handle"]} {x["where"]}: «{x["wrong"]}» for {x["es_term"]}' for x in json.load(open(tmp)) if x['tier'] == 'A' and (x['lang'], x['wrong']) in keep and (x['lang'], x['handle'], x['wrong']) not in OK]
def selftest():
    bad = {'title': 'Óleo para freio', 'body_html': '<p>ok</p>', 'handle': 'x'}; good = {'title': 'Óleo para travão', 'body_html': '<p>Verifique o modelo</p>', 'handle': 'x'}
    assert problems('pt', bad) and not problems('pt', good)
    assert not problems('nl', {'title': 't', 'body_html': '<p>Helm groen maat U &amp; doos</p>', 'handle': 'x'})  # 26.12: «maat U» = one size
    assert problems('nl', {'title': 't', 'body_html': '<p>voordat u koopt</p>', 'handle': 'x'}) and not problems('nl', {'title': 't', 'body_html': '<p>voordat je koopt, max 40 km/u</p>', 'handle': 'x'})
    assert problems('it', {'title': 't', 'body_html': '<p>Verifichi il modello del suo monopattino</p>', 'handle': 'x'}) and not problems('it', {'title': 't', 'body_html': '<p>Verifica il modello del tuo monopattino</p>', 'handle': 'x'})
    assert problems('fr', {'title': 't', 'body_html': '<p>vérifie ton modèle</p>', 'handle': 'x'}) and not problems('fr', {'title': 't', 'body_html': '<p>Vérifiez votre modèle</p>', 'handle': 'x'})
    assert problems('de', {'title': 'Kuehlweste', 'body_html': '', 'handle': 'x'}) and not problems('de', {'title': 'Kühlweste', 'body_html': '<p>Prüfe dein Modell</p>', 'handle': 'x'})
    # 26.12 false positives of the 25.12 gate run must pass; the real formal imperatives must still fail
    assert not problems('pt', {'title': 't', 'body_html': '<p>Tester que verifica os sistemas. Quando a estaciona ou a verifica.</p>', 'handle': 'x'}) and problems('pt', {'title': 't', 'body_html': '<p>Verifica o modelo do seu patinete.</p>', 'handle': 'x'})
    assert not problems('it', {'title': 't', 'body_html': '<p>Non richiede controlli di pressione. Quando lo parcheggi o lo controlli.</p>', 'handle': 'x'}) and problems('it', {'title': 't', 'body_html': '<p>Prima di ordinare. Controlli il modello.</p>', 'handle': 'x'})
    print('selftest OK')
if sys.argv[1] == '--selftest': selftest(); sys.exit(0)
snap = sys.argv[1]; P = []
for l in LANGS:
    for p in json.load(open(f'{snap}/products-{l}.json')): P += problems(l, p)
P += gloss(snap)
for x in P[:300]: print(x)
c = collections.Counter(x.split()[0] for x in P)
print(f'{len(P)} problems' if P else '0 problems', dict(c) if P else '')
sys.exit(1 if P else 0)

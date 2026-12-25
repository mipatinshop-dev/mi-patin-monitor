#!/usr/bin/env python3
"""24.12 Mixed forms of address in ONE description (de Sie+du, fr vous+tu, nl u+je, it Lei+tu, ru/uk вы+ты, pt você+tu).
Only unambiguous markers (3rd-person «Sie/Ihre = she/they» is NOT counted). Usage: mix_address.py <snapdir> | --selftest
check(snapdir) -> {lang: [(id, kind, msg)]}; check_all uses it as class A error kind «mezcla_tuteo»."""
import re, json, sys, os
def R(s, f=0): return re.compile(s, f)
INF = {
 'de': R(r'\b(du|dein|deine|deinem|deinen|deiner|deines|dir|dich)\b'),
 'fr': R(r'\b(tu|tes|toi)\b', re.I),
 'nl': R(r'\b(je|jouw|jij|jezelf)\b'),
 'it': R(r'\b(tu|tuo|tua|tuoi|tue|ti)\b'),
 'ru': R(r'\b(ты|твой|твоя|твоё|твои|твоего|твоей|тебя|тебе|твоим|твоих)\b', re.I),
 'uk': R(r'\b(ти|твій|твоя|твоє|твої|тебе|тобі|твого|твоєї)\b', re.I),
 'pt': R(r'\b(tu|teu|tua|teus|tuas)\b'),
}
FOR = {
 'de': R(r'\b(Prüfen|Beachten|Achten|Wählen|Kontrollieren|Überprüfen|Vergewissern|Stellen|Lassen|Verwenden|Bitte|Nehmen|Setzen) Sie\b|\bIhr(?:e|en|em|er|es)? (?:E-Scooter|Scooter|Roller|Fahrzeug|Modell|Bike|Fahrrad|Akku|Ladegerät|Helm)\b|\bSie sich\b'),
 'fr': R(r'\b(vous|votre|vos)\b', re.I),
 'nl': R(r'(?<![/\w])(u|uw)\b'),
 'it': R(r'(?<=[a-zà-ù,;:] )(Lei|Suo|Sua|Suoi|Sue)\b'),
 'ru': R(r'\b(вы|ваш|ваша|ваше|ваши|вашего|вашей|вам|вас|вашим|вашу|вашем|ваших)\b', re.I),
 'uk': R(r'\b(ви|ваш|ваша|ваше|ваші|вас|вам|вашого|вашу|вашому)\b', re.I),
 'pt': R(r'\b(você|vocês)\b', re.I),
}
def txt(h): return re.sub(r'&[a-z]+;', ' ', re.sub(r'<[^>]+>', ' ', h or ''))
def mixed(l, t):
    t = txt(t)
    if l not in INF: return None
    a, b = INF[l].search(t), FOR[l].search(t)
    return (a.group(0), b.group(0)) if a and b else None
def check(snap):
    out = {}
    for l in INF:
        f = f'{snap}/products-{l}.json'
        if not os.path.exists(f): continue
        out[l] = [(p['id'], 'mezcla_tuteo', f'informal «{m[0]}» + formal «{m[1]}» in one description') for p in json.load(open(f)) if (m := mixed(l, p.get('body_html')))]
    return out
def selftest():
    assert mixed('de', '<p>Prüfen Sie vor dem Kauf, ob dein Scooter passt.</p>')
    assert not mixed('de', '<p>Es ist ein Bauteil. Sie schützt dich vor der Sonne.</p>')   # «Sie» = she
    assert mixed('fr', 'Vérifiez que votre trottinette; tes modèles') and not mixed('fr', 'un ton gris, votre tête') and not mixed('fr', 'Vérifiez que votre trottinette')
    assert mixed('ru', 'Проверьте ваш самокат, а ты') and not mixed('ru', 'Проверь свой самокат, ты')
    assert mixed('nl', 'Controleer of uw step; je model') and not mixed('nl', 'tot 25 km/u, je step') and not mixed('nl', 'Controleer of je step past')
    print('selftest OK')
if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest()
    else:
        r = check(sys.argv[1]); print({l: len(v) for l, v in r.items()}); json.dump(r, open('/tmp/mix.json', 'w'), ensure_ascii=False)

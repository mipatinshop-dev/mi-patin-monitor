#!/usr/bin/env python3
"""Tiny language identifier for shop texts (function words + script). detect(text) -> (lang, score, scores). wrong_language(expected, text) -> reason or None.
Used by desc_vs_es.py: «wrong_language» (title/description written in another language, e.g. tr page with Romanian text)."""
import re
SW = {
 'es': 'de la el en los las del y para con una un por que es se su al este esta como más muy sin sobre entre', 'en': 'the and for with of to in is are this that your you it on from can be by or an as at',
 'pt': 'de da do das dos em para com uma um que não é se seu sua ao este esta como mais muito sem sobre entre os as na no', 'fr': 'de la le les des du et pour avec une un que est en dans sur votre vous cette ce au aux par pas plus',
 'de': 'der die das und für mit von zu ist ein eine den dem des auf im nicht sich auch oder wie bei als nach', 'it': 'di la il le dei del della e per con una un che è in sul sulla questo questa come più molto senza al alla',
 'nl': 'de het een en voor met van is in op dat je u niet ook of bij als naar door dit deze', 'pl': 'i w z na do jest to nie się dla oraz jak po przez lub ale od o że czy tego który',
 'cs': 'a v na je s se pro do to že nebo jako po od z při který které jeho jejich ale aby', 'hu': 'a az és hogy nem is egy meg van ez de vagy mint csak már még kell lehet',
 'ro': 'și de la cu în pe un o este pentru care sau mai nu din ca să se acest această al lui', 'sv': 'och att det som är en på för med av den till inte om har du kan eller vid',
 'nb': 'og i det som er en på for med av til ikke om har du kan eller ved fra den', 'tr': 've bir bu için ile de da çok daha gibi veya olarak kadar en her değil ancak',
 'hr': 'i u je na za se da s od koji koja koje ili kao ali nije su će to sa po', 'el': 'και το η ο να με για του της των στο στη είναι που από σε ένα μια τον την',
 'ru': 'и в не на с что для это как по из к от или его но за при', 'uk': 'і в не на з що для це як по із до від або його але за при', 'bg': 'и в не на с че за това като по от към или неговия но при',
 'ar': 'في من على إلى عن مع هذا هذه التي الذي أو أن لا ما كل',
}
SW = {l: set(w.split()) for l, w in SW.items()}
def script(t):
    if re.search(r'[\u0600-\u06ff]', t): return 'ar'
    if re.search(r'[\u0370-\u03ff]', t): return 'el'
    if re.search(r'[\u0400-\u04ff]', t): return 'cyr'
    return 'lat'
def detect(text):
    t = re.sub(r'<[^>]+>', ' ', text or ''); sc = script(t)
    w = [x.lower() for x in re.findall(r"[^\W\d_]+", t)]
    if len(w) < 6: return None, 0, {}
    if sc == 'ar': return 'ar', 1.0, {}
    if sc == 'el': return 'el', 1.0, {}
    if sc == 'cyr':
        c = lambda ch: len(re.findall(ch, t.lower()))
        s = {'ru': c('[ыэё]') + 0.2 * c(r'\bчто\b|\bдля\b'), 'uk': c('[іїєґ]') , 'bg': c('ъ') + 0.5 * c(r'\bще\b|\bима\b|\bе\b')}
        if max(s.values()) == 0: return 'cyr', 0.5, s
        return max(s, key=s.get), 1.0, s
    sc_ = {l: sum(1 for x in w if x in s) / len(w) for l, s in SW.items() if l not in ('ru', 'uk', 'bg', 'ar', 'el')}
    best = max(sc_, key=sc_.get); return best, sc_[best], sc_
GROUP = {'es': {'es', 'pt'}, 'pt': {'pt', 'es'}, 'nb': {'nb', 'sv'}, 'sv': {'sv', 'nb'}, 'hr': {'hr', 'cs'}, 'cs': {'cs', 'hr'}, 'ru': {'ru'}, 'uk': {'uk'}}
def wrong_language(expected, text):
    text = re.sub(r'\S*\d\S*', ' ', text)   # model codes / sizes («Ninebot E22», «12V») say nothing about the language
    got, s, sc = detect(text)
    if got is None or got == 'cyr': return None
    if got not in ('ar', 'el', 'ru', 'uk', 'bg') and len(re.findall(r'[^\W\d_]{3,}', text)) < 30: return None   # short texts (numbers/models) are unreliable
    if expected in ('ru', 'uk', 'bg'):
        if got == expected: return None
        _, _, cs = detect(text)
        return f'text looks {got}, expected {expected}' if cs.get(got, 0) >= 3 and cs.get(expected, 0) == 0 else None
    if expected in ('ar', 'el'): return None if got == expected else f'text in {got} script, expected {expected}'
    if got in ('ar', 'el', 'ru', 'uk', 'bg'): return f'text in {got}, expected {expected}'
    if got == expected: return None
    e = sc.get(expected, 0)
    near = {frozenset(p) for p in (('hr', 'cs'), ('pl', 'cs'), ('nb', 'sv'), ('es', 'pt'), ('hr', 'pl'), ('cs', 'hu'))}
    if s >= 0.12 and s >= 2.5 * e and s - e >= (0.14 if frozenset((got, expected)) in near else 0.06): return f'text looks {got} ({s:.2f}), expected {expected} ({e:.2f})'
    return None
def selftest():
    tr_models = 'Ninebot E22 E25 E45 için orijinal ön fren balata seti, Ninebot E22/E25/E45 modelleriyle uyumludur ve kolay montaj sağlar. Ninebot E22E E25E 12V 36V'
    assert wrong_language('tr', tr_models) is None   # model codes must not decide the language (24.12 false alarm «it 0.26»)
    it = ' '.join(['Questo ricambio originale è compatibile con il monopattino elettrico e garantisce una frenata sicura e stabile per tutti i giorni della settimana'] * 3)
    assert wrong_language('tr', it)   # real Italian text in a Turkish slot
    print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__' and '--selftest' in __import__('sys').argv: selftest()

#!/usr/bin/env python3
"""End-to-end selftest of the false-alarm loop on a tiny snapshot: run -> suspects -> review answers -> run again (hidden) -> text change brings it back -> weakened rule is reported."""
import sys, os, json, subprocess, tempfile, csv, shutil
H = os.path.dirname(os.path.abspath(__file__))
def run(snap, out, env):
    return subprocess.run([sys.executable, '-I', f'{H}/check_all.py', snap, out, '--no-selftest'], capture_output=True, text=True, env=env)
def main():
    T = tempfile.mkdtemp(); snap = f'{T}/s'; os.makedirs(snap)
    es = dict(id=1, handle='h', title='Freno de disco 160 mm', body_html='<p>Disco de freno para patinete eléctrico de 160 mm.</p><ul><li>Material: acero</li></ul>', tags=['tipo:frenos'], product_type='Disco', variants=[dict(id=1, sku='A1', price='10.00', available=True)], images=[])
    en = dict(es, title='Brake disc 160 mm', body_html='<p>Brake disc for the electric scooter and for the motorcycle, 160 mm.</p><ul><li>Material: steel</li></ul>')
    for l in 'es en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar'.split(): json.dump([es if l == 'es' else dict(en, title=en['title'], body_html=en['body_html'])], open(f'{snap}/products-{l}.json', 'w'))
    env = dict(os.environ, DECISIONS_JSON=f'{T}/dec.json')
    r = run(snap, f'{T}/o1', env); assert 'suspects' in r.stdout, r.stdout + r.stderr
    sus = list(csv.DictReader(open(f'{T}/o1/sospechas.tsv'), delimiter='\t')); assert sus, 'no suspect found in the bad sample'
    errs = list(csv.DictReader(open(f'{T}/o1/todo.tsv'), delimiter='\t')); ans = [dict(key=s['key'], verdict='false', reason='test') for s in sus] + [dict(key=x['key'], verdict='accepted', reason='eWheel source defect, asked', source='eWheel ES text: «quote»') for x in errs]; json.dump(ans, open(f'{T}/ans.json', 'w'))
    p = subprocess.run([sys.executable, '-I', f'{H}/review_pack.py', 'apply', f'{T}/o1', snap, f'{T}/ans.json'], capture_output=True, text=True, env=env); assert 'decisions total' in p.stdout, p.stdout + p.stderr
    r = run(snap, f'{T}/o2', env); assert not list(csv.DictReader(open(f'{T}/o2/sospechas.tsv'), delimiter='\t')), 'false verdicts must hide the suspects'
    assert len(list(csv.DictReader(open(f'{T}/o2/todo.tsv'), delimiter='\t'))) < len(errs) or not errs, 'accepted verdicts must hide errors too'
    json.dump([dict(es, title='Freno de disco 165 mm')] , open(f'{T}/x.json', 'w'))
    for l in ['es']: pass
    en2 = dict(en, body_html=en['body_html'].replace('motorcycle', 'moped')); d = [dict(en2) for _ in range(1)]
    for l in 'en pt fr de it nl el hr bg pl cs hu ro sv ru uk nb tr ar'.split(): json.dump(d, open(f'{snap}/products-{l}.json', 'w'))
    r = run(snap, f'{T}/o3', env); assert list(csv.DictReader(open(f'{T}/o3/sospechas.tsv'), delimiter='\t')), 'a changed text must bring the alarm back'
    sys.path.insert(0, H); import decisions as dc
    dec = dc.load(f'{T}/dec.json'); dec = dc.add(dec, 'side_title', 1, 'en', 'title', dc.text_hash('side_title', es, dict(en, body_html=en2['body_html'])), 'real', 'was a real error once'); dc.save(dec, f'{T}/dec.json')
    r = run(snap, f'{T}/o4', env); assert json.load(open(f'{T}/o4/regla_debilitada.json')) and r.returncode == 2, 'a real verdict whose rule no longer fires = weakened rule (exit 2)'
    shutil.rmtree(T); print('selftest OK (bad samples fail, good pass)')
if __name__ == '__main__': main()

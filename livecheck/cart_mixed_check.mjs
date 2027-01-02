// 1.01.2027 finding 104 (+2.01 extension): a cart with several vehicles, or a vehicle plus other items, must NOT show one vehicle's
// shipping price anywhere: cart bar (.mp-freebar--veh), top announcement bar, side cart. Only «shipping total is calculated at checkout».
// Several countries (BE DE FR NL) and combinations (e-bike+items, EU scooter+items, scooter+e-bike). Usage: node cart_mixed_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
export function verdict(where, texts) { // texts: innerText of every place that must not carry a price
  const bad = texts.filter(t => /\d[\d.,]*\s*€|€\s*\d/.test(t));
  return bad.length ? `${where}: mixed cart shows a shipping price: ${bad[0].replace(/\s+/g, ' ').slice(0, 90)}` : null;
}
if (process.argv[2] === '--selftest') {
  const bad = verdict('es', ['Envío 40 € · entrega en 5 días laborables\n\nCon varios artículos o vehículos, el coste de envío total se calcula al pagar.']);
  const badAnn = verdict('BE ann', ['Bélgica: Envío 40 € · entrega en 5 días laborables']);   // the 2.01 tester example
  const good = verdict('es', ['Con varios artículos o vehículos, el coste de envío total se calcula al pagar.', 'Bélgica: Con varios artículos o vehículos, el coste de envío total se calcula al pagar.']);
  const ok = bad && badAnn && !good; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es', Q = `?preview_theme_id=${T}`;
const LANGS = ['', 'en', 'pt', 'fr', 'de', 'it', 'nl', 'el', 'hr', 'bg', 'pl', 'cs', 'hu', 'ro', 'sv', 'ru', 'uk'];
const get = async u => (await fetch(H + u)).json();
const variants = async (col, ok, any = false) => (await get(`/collections/${col}/products.json?limit=250`)).products.filter(ok).flatMap(p => p.variants).filter(v => any || v.available).map(v => v.id);   // any: sold-out EU scooters can still be added (the tester's cart had one)
const bike = (await variants('bicicletas-electricas', () => true))[0], acc = (await variants('frenos', () => true))[0], acc2 = (await variants('cascos', () => true))[0];
const scoot = (await variants('patinetes-electricos', p => !/-es-|-es$|es-gy/.test(p.handle), true))[0];   // an EU-version scooter (ES versions are blocked outside Spain)
if (!bike || !acc || !scoot) { console.log('BLIND: no available variants to build the mixed cart'); process.exit(2); }
const COMBOS = {'bike+items': [bike, acc, acc2], 'scooter+item': [scoot, acc], 'scooter+bike': [scoot, bike]};
const b = await chromium.launch(); let problems = 0, n = 0;
const TRIPS = [[390, 'BE', LANGS, Object.keys(COMBOS)], [390, 'DE', ['', 'de'], ['scooter+item', 'bike+items']], [390, 'FR', ['', 'fr'], ['scooter+item']], [390, 'NL', ['nl'], ['scooter+bike']], [1280, 'BE', ['', 'de', 'ru'], ['bike+items', 'scooter+item']]];
for (const [vw, cc, langs, combos] of TRIPS) for (const cn of combos) {
  const c = await b.newContext({locale: 'es-ES', viewport: {width: vw, height: 900}});
  await c.addCookies([{name: 'localization', value: cc, domain: 'tienda.mi-patin.es', path: '/'}]);
  const p = await c.newPage();
  for (let i = 0; i < 2; i++) { await p.goto(`${H}/${Q}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1200); }
  for (const id of COMBOS[cn].filter(Boolean)) { await p.evaluate(async id => { await fetch('/cart/add.js', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id, quantity: 1})}); }, id); await p.waitForTimeout(500); }
  for (const l of langs) for (const page of ['cart', '']) {
    await p.goto(`${H}/${l ? l + '/' : ''}${page}${Q}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1800); n++;
    const r = await p.evaluate(() => ({t: String(Shopify.theme.id), bars: [...document.querySelectorAll('.mp-freebar--veh')].map(e => e.innerText), ann: [...document.querySelectorAll('.announcement-bar__text')].map(e => e.innerText)}));
    const w = `${cc} ${cn} ${l || 'es'} ${vw} /${page}`;
    if (r.t !== String(T)) { console.log(`BLIND ${w}: preview not applied (${r.t})`); problems++; continue; }
    if (page === 'cart' && !r.bars.length) { console.log(`BLIND ${w}: no vehicle bar in cart`); problems++; continue; }
    const v = verdict(w, [...r.bars, ...r.ann]); if (v) { problems++; console.log('PROBLEMA ' + v); }
  }
  await c.close();
}
await b.close(); console.log(`cart_mixed: ${problems} problemas (${n} views)`); process.exit(problems ? 1 : 0);

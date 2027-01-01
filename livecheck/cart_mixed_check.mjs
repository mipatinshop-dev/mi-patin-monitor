// 1.01.2027 finding 104: a cart with several vehicles/items must NOT show one vehicle's shipping price (cart said 40 €, checkout 55 €).
// It may only show «shipping total is calculated at checkout». Usage: node cart_mixed_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
export function verdict(lang, texts) { // texts: innerText of every .mp-freebar in the cart
  const bad = texts.filter(t => /\d[\d.,]*\s*€|€\s*\d/.test(t));
  return bad.length ? `${lang}: mixed cart shows a shipping price in the cart bar: ${bad[0].replace(/\s+/g, ' ').slice(0, 80)}` : null;
}
if (process.argv[2] === '--selftest') {
  const bad = verdict('es', ['Envío 40 € · entrega en 5 días laborables\n\nCon varios artículos o vehículos, el coste de envío total se calcula al pagar.']);
  const good = verdict('es', ['Con varios artículos o vehículos, el coste de envío total se calcula al pagar.']);
  const ok = bad && !good; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es';
const LANGS = ['', 'en', 'pt', 'fr', 'de', 'it', 'nl', 'el', 'hr', 'bg', 'pl', 'cs', 'hu', 'ro', 'sv', 'ru', 'uk'];
const get = async u => (await fetch(H + u)).json();
const firstVar = async col => (await get(`/collections/${col}/products.json?limit=8`)).products.flatMap(p => p.variants).find(v => v.available)?.id;
const bike = await firstVar('bicicletas-electricas'), acc = await firstVar('frenos'), acc2 = await firstVar('cascos');
if (!bike || !acc) { console.log('BLIND: no available variants to build the mixed cart'); process.exit(2); }
const b = await chromium.launch(); let problems = 0, n = 0;
for (const [vw, langs] of [[390, LANGS], [1280, ['', 'de', 'ru']]]) {
  const c = await b.newContext({locale: 'es-ES', viewport: {width: vw, height: 900}});
  await c.addCookies([{name: 'localization', value: 'BE', domain: 'tienda.mi-patin.es', path: '/'}]);
  const p = await c.newPage();
  await p.goto(`${H}/?preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1200);
  for (const id of [bike, acc, acc2].filter(Boolean)) { await p.evaluate(async id => { await fetch('/cart/add.js', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id, quantity: 1})}); }, id); await p.waitForTimeout(700); }
  for (const l of langs) {
    await p.goto(`${H}/${l ? l + '/' : ''}cart?preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1800); n++;
    const r = await p.evaluate(() => ({t: String(Shopify.theme.id), bars: [...document.querySelectorAll('.mp-freebar--veh')].map(e => e.innerText)}));
    if (r.t !== String(T)) { console.log(`BLIND ${l || 'es'} ${vw}: preview not applied (${r.t})`); problems++; continue; }
    if (!r.bars.length) { console.log(`BLIND ${l || 'es'} ${vw}: no vehicle bar in cart`); problems++; continue; }
    const v = verdict(`${l || 'es'} ${vw}`, r.bars); if (v) { problems++; console.log('PROBLEMA ' + v); }
  }
  await c.close();
}
await b.close(); console.log(`cart_mixed: ${problems} problemas (${n} cart views)`); process.exit(problems ? 1 : 0);

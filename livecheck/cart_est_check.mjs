// 1.01.2027 audit MP06-02: the cart shows a preliminary total «products + standard shipping + small-order surcharge».
// Expected values were taken from the REAL checkout on 1.01 (ES 4,95 -> 11,02; 9,90 -> 13,85; 103,95 -> 103,95; FR 4,95 -> 12,02; 9,90 -> 14,85).
// Usage: node cart_est_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
export function verdict(label, got, want) { return got === want ? null : `${label}: cart estimate ${got === null ? 'missing' : got / 100} != checkout ${want / 100}`; }
if (process.argv[2] === '--selftest') {
  const ok = verdict('x', null, 1102) && verdict('x', 1000, 1102) && !verdict('x', 1102, 1102);
  console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es';
const CASES = [['ES', 1, 1102], ['ES', 2, 1385], ['ES', 21, 10395], ['FR', 1, 1202], ['FR', 2, 1485]]; // [country, qty of the 4,95 item, expected total cents]
const cheap = (await (await fetch(`${H}/collections/frenos/products.json?limit=40`)).json()).products.flatMap(p => p.variants).find(v => v.available && v.price === '4.95');
if (!cheap) { console.log('BLIND: no available 4,95 item to build the cart'); process.exit(2); }
const b = await chromium.launch(); let problems = 0;
for (const [cc, q, want] of CASES) {
  const c = await b.newContext({locale: 'es-ES', viewport: {width: 390, height: 900}});
  await c.addCookies([{name: 'localization', value: cc, domain: 'tienda.mi-patin.es', path: '/'}]);
  const p = await c.newPage();
  for (let i = 0; i < 2; i++) { await p.goto(`${H}/?preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1200); }
  if (String(await p.evaluate(() => Shopify.theme.id)) !== String(T)) { console.log(`BLIND ${cc}: preview not applied`); problems++; await c.close(); continue; }
  await p.evaluate(async ([id, q]) => { await fetch('/cart/add.js', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id, quantity: q})}); }, [cheap.id, q]);
  await p.goto(`${H}/cart?preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(2500);
  const got = await p.evaluate(() => { const e = document.querySelector('.mp-est'); return e ? +e.getAttribute('data-est-total') : null; });
  const v = verdict(`${cc} x${q}`, got, want); if (v) { problems++; console.log('PROBLEMA ' + v); }
  await c.close();
}
await b.close(); console.log(`cart_est: ${problems} problemas (${CASES.length} carts)`); process.exit(problems ? 1 : 0);

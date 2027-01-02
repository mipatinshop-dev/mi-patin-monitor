// 2.01.2027 tester/auditors: the cart and the side cart must show ONE total. Our estimate block (.mp-est: products + shipping) and the theme's own
// «Total estimado» (products only) + its caption «discounts and shipping calculated at checkout» must not appear together: two different totals and a
// «shipping is calculated later» line next to a shown shipping price. Language independent (classes only). Usage: node cart_totals_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
// s = {est: visible .mp-est blocks, native: visible .cart-totals__total rows, note: visible .cart-totals__tax-note}
export function verdict(where, s) {
  if (!s.est) return null;   // no estimate block (vehicles, MT CY TR MA): the theme's own total is the only one
  const out = [];
  if (s.native > 0) out.push('second total (theme «Total estimado») next to the estimate');
  if (s.note > 0) out.push('caption «shipping calculated at checkout» next to the shown shipping');
  if (s.estTotals !== 1) out.push(`estimate block has ${s.estTotals} totals`);
  return out.length ? `${where}: ${out.join('; ')}` : null;
}
if (process.argv[2] === '--selftest') {
  const bad = verdict('x', {est: 1, estTotals: 1, native: 1, note: 1}), bad2 = verdict('x', {est: 1, estTotals: 1, native: 0, note: 1});
  const good = verdict('x', {est: 1, estTotals: 1, native: 0, note: 0}), noest = verdict('x', {est: 0, estTotals: 0, native: 1, note: 1});
  const ok = bad && bad2 && !good && !noest; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es', Q = `?preview_theme_id=${T}`;
const TRIPS = [['', 'ES'], ['en', 'IE'], ['pt', 'PT'], ['fr', 'FR'], ['de', 'DE'], ['it', 'IT'], ['nl', 'NL'], ['el', 'GR'], ['hr', 'HR'], ['bg', 'BG'], ['pl', 'PL'], ['cs', 'CZ'], ['hu', 'HU'], ['ro', 'RO'], ['sv', 'SE'], ['ru', 'ES'], ['uk', 'ES']];
const acc = (await (await fetch(H + '/collections/frenos/products.json?limit=30')).json()).products.flatMap(p => p.variants).filter(v => v.available).map(v => v.id)[0];
if (!acc) { console.log('BLIND: no available accessory'); process.exit(2); }
const S = () => {
  const vis = e => !!(e.offsetParent || e.getClientRects().length) && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden';
  const root = document.querySelector('dialog[open]') || document;
  const q = s => [...root.querySelectorAll(s)].filter(vis);
  return {t: String(Shopify.theme.id), est: q('.mp-est').length, estTotals: q('.mp-est__t').length, native: q('.cart-totals__total').length, note: q('.cart-totals__tax-note').length};
};
const b = await chromium.launch(); let problems = 0, n = 0;
for (const vw of [390, 1280]) for (const [l, cc] of TRIPS.filter((_, i) => vw === 390 || [0, 4, 10].includes(i))) {
  const c = await b.newContext({locale: 'es-ES', viewport: {width: vw, height: 900}});
  await c.addCookies([{name: 'localization', value: cc, domain: 'tienda.mi-patin.es', path: '/'}]);
  const p = await c.newPage();
  for (let i = 0; i < 2; i++) { await p.goto(`${H}/${Q}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1200); }
  await p.evaluate(async id => { await fetch('/cart/add.js', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id, quantity: 1})}); }, acc);
  const w = `${cc} ${l || 'es'} ${vw}`;
  await p.goto(`${H}/${l ? l + '/' : ''}cart${Q}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(2500); n++;
  let r = await p.evaluate(S);
  if (r.t !== String(T)) { console.log(`BLIND ${w}: preview not applied (${r.t})`); problems++; }
  else if (!r.est && !['CY', 'MT'].includes(cc)) { console.log(`BLIND ${w} /cart: no estimate block`); problems++; }
  else { const v = verdict(w + ' /cart', r); if (v) { problems++; console.log('PROBLEMA ' + v); } }
  // side cart: any page that is not the cart
  await p.goto(`${H}/${l ? l + '/' : ''}collections/frenos${Q}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(2500); n++;
  await p.addStyleTag({content: '[id*="shopify-pc"]{display:none!important}'}).catch(() => {});
  const opened = await p.click('cart-icon, .header-actions__cart-icon, a[href$="/cart"][aria-haspopup], [aria-controls*="cart-drawer"]', {timeout: 5000}).then(() => true).catch(() => false);
  await p.waitForTimeout(2500);
  r = await p.evaluate(S);
  if (!opened || !r.est) { console.log(`BLIND ${w} side cart: ${opened ? 'no estimate block' : 'could not open'}`); problems++; }
  else { const v = verdict(w + ' side cart', r); if (v) { problems++; console.log('PROBLEMA ' + v); } }
  await c.close(); await new Promise(r => setTimeout(r, 1500));
}
await b.close(); console.log(`cart_totals: ${problems} problemas (${n} views)`); process.exit(problems ? 1 : 0);

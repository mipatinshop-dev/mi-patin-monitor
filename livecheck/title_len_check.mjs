// 1.01.2027 SEO + MP06-04: <title> <= 70 chars on product pages; MerchantReturnPolicy must say ReturnFeesCustomerResponsibility (buyer pays return). Usage: node title_len_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
export const verdict = (u, r) => { const p = []; if (r.t > 70) p.push(`${u}: title ${r.t} chars`); if (r.rf && r.rf !== 'ReturnFeesCustomerResponsibility') p.push(`${u}: returnFees ${r.rf}`); return p; };
if (process.argv[2] === '--selftest') {
  const ok = verdict('/a', {t: 80, rf: 'ReturnShippingFees'}).length === 2 && verdict('/a', {t: 60, rf: 'ReturnFeesCustomerResponsibility'}).length === 0;
  console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es';
const b = await chromium.launch(); const c = await b.newContext({locale: 'es-ES'}); await c.addCookies([{name: 'localization', value: 'ES', domain: 'tienda.mi-patin.es', path: '/'}]);
const pg = await c.newPage(); await pg.goto(H + '/', {waitUntil: 'domcontentloaded'});
const hs = await pg.evaluate(async () => (await (await fetch('/collections/all/products.json?limit=40')).json()).products.map(x => '/products/' + x.handle));
let n = 0, probs = 0;
for (let i = 0; i < hs.length; i++) {
  const u = hs[i]; for (let k = 0; k < (i ? 1 : 2); k++) await pg.goto(`${H}${u}?preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'});
  const r = await pg.evaluate(() => ({t: document.title.length, rf: (document.body.innerHTML.match(/"returnFees":"https:\/\/schema.org\/(\w+)/) || [])[1] || '', th: Shopify.theme.id}));
  if (String(r.th) !== String(T)) { console.log('BLIND: preview not applied ' + u); process.exit(2); }
  n++; for (const v of verdict(u, r)) { probs++; console.log('PROBLEMA ' + v); }
}
await b.close(); console.log(`title_len: ${probs} problemas (${n} pages)`); process.exit(probs ? 1 : 0);

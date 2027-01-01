// 1.01.2027 audit MP06-06/07 + eWheel homologation: (a) DGT badge/box only for SKUs with confirmed ES homologation; (b) empty search shows <=6 neutral items, no chargers;
// (c) home scooters row: no empty slot on PC, at most 2 sold-out cards when something is in stock. Usage: node home_cert_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
const OK_CERT = ['kqi-100p-es', 'kqi-100f-es', 'kqi-300p-es', 'kqi-300x-es', 'kqi2-pro-es', 'kqi-air-x-es'];
export const certOk = (handle) => OK_CERT.some(s => handle.includes(s));
export function verdict({cert, search, row}) { // cert:[{handle,shown}], search:{n,titles}, row:{n,out,lefts,rights,w}
  const p = [];
  for (const c of cert) if (c.shown && !certOk(c.handle)) p.push(`DGT claim on unconfirmed ${c.handle}`);
  if (search.n > 6) p.push(`empty search shows ${search.n} items`);
  if (search.titles.some(t => /cargador/i.test(t))) p.push('empty search lists chargers');
  if (row.n && row.out > 2 && row.n - row.out > 0) p.push(`home row: ${row.out} sold-out cards`);
  if (row.n && row.n < 5 && row.w > 1100 && row.rights[row.rights.length - 1] < row.w - 120) p.push('home row: empty slot on the right');
  return p;
}
if (process.argv[2] === '--selftest') {
  const badRow = {n: 4, out: 2, rights: [300, 600, 900, 1000], w: 1280}, goodRow = {n: 4, out: 2, rights: [300, 600, 900, 1241], w: 1280};
  const bad = verdict({cert: [{handle: 'patinete-niu-kqi-200p-es-gy', shown: true}], search: {n: 50, titles: ['Cargador 36V']}, row: badRow});
  const good = verdict({cert: [{handle: 'patinete-niu-kqi-200p-es-gy', shown: false}, {handle: 'patinete-niu-kqi2-pro-es-gy', shown: true}], search: {n: 6, titles: ['Casco']}, row: goodRow});
  const ok = bad.length === 4 && good.length === 0; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL ' + bad.length + " " + good.length); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es';
const b = await chromium.launch(); const c = await b.newContext({locale: 'es-ES', viewport: {width: 1280, height: 900}});
await c.addCookies([{name: 'localization', value: 'ES', domain: 'tienda.mi-patin.es', path: '/'}]);
const pg = await c.newPage();
const go = async (u) => { for (let i = 0; i < 2; i++) { await pg.goto(`${H}${u}${u.includes('?') ? '&' : '?'}preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'}); await pg.waitForTimeout(1800); } };
await go('/');
if (String(await pg.evaluate(() => Shopify.theme.id)) !== String(T)) { console.log('BLIND: preview not applied'); process.exit(2); }
const row = await pg.evaluate(() => { const li = [...document.querySelectorAll('.mp-h3-sc > li')].filter(e => e.getBoundingClientRect().width > 0); return {n: li.length, out: li.filter(e => /agotado/i.test(e.innerText)).length, rights: li.map(e => Math.round(e.getBoundingClientRect().right)), w: innerWidth}; });
const cert = [];
const hs = await pg.evaluate(async () => { const r = await (await fetch('/collections/patinetes-electricos/products.json?limit=250')).json(); return r.products.map(p => p.handle).filter(h => /kqi/.test(h)); });
for (const h of hs) { await go('/products/' + h); cert.push({handle: h, shown: await pg.evaluate(() => document.querySelectorAll('.mp-dgt').length > 0 || document.body.innerHTML.includes('B1110')) }); }
await go('/search?q=ZZQA-MP-241226-NA');
const search = await pg.evaluate(() => { const li = [...document.querySelectorAll('.product-grid__item')]; return {n: li.length, titles: li.map(e => e.innerText.slice(0, 60))}; });
await b.close();
const probs = verdict({cert, search, row}); probs.forEach(x => console.log('PROBLEMA ' + x));
console.log(`home_cert: ${probs.length} problemas (${cert.length} scooters, row ${row.n}, search ${search.n})`); process.exit(probs.length ? 1 : 0);

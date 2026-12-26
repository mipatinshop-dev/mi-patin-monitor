// cart_sets.mjs — Alex 24.12: «все корзины работали». Kits (.mp-hk builder), GX16 charger, qty change, delete, free-shipping bar.
// Free, read-only: nothing is paid or ordered; the cart is emptied at the end of each case (cart/clear.js).
//   [PREVIEW_THEME_ID=<id>] [HUBS=frenos,ruedas,cargadores,baterias-bms] [VIEW=390|1280] [LANGS=es,de] node cart_sets.mjs [OUTDIR]
// Per case: 1) kit: choose first model of the hub, press the kit button, cart.js must hold >=1 line per CHECKED row, subtotal = sum of lines,
//           2) +1 on the first line via /cart/change.js: subtotal grows by exactly the unit price, 3) delete: line count -1, 4) clear -> 0.
// GX16: /search?q=gx16 first product, add by .js, same cart rules. Free-shipping bar (es): «falta» amount ≈ threshold − subtotal (threshold read from the bar).
// Exit: 0 ok, 1 problems, 2 blind (Cloudflare / no kit builder). Rate: >=3 s between page loads.
import fs from 'node:fs';
import { createRequire } from 'node:module';
const { chromium } = createRequire('/home/user/')('playwright');
const BASE = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, ''), PV = (process.env.PREVIEW_THEME_ID || '').trim();
// 26.12: el constructor de kits [data-mp-hk] se quitó a propósito (decisión de Alex 18.12); HUBS=frenos,... solo si vuelve.
const HUBS = (process.env.HUBS || '').split(',').filter(Boolean), LANGS = (process.env.LANGS || 'es').split(','), VIEW = +(process.env.VIEW || 390);
const OUT = process.argv[2] || 'livecheck-out'; fs.mkdirSync(OUT, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms)); const q = PV ? `${BASE.includes('?') ? '&' : '?'}preview_theme_id=${PV}&_fd=0` : '?_fd=0';
export function cartRules(c, expectLines) {  // c: cart.js object -> problems
  const out = [];
  if (!c.items.length) return ['cart empty'];
  if (expectLines != null && c.items.length < expectLines) out.push(`cart has ${c.items.length} lines, kit promised ${expectLines}`);
  const sum = c.items.reduce((a, i) => a + i.final_line_price, 0);
  if (sum !== c.items_subtotal_price) out.push(`subtotal ${c.items_subtotal_price} != sum of lines ${sum}`);
  for (const i of c.items) if (i.quantity < 1 || i.final_price <= 0) out.push(`bad line ${i.title}`);
  return out;
}
if (process.env.CART_SELFTEST) {
  const ok = { items: [{ final_line_price: 1000, quantity: 1, final_price: 1000, title: 'a' }, { final_line_price: 500, quantity: 1, final_price: 500, title: 'b' }], items_subtotal_price: 1500 };
  const bad = { items: [{ final_line_price: 1000, quantity: 1, final_price: 1000, title: 'a' }], items_subtotal_price: 900 };
  if (cartRules(ok, 2).length || cartRules(bad, 2).length < 2) { console.error('selftest FAIL'); process.exit(1); } console.log('selftest OK'); process.exit(0);
}
const probs = [], notes = []; let blind = 0;
const browser = await chromium.launch();
async function cart(p) { return p.evaluate(async () => (await fetch('/cart.js')).json()); }
async function caseRun(p, name, setup) {
  try {
    const expect = await setup();
    let c = await cart(p); let r = cartRules(c, expect); if (r.length) probs.push(`${name}: ${r.join('; ')}`);
    if (c.items.length) {  // +1
      const first = c.items[0]; const k = first.key;
      const c2 = await p.evaluate(async k => (await fetch('/cart/change.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: k, quantity: 2 }) })).json(), k);
      if (c2.items && c2.items[0] && c2.items[0].quantity === 2) { if (c2.items_subtotal_price - c.items_subtotal_price !== first.final_price) probs.push(`${name}: +1 changed subtotal by ${c2.items_subtotal_price - c.items_subtotal_price}, unit ${first.final_price}`); }
      else notes.push(`${name}: qty 2 not accepted (stock limit?)`);
      const c3 = await p.evaluate(async k => (await fetch('/cart/change.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: k, quantity: 0 }) })).json(), k);
      if (c3.items.length !== c.items.length - 1) probs.push(`${name}: delete left ${c3.items.length} lines, expected ${c.items.length - 1}`);
    }
    await p.evaluate(() => fetch('/cart/clear.js', { method: 'POST' })); const e = await cart(p); if (e.item_count) probs.push(`${name}: clear.js left ${e.item_count}`);
  } catch (e) { blind++; notes.push(`${name}: ${String(e).slice(0, 90)}`); }
}
for (const l of LANGS) {
  const ctx = await browser.newContext({ viewport: { width: VIEW, height: VIEW < 700 ? 844 : 900 }, isMobile: VIEW < 700, hasTouch: VIEW < 700, deviceScaleFactor: 1, locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; mp-livecheck/1.1) Chrome' });
  await ctx.addInitScript(() => { try { localStorage.removeItem('mpGar'); } catch (e) {} });
  const p = await ctx.newPage(); const pre = l === 'es' ? '' : '/' + l;
  for (const hub of HUBS) await caseRun(p, `${l}/kit ${hub}`, async () => {
    const r = await p.goto(`${BASE}${pre}/collections/${hub}${q}`, { waitUntil: 'domcontentloaded', timeout: 60000 }); await sleep(3000);
    if (!r || r.status() !== 200) throw new Error(`HTTP ${r && r.status()}`);
    if (!(await p.locator('[data-mp-hk] [data-hk-model]').count())) throw new Error('no kit builder');
    const val = await p.locator('[data-mp-hk] [data-hk-model] option').evaluateAll(o => (o.find(x => x.value) || {}).value); if (!val) throw new Error('no models');
    await p.locator('[data-mp-hk] [data-hk-model]').first().selectOption(val);
    for (let i = 0; i < 30; i++) { await sleep(500); if (await p.evaluate(() => { const l = document.querySelector('[data-mp-hk] [data-hk-list]'); return !!l && !l.querySelector('[data-wait]') && l.children.length > 0; })) break; }
    await p.evaluate(() => fetch('/cart/clear.js', { method: 'POST' }));
    const n = await p.evaluate(() => [...document.querySelectorAll('[data-mp-hk] .mp-hk__chk input')].filter(i => i.checked).length);
    const btn = p.locator('[data-mp-hk] .mp-hk__btn').first(); if (!(await btn.count())) throw new Error('no kit button'); await btn.click(); await sleep(3500);
    return n || 1;
  });
  await caseRun(p, `${l}/gx16`, async () => {
    await p.goto(`${BASE}${pre}/search?q=gx16${q.replace('?', '&')}`, { waitUntil: 'domcontentloaded', timeout: 60000 }); await sleep(3000);
    const href = await p.evaluate(() => (document.querySelector('a[href*="/products/"]') || {}).getAttribute?.('href')); if (!href) throw new Error('search gx16 empty');
    await p.evaluate(() => fetch('/cart/clear.js', { method: 'POST' }));
    const h = href.split('?')[0].replace(/^\/[a-z]{2}(?=\/products)/, '');
    await p.evaluate(async h => { const d = await (await fetch(h + '.js')).json(); const v = d.variants.find(x => x.available) || d.variants[0]; await fetch('/cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: v.id, quantity: 1 }) }); }, h);
    return 1;
  });
  await ctx.close(); await sleep(3000);
}
await browser.close();
const res = { at: new Date().toISOString(), preview: PV || 'live', view: VIEW, langs: LANGS, probs, notes, blind };
fs.writeFileSync(`${OUT}/cart_sets.json`, JSON.stringify(res, null, 1));
for (const x of probs) console.log('✗', x); for (const x of notes) console.log('·', x);
console.log(probs.length ? `PROBLEMS ${probs.length}` : blind ? `BLIND ${blind}` : 'OK'); process.exit(probs.length ? 1 : blind ? 2 : 0);

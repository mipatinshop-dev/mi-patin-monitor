// mob_cart.mjs — phone cart ergonomics (audit 24.12 MOB-01/02). Free, read-only: adds one item by /cart/add.js, opens /cart, empties it.
// Rules (390/430/320 px, touch): 1) the fixed pay bar must not be taller than the page reserve (padding-bottom of .cart-page)
// -> the footer's last lines (phone, e-mail, terms) would sit under the bar; 2) +/- and «Eliminar» >= 44 px; 3) bottom-nav label >= 10.5 px
// and not clipped, button >= 44 px high. Usage: [LANGS=es,de] [PREVIEW_THEME_ID=id] node mob_cart.mjs   |   MOB_SELFTEST=1 node mob_cart.mjs
import { createRequire } from 'node:module';
export function rules(m) {  // m: {w, barH, reserve, qty:[{w,h}], rm:[{w,h}], nav:[{fs,h,clip}]}
  const out = [];
  if (m.barH != null && m.barH > m.reserve + 2) out.push(`pay bar ${m.barH}px > reserve ${m.reserve}px: the last ${m.barH - m.reserve}px of the page sit under the bar`);
  for (const b of [...m.qty, ...m.rm]) if (b.w < 44 || b.h < 44) out.push(`tap target ${b.w}x${b.h} < 44`);
  for (const n of m.nav) { if (n.fs < 10.5) out.push(`bottom-nav label ${n.fs}px < 10.5`); if (n.h < 44) out.push(`bottom-nav button ${n.h}px < 44`); if (n.clip) out.push('bottom-nav label clipped'); }
  return [...new Set(out)];
}
if (process.env.MOB_SELFTEST) {
  const good = { barH: 84, reserve: 84, qty: [{ w: 44, h: 44 }], rm: [{ w: 44, h: 44 }], nav: [{ fs: 11, h: 46, clip: false }] };
  const bad = { barH: 142, reserve: 84, qty: [{ w: 36, h: 36 }], rm: [], nav: [{ fs: 9.5, h: 46, clip: true }] };
  if (rules(good).length) { console.error('selftest: good sample flagged', rules(good)); process.exit(1); }
  if (rules(bad).length < 4) { console.error('selftest: bad sample not caught', rules(bad)); process.exit(1); }
  console.log('selftest OK'); process.exit(0);
}
const { chromium } = createRequire('/home/user/')('playwright');
const B = 'https://tienda.mi-patin.es', PROD = 'cargador-36v-3a-original-ninebot-g65', T = process.env.PREVIEW_THEME_ID ? `&preview_theme_id=${process.env.PREVIEW_THEME_ID}` : '';
const LANGS = (process.env.LANGS || 'es,de,ru,ar').split(','), SIZES = [[320, 568], [390, 844], [430, 932]];
const sleep = ms => new Promise(r => setTimeout(r, ms)); const browser = await chromium.launch(); let bad = 0;
for (const l of LANGS) for (const [w, h] of SIZES) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }); const p = await ctx.newPage(); const pre = l === 'es' ? '' : '/' + l;
  try {
    await p.goto(`${B}/products/${PROD}?_fd=0${T}`, { waitUntil: 'domcontentloaded', timeout: 45000 }); await sleep(2000);
    await p.evaluate(async pr => { const d = await (await fetch(pr + '.js')).json(); const v = d.variants.find(x => x.available) || d.variants[0]; await fetch('/cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: v.id, quantity: 1 }) }); }, `/products/${PROD}`);
    const m = { w };
    await p.goto(`${B}${pre}/cart?_fd=0${T}`, { waitUntil: 'domcontentloaded', timeout: 45000 }); await sleep(2500);
    Object.assign(m, await p.evaluate(() => { const bar = document.querySelector('.cart__ctas'), pg = document.querySelector('.cart-page'); const fixed = bar && getComputedStyle(bar).position === 'fixed';
      const sz = e => { const b = e.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; };
      return { barH: fixed ? Math.round(bar.getBoundingClientRect().height) : null, reserve: pg ? parseFloat(getComputedStyle(pg).paddingBottom) : 0,
        qty: [...document.querySelectorAll('button[name=minus],button[name=plus]')].map(sz), rm: [...document.querySelectorAll('.cart-page a,.cart-page button')].filter(e => /elimin|remove|entfern|удал|убрать|إزالة/i.test((e.getAttribute('aria-label') || '') + e.textContent)).slice(0, 1).map(sz), nav: [] }; }));
    await p.goto(`${B}${pre}/?_fd=0${T}`, { waitUntil: 'domcontentloaded', timeout: 45000 }); await sleep(2500);
    m.nav = await p.evaluate(() => [...document.querySelectorAll('.mp-tabs a,.mp-tabs button')].map(a => { const s = [...a.querySelectorAll('span,small,div')].find(x => !x.children.length && x.textContent.trim()) || a; const b = a.getBoundingClientRect(); return { fs: parseFloat(getComputedStyle(s).fontSize), h: Math.round(b.height), clip: s.scrollWidth > s.clientWidth + 1 }; }));
    const r = rules(m); if (r.length) { bad++; console.log(`✗ ${l} ${w}px: ${r.join('; ')}`); } else console.log(`✓ ${l} ${w}px`);
  } catch (e) { bad++; console.log(`? ${l} ${w}px: ${String(e).slice(0, 80)}`); }
  await ctx.close(); await sleep(3000);
}
await browser.close(); console.log(bad ? `PROBLEMS ${bad}` : 'OK'); process.exit(bad ? 1 : 0);

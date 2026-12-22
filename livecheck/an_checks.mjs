// 21.12 gate step (R38): audit items fixed in «an»: (1) scooter row on the home has no empty places, (2) sticky add-to-cart bar never covers the footer's last lines (PC),
// (3) «online shop» pill keeps >=8 px from the language button and does not overlap the logo (phone, 10 languages), (4) RU/UK delivery wording «2–3 рабочих дня».
// Usage: node an_checks.mjs <themeId|live>
import { chromium, devices } from 'playwright';
const id = process.argv[2] || 'live'; const q = id === 'live' ? '' : `?preview_theme_id=${id}`; const out = [];
const b = await chromium.launch(); const sleep = ms => new Promise(r => setTimeout(r, ms));
// (1) home scooter row, PC
{ const c = await b.newContext({ viewport: { width: 1280, height: 900 }, userAgent: 'mp-livecheck/1.1', locale: 'es-ES' }); const p = await c.newPage();
  await p.goto(`https://tienda.mi-patin.es/${q}`, { waitUntil: 'load', timeout: 90000 }); await p.waitForTimeout(2500);
  const n = await p.evaluate(() => { const u = document.querySelector('ul.mp-h3-sc'); return u ? u.querySelectorAll(':scope > li').length : -1; });
  console.log('home scooter row items:', n); if (n >= 0 && n < 4) out.push(`home: scooter row has ${n} items (<4: empty places)`); if (n < 0) out.push('home: scooter row not found');
  await c.close(); }
await sleep(2500);
// (2) sticky bar vs footer, PC
{ const c = await b.newContext({ viewport: { width: 1280, height: 800 }, userAgent: 'mp-livecheck/1.1', locale: 'es-ES' }); const p = await c.newPage();
  await p.goto(`https://tienda.mi-patin.es/products/patinete-niu-kqi2-pro-es-gy${q}`, { waitUntil: 'load', timeout: 90000 }); await p.waitForTimeout(2000);
  for (let i = 0; i < 3; i++) { await p.evaluate(() => { const f = document.querySelector('footer') || document.querySelector('[class*=footer-group]'); if (f) f.scrollIntoView({ block: 'end' }); window.scrollBy(0, 99999); }); await p.waitForTimeout(1200); }
  const r = await p.evaluate(() => { const bar = document.querySelector('.sticky-add-to-cart__bar'); const br = bar ? bar.getBoundingClientRect() : null; const vis = bar && br.height > 0 && getComputedStyle(bar).visibility !== 'hidden' && getComputedStyle(bar.closest('sticky-add-to-cart') || bar).opacity !== '0';
    const f = document.querySelector('footer') || document.querySelector('[class*=footer-group]'); const last = f ? [...f.querySelectorAll('a,p,input,small,span')].filter(e => e.getBoundingClientRect().height > 0).map(e => e.getBoundingClientRect()).sort((a, b) => b.bottom - a.bottom)[0] : null;
    return { vis, barTop: br && Math.round(br.top), lastBottom: last && Math.round(last.bottom), vh: innerHeight, pb: f ? getComputedStyle(f).paddingBottom : '' }; });
  console.log('sticky:', JSON.stringify(r)); if (r.vis && r.lastBottom && r.barTop < r.vh && r.barTop < r.lastBottom - 1) out.push(`product PC: sticky bar (top ${r.barTop}) covers footer content (bottom ${r.lastBottom})`);
  await c.close(); }
await sleep(2500);
// (3) pill on phone
for (const l of ['en', 'de', 'ru', 'fr', 'el', 'pl', 'hu', 'hr', 'tr']) {
  const c = await b.newContext({ ...devices['iPhone 12'], viewport: { width: 390, height: 844 }, userAgent: 'mp-livecheck/1.1', locale: 'es-ES' }); const p = await c.newPage();
  try { await p.goto(`https://tienda.mi-patin.es/${l}/${q}`, { waitUntil: 'load', timeout: 60000 }); await p.waitForTimeout(1200);
    const r = await p.evaluate(() => { const t = document.querySelector('[data-mp-logo-tag]'); if (!t) return null; const w = t.closest('.mp-lgw'); const lg = w.firstElementChild.getBoundingClientRect(); const tg = t.getBoundingClientRect();
      const next = [...document.querySelectorAll('header button, header a, header summary')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !w.contains(e) && Math.abs(r.top - tg.top) < 40 && r.left >= tg.left - 1; }).map(e => e.getBoundingClientRect()).sort((a, b) => a.left - b.left)[0];
      const inter = Math.min(lg.right, tg.right) > Math.max(lg.left, tg.left) && Math.min(lg.bottom, tg.bottom) > Math.max(lg.top, tg.top); return { overlap: inter ? Math.round(Math.min(lg.bottom, tg.bottom) - Math.max(lg.top, tg.top)) : 0, gap: next ? Math.round(next.left - tg.right) : 99 }; });
    if (r && (r.overlap > 0 || r.gap < 8)) out.push(`pill ${l}: overlap ${r.overlap}px, gap to language button ${r.gap}px`); }
  catch (e) { out.push(`pill ${l}: ${e.message.slice(0, 50)}`); }
  await c.close(); await sleep(2000);
}
// (4) RU/UK plural
for (const l of ['ru', 'uk']) {
  const c = await b.newContext({ userAgent: 'mp-livecheck/1.1', locale: 'es-ES' }); const p = await c.newPage();
  await p.goto(`https://tienda.mi-patin.es/${l}/products/patinete-niu-kqi2-pro-es-gy${q}`, { waitUntil: 'load', timeout: 90000 }); await p.waitForTimeout(1500);
  const t = await p.evaluate(() => document.body.innerText);
  const bad = t.match(/[2-4]\s*(?:–|-)?\s*[2-4]?\s*(рабочих дней|робочих днів)/g); if (bad) out.push(`${l}: wrong plural «${bad[0]}»`);
  console.log(l, 'plural ok:', !bad); await c.close(); await sleep(2000);
}
await b.close(); console.log(out.length ? out.join('\n') : 'an_checks: 0 problems'); process.exit(out.length ? 1 : 0);

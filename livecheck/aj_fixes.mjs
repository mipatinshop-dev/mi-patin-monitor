// 20.12 gate: Fable aj audit I-1 (PDP compare table label visible @1280), I-2 (collection compare table has online label), I-3 (picker result title >=140px @390), I-4 (sticky bar title not cut mid-word @390)
import { chromium } from 'playwright';
const id = process.argv[2]; const B = 'https://tienda.mi-patin.es'; const q = `?preview_theme_id=${id}`;
const probs = []; const br = await chromium.launch();
async function page(vp, url, mobile) {
  const ctx = await br.newContext({ viewport: vp, locale: 'es-ES', userAgent: 'mp-livecheck/1.1', isMobile: !!mobile }); const p = await ctx.newPage();
  await p.goto(B + url + q, { waitUntil: 'domcontentloaded', timeout: 60000 }); await p.waitForTimeout(3500);
  try { await p.click('button:has-text("Rechazar")', { timeout: 1500 }); } catch {} return p;
}
for (const l of ['', '/de']) {
  let p = await page({ width: 1280, height: 900 }, `${l}/products/patinete-niu-kqi2-pro-es-gy`);
  const r = await p.evaluate(() => { const w = document.querySelector('.mp-pc__tw'); return w ? { s: w.scrollWidth, c: w.clientWidth } : null; });
  if (r && r.s > r.c + 2) probs.push(`I-1 [${l || 'es'}]: tabla comparativa con scroll horizontal ${r.s}>${r.c}`);
  await p.context().close();
  p = await page({ width: 1280, height: 900 }, `${l}/collections/patinetes-electricos`);
  const n = await p.evaluate(() => document.querySelectorAll('.mp-sl__tp .mp-online').length);
  if (n < 3) probs.push(`I-2 [${l || 'es'}]: tabla de colección sin etiqueta «solo online» (${n})`);
  await p.context().close();
}
let p = await page({ width: 390, height: 800 }, '/collections/cargadores', true);
try { await p.click('[data-top] button >> nth=0', { timeout: 3000 }); await p.waitForTimeout(1500); } catch {}
const widths = await p.evaluate(() => [...document.querySelectorAll('.mp-chg__it > div')].filter(e => e.offsetWidth).slice(0, 6).map(e => e.offsetWidth));
if (widths.length && Math.min(...widths) < 140) probs.push(`I-3: título del selector de cargadores en ${Math.min(...widths)} px (<140)`);
await p.context().close();
p = await page({ width: 390, height: 800 }, '/products/patinete-niu-kqi2-pro-es-gy', true); await p.evaluate(() => window.scrollBy(0, 1500)); await p.waitForTimeout(800);
const st = await p.evaluate(() => { const e = document.querySelector('.sticky-add-to-cart__title'); return e ? { v: e.offsetWidth, h: getComputedStyle(e).display } : null; });
if (st && st.h !== 'none' && st.v < 100) probs.push(`I-4: título de la barra fija en ${st.v} px`);
await br.close(); console.log(probs.length ? probs.join('\n') : 'aj_fixes: 0 problems'); process.exit(probs.length ? 1 : 0);

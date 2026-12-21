// 20.12 gate step: LCP regression guard (Pixel 5 emulation, no throttling = lab baseline measured 20.12 on «ak»: home ~1.4–2.5 s, collection ~1.3–1.7 s).
// Usage: node lcp_check.mjs <themeId|live>. Fails if the median of 2 runs exceeds the limit, or HTML > 800 KB, or scripts without defer/async/module > 45 on the page.
import { chromium, devices } from 'playwright';
const id = process.argv[2] || 'live'; const q = id === 'live' ? '' : `?preview_theme_id=${id}`;
const pages = [['home', '', 3200, 800], ['cargadores', 'collections/cargadores', 3000, 1150], ['producto', 'products/botonera-bsk321-con-intermitentes-luz-y-claxon-con-conector-sm-1-5m', 3200, 800]];
const b = await chromium.launch(); const out = [];
for (const [n, path, lim, maxkb] of pages) {
  const ts = []; let kb = 0, sync = 0, el = '';
  for (let i = 0; i < 2; i++) {
    const c = await b.newContext({ ...devices['Pixel 5'], locale: 'es-ES' }); const p = await c.newPage();
    await p.addInitScript(() => { window.__t = 0; window.__e = ''; new PerformanceObserver(l => { const e = l.getEntries().pop(); window.__t = Math.round(e.startTime); window.__e = e.element ? e.element.tagName + '.' + String(e.element.className).slice(0, 30) : ''; }).observe({ type: 'largest-contentful-paint', buffered: true }); });
    try {
      const r = await p.goto(`https://tienda.mi-patin.es/${path}${q}`, { waitUntil: 'load', timeout: 90000 }); await p.waitForTimeout(3000);
      const html = await r.text(); kb = Math.round(html.length / 1024);
      sync = (html.match(/<script(?![^>]*(defer|async|type="module"|type="application\/(ld\+)?json"|type="importmap"))[^>]*\ssrc=/g) || []).length;
      ts.push(await p.evaluate(() => window.__t)); el = await p.evaluate(() => window.__e);
    } catch (e) { out.push(`${n}: load error ${e.message.slice(0, 50)}`); }
    await c.close();
  }
  if (!ts.length) continue; ts.sort((a, c) => a - c); const med = ts[Math.floor(ts.length / 2)];
  console.log(`${n}: LCP ${ts.join('/')} ms (${el}), HTML ${kb} KB, blocking external scripts ${sync}`);
  if (med > lim) out.push(`${n}: LCP ${med} ms > ${lim} ms (${el})`);
  if (kb > maxkb) out.push(`${n}: HTML ${kb} KB > ${maxkb} KB (baseline 20.12: home 653, collection 1084 = 24 cards x ~20 KB, product 614)`);
  if (sync > 45) out.push(`${n}: ${sync} blocking external scripts > 45`);
}
await b.close(); console.log(out.length ? out.join('\n') : 'lcp: 0 problems'); process.exit(out.length ? 1 : 0);

// JS console gate (17.12): every page type on the COPY (PREVIEW_THEME_ID) at 390 and 1280, es + ar:
// uncaught exceptions (pageerror) and console.error = errors. Network noise of hosts blocked in the container/adblock is ignored.
// usage: PREVIEW_THEME_ID=<id> node console.mjs [OUTDIR]
import { chromium } from 'playwright';
import fs from 'fs';
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const PV = (process.env.PREVIEW_THEME_ID || '').trim();
const OUT = process.argv[2] || 'livecheck-out';
const LANGS = (process.env.CONSOLE_LANGS || 'es,ar').split(',');
const PAGES = ['/', '/collections/all', '/collections/cargadores', '/collections/frenos', '/collections/xiaomi', '/collections/xiaomi-m365',
  '/collections/xiaomi-m365/tipo-ruedas', '/collections/patinetes-electricos', '/collections/bicicletas-electricas', '/collections',
  '/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi', '/products/cargador-xiaomi-mi3-36v-1-3a-salida-41v-original', '/products/patinete-niu-kqi-100p-es-gy',
  '/search?q=xiaomi', '/search?q=zzqqxxw', '/cart', '/blogs/blog', '/blogs/blog/casco-luces-chaleco-patinete-electrico',
  '/pages/envios', '/pages/contact', '/pages/preguntas-frecuentes', '/esta-pagina-no-existe-xyz'];
const NOISE = /ERR_TUNNEL|ERR_CONNECTION|ERR_BLOCKED|ERR_ABORTED|net::|status of 40[34]|monorail|otlp|shopifysvc|shopifycdn|googletagmanager|google-analytics|facebook|doubleclick|Failed to load resource|preview_bar|CORS policy|third-party cookie|bugsnag|preview-bar|exporting metrics|Framing 'https:\/\/shop\.app|shop\.app/i;
const errors = [];
const browser = await chromium.launch();
for (const w of [390, 1280]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: 900 }, locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; mp-livecheck/1.1) Chrome' });  // 18.12: without it Cloudflare shows «Just a moment» = 194 false errors
  for (const l of LANGS) for (const p of PAGES) {
    const page = await ctx.newPage(); const got = [];
    page.on('pageerror', e => got.push('excepción: ' + String(e.message || e).slice(0, 160)));
    page.on('console', m => { if (m.type() === 'error' && !NOISE.test(m.text())) got.push('console.error: ' + m.text().slice(0, 160)); });
    const path = (l === 'es' ? '' : '/' + l) + p;
    try {
      await page.goto(BASE + path + (PV ? (p.includes('?') ? '&' : '?') + 'preview_theme_id=' + PV : ''), { waitUntil: 'load', timeout: 60000 });
      await page.evaluate(async () => { for (let y = 0; y < 4000; y += 500) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 100)); } });
      await page.waitForTimeout(1200);
      if (PV) { const id = await page.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || '')); if (id !== PV) got.push(`SCRIPT CIEGO: tema ${id || '(sin Shopify.theme)'} en vez de la copia ${PV}`); }
    } catch (e) { got.push('no carga: ' + String(e).slice(0, 100)); }
    for (const g of [...new Set(got)]) errors.push(`[${l} ${w}px] ${path}: ${g}`);
    await page.close();
  }
  await ctx.close();
}
await browser.close();
const md = `## Consola JS${PV ? ' copia ' + PV : ''} (${errors.length})\n` + errors.map(e => '- ' + e).join('\n') + '\n';
fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(OUT + '/console.md', md); console.log(md);
process.exit(errors.length ? 1 : 0);

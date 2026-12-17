// Layout check in real Chromium at phone and desktop width: nothing inside a product card
// may stick out of the card (badges, prices, buttons), and the page must not scroll sideways.
import { chromium } from 'playwright';
import fs from 'fs';
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const PREVIEW = (process.env.PREVIEW_THEME_ID || '').trim();
const U = p => BASE + p + (PREVIEW ? (p.includes('?') ? '&' : '?') + 'preview_theme_id=' + PREVIEW : '');
// after each page: right theme? enough cards/controls? (otherwise the script is blind and would say «0 problems»)
async function guard(page, label, path, push) {
  const g = await page.evaluate(() => ({ id: String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''),
    cards: document.querySelectorAll('product-card, .product-card').length,
    ctrls: document.querySelectorAll('main button, main input:not([type=hidden])').length }));
  if (PREVIEW && g.id !== PREVIEW) push(`${label}: SCRIPT CIEGO: tema ${g.id || '(sin Shopify.theme)'} en vez de la copia ${PREVIEW}`);
  if (/^\/(collections\/[a-z-]+|search\?)/.test(path) && !/blogs/.test(path) && g.cards < 8) push(`${label}: SCRIPT CIEGO: ${g.cards} tarjetas de producto (<8)`);
  if (/^\/products\//.test(path) && g.ctrls < 2) push(`${label}: SCRIPT CIEGO: ${g.ctrls} botones/campos en la ficha (<2)`);
}
const locs = JSON.parse(fs.readFileSync('livecheck-out/issues.json', 'utf8')).locales;
const PAGES = ['/', '/collections/cargadores', '/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi',
  '/blogs/blog/casco-luces-chaleco-patinete-electrico', '/blogs/blog/como-cambiar-camara-rueda-patinete-electrico'];
const CARDS = '.product-card, .mp-kit__card, .mp-prod, .mp-trust__i, .mp-cat, .mp-post';
const issues = [];
const browser = await chromium.launch();
for (const [w, h] of [[390, 844], [1280, 900]]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, userAgent: 'Mozilla/5.0 (compatible; mp-livecheck/1.0) Chrome' });
  const page = await ctx.newPage();
  for (const [loc, prefix] of Object.entries(locs)) {
    for (const p of PAGES) {
      const url = BASE + prefix + p;
      try {
        const resp = await page.goto(U(prefix + p), { waitUntil: 'load', timeout: 45000 });
        if (resp && resp.status() >= 400) { issues.push(`[${loc} ${w}px] ${prefix + p}: HTTP ${resp.status()}`); continue; }
        await page.waitForTimeout(800);
        const found = await page.evaluate((sel) => {
          const out = [];
          if (document.documentElement.scrollWidth > window.innerWidth + 2) out.push(`desplazamiento horizontal ${document.documentElement.scrollWidth}px`);
          // iOS Safari pans the page when any visible element sticks out of the viewport, even if Chromium shows no scroll
          if (window.innerWidth < 990 && getComputedStyle(document.documentElement).overflowX !== 'clip' && getComputedStyle(document.body).overflowX !== 'clip') {
            const W = document.documentElement.clientWidth;
            for (const el of document.querySelectorAll('body *')) {
              const e = el.getBoundingClientRect();
              if (e.width && e.height && e.right > W + 1) { out.push(`elemento fuera de la pantalla (iOS): ${el.tagName}.${(el.className || '').toString().slice(0, 40)} ${Math.round(e.right)}px`); break; }
            }
          }
          for (const card of document.querySelectorAll(sel)) {
            const r = card.getBoundingClientRect();
            if (!r.width || !r.height) continue;
            for (const el of card.querySelectorAll('*')) {
              const cs = getComputedStyle(el);
              if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'absolute' && el.tagName === 'IMG') continue;
              const e = el.getBoundingClientRect();
              if (!e.width || !e.height || !(el.textContent || '').trim()) continue;
              if (e.bottom > r.bottom + 1 || e.right > r.right + 1 || e.left < r.left - 1) {
                out.push(`«${(el.textContent || '').trim().slice(0, 30)}» sale de la tarjeta (${el.className || el.tagName})`);
                break;
              }
            }
          }
          return [...new Set(out)].slice(0, 5);
        }, CARDS);
        for (const f of found) issues.push(`[${loc} ${w}px] ${prefix + p}: ${f}`);
        await guard(page, `[${loc} ${w}px] ${prefix + p}`, p, m => issues.push(m));
      } catch (e) { issues.push(`[${loc} ${w}px] ${prefix + p}: ${String(e).slice(0, 80)}`); }
    }
  }
  await ctx.close();
}
await browser.close();
const rep = `## Maquetación${PREVIEW ? ' COPIA ' + PREVIEW : ''} (${issues.length})\n` + issues.map(i => `- ${i}`).join('\n') + '\n';
fs.appendFileSync('livecheck-out/report.md', rep);
console.log(rep);
process.exit(issues.length ? 1 : 0);

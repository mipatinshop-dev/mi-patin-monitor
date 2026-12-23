// Alignment + spacing check in real Chromium (Alex 17.12: «неровно», «прилипший Avísame»).
// 1. Bullet rows («● En stock» / «● Precio solo online»): stacked siblings that both draw a ::before marker
//    must start their text at the same x (±1.5 px).
// 2. Stacked text rows inside cards / info blocks with the same parent: left edges equal or clearly indented (>24 px).
// 3. Buttons, inputs, selects: at least 4 px from neighbouring visible blocks and from the edge of their bordered box.
// Pages × widths 390/1280 × languages es en ru de ar. Appends to livecheck-out/report.md, writes align.json.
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
  if (PREVIEW && g.id && g.id !== PREVIEW) push(`${label}: tema ${g.id} en vez de la copia ${PREVIEW}`);
  if (/^\/(collections\/[a-z-]+|search\?)/.test(path) && !/blogs/.test(path) && g.cards < 8) push(`${label}: SCRIPT CIEGO: ${g.cards} tarjetas de producto (<8)`);
  if (/^\/products\//.test(path) && g.ctrls < 2) push(`${label}: SCRIPT CIEGO: ${g.ctrls} botones/campos en la ficha (<2)`);
}
const LANGS = (process.env.ALIGN_LANGS || 'es,en,ru,de,ar').split(',');
const PAGES = ['/', '/collections/cargadores', '/collections/bicicletas-electricas', '/collections/xiaomi-m365/tipo-ruedas',
  '/products/cargador-xiaomi-m365-42v-1-5a', '/products/cargador-xiaomi-mi3-36v-1-3a-salida-41v-original',
  '/search?q=casco', '/cart', '/blogs/blog/casco-luces-chaleco-patinete-electrico', '/pages/envios'];
const SKIP = /quantity|swatch|pagination|slideshow|slider|header|drawer|facets|menu|variant|localization|cookie|shopify-pc|mp-fam|visually-hidden|sticky|scroll|carousel/i;
const issues = [];
const browser = await chromium.launch();

function audit(SKIPSRC) {
  const SKIP = new RegExp(SKIPSRC, 'i');
  const out = [];
  const rtl = document.documentElement.dir === 'rtl';
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.05; };
  const skip = el => { for (let e = el; e && e !== document.body; e = e.parentElement) if (SKIP.test(String(e.className)) || SKIP.test(e.tagName)) return true; return false; };
  const name = el => `${el.tagName.toLowerCase()}.${String(el.className).split(' ').filter(Boolean).slice(0, 2).join('.')} «${(el.textContent || el.value || el.placeholder || '').trim().replace(/\s+/g, ' ').slice(0, 28)}»`;
  const textX = el => { const tn = [...el.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
    if (!tn) return null; const rg = document.createRange(); rg.selectNodeContents(tn); const r = rg.getClientRects()[0];
    return r ? (rtl ? r.right : r.left) : null; };
  const edge = r => rtl ? r.right : r.left;
  const main = document.querySelector('main') || document.body;
  // 1 + 2: stacked siblings
  for (const parent of main.querySelectorAll('*')) {
    if (skip(parent)) continue;
    const kids = [...parent.children].filter(vis);
    for (let i = 1; i < kids.length; i++) {
      const a = kids[i - 1], b = kids[i];
      const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      if (rb.top < ra.bottom - 1) continue; // not stacked
      const ba = getComputedStyle(a, '::before').content, bb = getComputedStyle(b, '::before').content;
      const bulA = ba && ba !== 'none' && ba !== 'normal', bulB = bb && bb !== 'none' && bb !== 'normal';
      if (bulA && bulB && Math.abs(edge(ra) - edge(rb)) <= 1.5) {
        const xa = textX(a), xb = textX(b);
        if (xa !== null && xb !== null && Math.abs(xa - xb) > 1.5)
          out.push(`viñetas desalineadas ${Math.round(Math.abs(xa - xb))}px: ${name(a)} / ${name(b)}`);
      }
      const inCard = parent.closest('.product-card, [class*="mp-"], .card, .product-details, .cart-items, .mp-restock');
      if (inCard && (a.textContent || '').trim() && (b.textContent || '').trim()) {
        const d = Math.abs(edge(ra) - edge(rb));
        const wa = ra.width, wb = rb.width, pw = parent.getBoundingClientRect().width;
        const centered = ['center'].includes(getComputedStyle(parent).textAlign) || getComputedStyle(parent).alignItems === 'center' || getComputedStyle(parent).justifyContent === 'center';
        if (!centered && d > 1.5 && d <= 24 && wa < pw - 2 && wb < pw - 2 && getComputedStyle(parent).display !== 'grid')
          out.push(`bordes izquierdos distintos ${Math.round(d)}px: ${name(a)} / ${name(b)}`);
      }
    }
  }
  // 3: controls spacing
  const ctrls = [...main.querySelectorAll('button, input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, textarea, a.button')].filter(e => vis(e) && !skip(e));
  for (const c of ctrls) {
    const rc = c.getBoundingClientRect();
    // neighbours: visible siblings of the control and of its 2 nearest ancestors
    const near = new Set();
    for (let e = c, k = 0; e && k < 3; e = e.parentElement, k++) for (const s of (e.parentElement ? e.parentElement.children : [])) if (s !== e && vis(s)) near.add(s);
    for (const s of near) {
      if (s.contains(c) || c.contains(s) || skip(s)) continue;
      const r = s.getBoundingClientRect();
      const hOver = Math.min(r.right, rc.right) - Math.max(r.left, rc.left) > 4;
      const vOver = Math.min(r.bottom, rc.bottom) - Math.max(r.top, rc.top) > 4;
      const vGap = r.top >= rc.bottom - 0.5 ? r.top - rc.bottom : rc.top >= r.bottom - 0.5 ? rc.top - r.bottom : null;
      const hGap = r.left >= rc.right - 0.5 ? r.left - rc.right : rc.left >= r.right - 0.5 ? rc.left - r.right : null;
      if ((hOver && vGap !== null && vGap < 4) || (vOver && hGap !== null && hGap < 4)) {
        out.push(`pegado (${Math.round(vGap ?? hGap)}px): ${name(c)} ↔ ${name(s)}`); break;
      }
    }
    // edge of the nearest box with border/background
    for (let e = c.parentElement, k = 0; e && e !== main && k < 4; e = e.parentElement, k++) {
      const cs = getComputedStyle(e);
      const boxed = parseFloat(cs.borderTopWidth) > 0 || (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && cs.backgroundColor !== 'transparent');
      if (!boxed) continue;
      const r = e.getBoundingClientRect();
      const m = Math.min(rc.left - r.left, r.right - rc.right, rc.top - r.top, r.bottom - rc.bottom);
      if (m >= 0 && m < 4 && r.width > rc.width + 8) out.push(`pegado al borde del bloque (${Math.round(m)}px): ${name(c)} en ${name(e)}`);
      break;
    }
  }
  return [...new Set(out)].slice(0, 8);
}

for (const [w, h] of [[390, 844], [1280, 900]]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; mp-livecheck/1.1) Chrome' });
  const page = await ctx.newPage();
  for (const loc of LANGS) {
    const prefix = loc === 'es' ? '' : '/' + loc;
    for (const p of PAGES) {
      const url = BASE + prefix + p;
      try {
        await page.goto(U(prefix + p), { waitUntil: 'load', timeout: 45000 });
        const rej = page.locator('button:has-text("Rechazar")');
        if (await rej.count()) await rej.first().click().catch(() => {});
        await page.waitForTimeout(700);
        for (const f of await page.evaluate(audit, SKIP.source)) issues.push(`[${loc} ${w}px] ${prefix + p}: ${f}`);
        await guard(page, `[${loc} ${w}px] ${prefix + p}`, p, m => issues.push(m));
      } catch (e) { issues.push(`[${loc} ${w}px] ${prefix + p}: ${String(e).slice(0, 80)}`); }
    }
  }
  await ctx.close();
}
await browser.close();
fs.mkdirSync('livecheck-out', { recursive: true });
fs.writeFileSync('livecheck-out/align.json', JSON.stringify(issues, null, 1));
const rep = `## Alineación y espacios${PREVIEW ? ' COPIA ' + PREVIEW : ''} (${issues.length})\n` + issues.map(i => `- ${i}`).join('\n') + '\n';
fs.appendFileSync('livecheck-out/report.md', rep);
console.log(rep);
process.exit(issues.length ? 1 : 0);

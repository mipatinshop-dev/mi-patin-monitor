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
  if (PREVIEW && g.id !== PREVIEW) push(`${label}: SCRIPT CIEGO: tema ${g.id || '(sin Shopify.theme)'} en vez de la copia ${PREVIEW}`);
  if (/^\/(collections\/[a-z-]+|search\?)/.test(path) && !/blogs/.test(path) && g.cards < 8) push(`${label}: SCRIPT CIEGO: ${g.cards} tarjetas de producto (<8)`);
  if (/^\/products\//.test(path) && g.ctrls < 2) push(`${label}: SCRIPT CIEGO: ${g.ctrls} botones/campos en la ficha (<2)`);
}
const LANGS = (process.env.ALIGN_LANGS || 'es,en,ru,de,ar').split(',');
const PAGES = ['/', '/collections/cargadores', '/collections/bicicletas-electricas', '/collections/xiaomi-m365/tipo-ruedas',
  '/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi', '/products/cargador-xiaomi-mi3-36v-1-3a-salida-41v-original',
  '/search?q=casco', '/cart', '/blogs/blog/casco-luces-chaleco-patinete-electrico', '/pages/envios'];
const SKIP = /quantity|swatch|pagination|slideshow|slider|header|drawer|facets|menu|variant|localization|cookie|shopify-pc|mp-fam|visually-hidden|sticky(?!-content)|scroll|carousel/i;
const issues = [];
const browser = await chromium.launch();
if (process.env.ALIGN_SELFTEST) {   // offline: bad samples must be reported, good ones must pass
  const st = async (dir, html) => { const pg = await browser.newPage(); await pg.setContent(`<html dir="${dir}"><head><style>li{list-style:none;position:relative;padding-inline-start:18px}li::before{content:"•";position:absolute;inset-inline-start:0}</style></head><body><main>${html}</main></body></html>`);
    const r = (await pg.evaluate(audit, SKIP.source)).filter(x => /viñetas/.test(x)); await pg.close(); return r.length; };
  const edgeN = async html => { const pg = await browser.newPage(); await pg.setContent(`<html><body style="background:#fff"><main>${html}</main></body></html>`);
    const r = (await pg.evaluate(audit, SKIP.source)).filter(x => /pegado al borde/.test(x)); await pg.close(); return r.length; };
  const chips = '<button style="border:1px solid #999;padding:6px 14px;margin:0">36 V</button><button style="border:1px solid #999;padding:6px 14px;margin:0 0 0 12px">48 V</button>';
  const edges = [
    ['good: chips at the edge of an invisible wrapper (white on white, no border)', await edgeN(`<div class="mp-gx" style="background:#fff;width:300px">${chips}</div>`), 0],
    ['bad: chips touching the border of a bordered box', await edgeN(`<div class="mp-gx" style="border:2px solid #111;width:300px">${chips}</div>`) > 0 ? 1 : 0, 1],
    ['bad: chips touching the edge of a coloured box', await edgeN(`<div class="mp-gx" style="background:#eee;width:300px">${chips}</div>`) > 0 ? 1 : 0, 1]];
  const bordN = async html => { const pg = await browser.newPage(); await pg.setContent(`<html dir="rtl"><body><main>${html}</main></body></html>`);
    const r = (await pg.evaluate(audit, SKIP.source)).filter(x => /bordes izquierdos/.test(x)); await pg.close(); return r.length; };
  const wrapT = '<div class="product-card" style="width:100px"><h3 style="margin:0;width:80px">شاحن <bdi dir="ltr">36 V</bdi> <bdi dir="ltr">2 A</bdi> (خرج <bdi dir="ltr">42 V</bdi> <bdi dir="ltr">2 A</bdi>) DC 5.5x2.1</h3></div>';
  const bord = [
    ['good: inline bdi fragments of one wrapped title (rtl)', await bordN(wrapT), 0],
    ['bad: stacked blocks in a card with different edges (rtl)', await bordN('<div class="product-card" style="width:300px"><div style="width:100px;margin-right:0">A</div><div style="width:100px;margin-right:12px">B</div></div>'), 1]];
  const res = [...edges, ...bord,
    ['good: rtl bullets with mixed Arabic/Latin text', await st('rtl', '<ul><li>شوكة 60 mm ومخمد صدمات</li><li>Shimano Altus بـ 7 سرعات</li><li>فرامل هيدروليكية وأقراص 180 mm</li></ul>'), 0],
    ['bad: rtl bullet really shifted', await st('rtl', '<ul><li>شوكة 60 mm</li><li style="padding-inline-start:40px">Shimano Altus بـ 7</li></ul>'), 1],
    ['good: ltr bullets', await st('ltr', '<ul><li>Horquilla 60 mm</li><li>Frenos hidráulicos</li></ul>'), 0],
    ['bad: ltr bullet shifted', await st('ltr', '<ul><li>Horquilla 60 mm</li><li style="padding-inline-start:30px">Frenos</li></ul>'), 1]];
  let ok = true; for (const [n, got, want] of res) { const g = got === want; ok = ok && g; console.log((g ? 'ok   ' : 'FAIL ') + n + ` (${got})`); }
  console.log(ok ? 'selftest ok' : 'selftest FAILED'); await browser.close(); process.exit(ok ? 0 : 1);
}

function audit(SKIPSRC) {
  const SKIP = new RegExp(SKIPSRC, 'i');
  const out = [];
  const rtl = document.documentElement.dir === 'rtl';
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.05; };
  const skip = el => { for (let e = el; e && e !== document.body; e = e.parentElement) if (SKIP.test(String(e.className)) || SKIP.test(e.tagName)) return true; return false; };
  const name = el => `${el.tagName.toLowerCase()}.${String(el.className).split(' ').filter(Boolean).slice(0, 2).join('.')} «${(el.textContent || el.value || el.placeholder || '').trim().replace(/\s+/g, ' ').slice(0, 28)}»`;
  const textX = el => { const tn = [...el.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
    if (!tn) return null; const rg = document.createRange(); rg.selectNodeContents(tn);
    // 21.12: a line that mixes Arabic with Latin words or numbers («Shimano Altus بـ 7», «60 mm») has several boxes, the
    // first one is not the start of the line: every such bullet was reported as «desalineada 6…121px» in ar. Take the
    // outer edge of all boxes of the FIRST line.
    const rs = [...rg.getClientRects()].filter(r => r.width > 0); if (!rs.length) return null;
    const top = Math.min(...rs.map(r => r.top)); const line = rs.filter(r => r.top < top + 4);
    return rtl ? Math.max(...line.map(r => r.right)) : Math.min(...line.map(r => r.left)); };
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
        // 24.12: inline fragments (<bdi>, <span>) of ONE wrapped text line are not stacked rows (ar titles «… 2 A (…) 5.5x2.1mm» wrap on several lines)
        const inl = getComputedStyle(a).display === 'inline' || getComputedStyle(b).display === 'inline';
        if (!inl && !centered && d > 1.5 && d <= 24 && wa < pw - 2 && wb < pw - 2 && getComputedStyle(parent).display !== 'grid')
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
      // 21.12: a wrapper whose background is the same colour as what is behind it has no visible edge (the charger picker
      // .mp-gx is white on white, no border): its chips were reported as «pegado al borde (0px)» in every gate.
      const clear = c0 => !c0 || c0 === 'transparent' || /rgba\(.*,\s*0\)$/.test(c0);
      const behind = el => { for (let x = el.parentElement; x; x = x.parentElement) { const b0 = getComputedStyle(x).backgroundColor; if (!clear(b0)) return b0; } return 'rgb(255, 255, 255)'; };
      const boxed = (parseFloat(cs.borderTopWidth) > 0 && !clear(cs.borderTopColor)) || (!clear(cs.backgroundColor) && cs.backgroundColor !== behind(e));
      if (!boxed) continue;
      const r = e.getBoundingClientRect();
      const m = Math.min(rc.left - r.left, r.right - rc.right, rc.top - r.top, r.bottom - rc.bottom);
      if (m >= 0 && m < 4 && r.width > rc.width + 8) out.push(`pegado al borde del bloque (${Math.round(m)}px): ${name(c)} en ${name(e)}`);
      break;
    }
  }
  // 4 (Fable 17.12): buttons without visible text. A wide button with only an icon, or any button with no text, no
  //    aria-label and no icon, is broken (planted «empty Añadir al carrito / Avísame» was not caught by any script).
  for (const c of main.querySelectorAll('button, a.button, a.mp-notify, [role=button], input[type=submit]')) {
    if (!vis(c) || c.closest('[class*="slideshow"], [class*="swatch"], [class*="pagination"], [class*="facets"], [class*="localization"], [aria-hidden="true"], [inert]')) continue;
    const r = c.getBoundingClientRect(); if (r.width < 24 || r.height < 16) continue;
    // 18.12: blocks with content-visibility:auto below the screen are not rendered, innerText is '' although the text is
    //    there («Xiaomi», «Ninebot» chips were 36 false «sin texto» on 18.12 and buried the real empty GX16 button).
    let txt = (c.innerText || c.value || '').trim();
    if (!txt && c.checkVisibility && !c.checkVisibility({ contentVisibilityAuto: true })) txt = (c.textContent || '').trim();
    const pic = !!c.querySelector('svg, img, picture') || getComputedStyle(c).backgroundImage !== 'none';
    const lab = c.getAttribute('aria-label') || c.title;
    if (!txt && ((!pic && !lab) || r.width >= 100)) out.push(`botón sin texto (${Math.round(r.width)}×${Math.round(r.height)}px): ${name(c)}`);
  }
  // 5 (Fable 17.12): text cut by the screen edge. html/body clip sideways overflow, so there is no scrollbar: the visitor just
  //    cannot read the end of the line. Text inside sideways scrollers or inside a clipping box that is itself on screen
  //    (carousel, card) is by design / other checks.
  {
    const W = document.documentElement.clientWidth; let cut = 0;
    const tw = document.createTreeWalker(main, NodeFilter.SHOW_TEXT); let tn;
    while ((tn = tw.nextNode()) && cut < 3) {
      if (tn.textContent.trim().length < 3) continue;
      const pe = tn.parentElement; if (!pe || !vis(pe) || skip(pe)) continue;
      if (pe.closest('[aria-hidden="true"], [inert], dialog:not([open]), details:not([open]) > :not(summary), .visually-hidden, .sr-only')) continue;
      let byDesign = false;
      for (let e = pe; e && e !== document.body; e = e.parentElement) {
        const cs = getComputedStyle(e);
        if (cs.visibility === 'hidden' || +cs.opacity < 0.05) { byDesign = true; break; }
        if (cs.position === 'fixed' || /auto|scroll/.test(cs.overflowX)) { byDesign = true; break; }
        const er = e.getBoundingClientRect();
        if (/hidden|clip/.test(cs.overflowX) && er.right <= W + 1 && er.left >= -1 && er.width < W - 1) { byDesign = true; break; }
      }
      if (byDesign) continue;
      const rg = document.createRange(); rg.selectNodeContents(tn);
      for (const r of rg.getClientRects()) {
        if (r.width < 2 || r.height < 2) continue;
        if (r.right > W + 2 || r.left < -2) { cut++; out.push(`texto cortado por el borde de la pantalla (${Math.round(r.right > W + 2 ? r.right - W : -r.left)}px fuera): ${name(pe)}`); break; }
      }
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
        let resp = await page.goto(U(prefix + p), { waitUntil: 'load', timeout: 45000 });
        // 18.12: 429 = Shopify is busy (limit shared by all threads), not a broken page: wait and ask again (2×)
        for (const wait of [20000, 60000]) { if (!resp || resp.status() !== 429) break; await page.waitForTimeout(wait); resp = await page.goto(U(prefix + p), { waitUntil: 'load', timeout: 45000 }); }
        if (resp && resp.status() === 429) { issues.push(`[${loc} ${w}px] ${prefix + p}: NO VERIFICADO (429 tras 3 intentos)`); continue; }
        if (resp && resp.status() >= 400) { issues.push(`[${loc} ${w}px] ${prefix + p}: HTTP ${resp.status()}`); continue; }
        const rej = page.locator('button:has-text("Rechazar")');
        if (await rej.count()) await rej.first().click().catch(() => {});
        await page.waitForTimeout(700);
        for (const f of await page.evaluate(audit, SKIP.source)) issues.push(`[${loc} ${w}px] ${prefix + p}: ${f}`);
        await guard(page, `[${loc} ${w}px] ${prefix + p}`, p, m => issues.push(m));
        // 6 (Fable 17.12): after scrolling one screen down nothing fixed / sticky may sit in the middle of the screen, and the
        //    bars stuck to the top must not cover more than 40 % of the screen (desktop scrolls inside .page-wrapper).
        for (const f of await page.evaluate(async () => {
          const sc = [...document.querySelectorAll('.page-wrapper')].find(e => e.scrollHeight > e.clientHeight + 50 && /auto|scroll/.test(getComputedStyle(e).overflowY));
          const max = sc ? sc.scrollHeight - sc.clientHeight : document.documentElement.scrollHeight - innerHeight;
          const y = Math.min(900, Math.max(0, max - 50)); if (y < 200) return [];
          if (sc) sc.scrollTop = y; else window.scrollTo(0, y);
          await new Promise(r => setTimeout(r, 450));
          const out = []; let top = 0;
          for (const e of document.querySelectorAll('body *')) {
            const cs = getComputedStyle(e); if (cs.position !== 'fixed' && cs.position !== 'sticky') continue;
            if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity < 0.05 || cs.pointerEvents === 'none') continue;
            if (/shopify-pc|preview-bar|PBar/i.test(e.id + ' ' + e.className) || e.closest('#shopify-pc__banner, dialog, [role=dialog], [aria-modal=true], [aria-hidden=true], [inert]')) continue;
            const b = e.getBoundingClientRect(); if (b.height < 20 || b.width < 200 || b.bottom <= 0 || b.top >= innerHeight) continue;
            const nm = `${e.tagName.toLowerCase()}.${String(e.className).split(' ').filter(Boolean).slice(0, 2).join('.')}`;
            // sticky that is simply in the normal flow (not stuck) moves with the page: only bars (wide, low) count
            const bar = b.width >= innerWidth * 0.85 && b.height <= 220;
            if ((cs.position === 'fixed' || bar) && b.top > 120 && b.bottom < innerHeight - 90) out.push(`elemento fijo en medio de la pantalla tras bajar ${y}px: ${nm} (y=${Math.round(b.top)}–${Math.round(b.bottom)})`);
            if (b.top <= 4 && b.width >= innerWidth * 0.85 && (cs.position === 'fixed' || Math.abs(b.top - (parseFloat(cs.top) || 0)) < 2)) top = Math.max(top, b.bottom);
          }
          if (top > innerHeight * 0.4) out.push(`las barras fijas de arriba tapan ${Math.round(100 * top / innerHeight)} % de la pantalla tras bajar ${y}px`);
          if (sc) sc.scrollTop = 0; else window.scrollTo(0, 0);
          return out.slice(0, 3);
        })) issues.push(`[${loc} ${w}px] ${prefix + p}: ${f}`);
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

// VACÍOS (18.12, Alex: «мне самостоятельно приходится искать такие вещи»): whole classes of «empty» defects that no script
// looked for on 18.12 (empty orange GX16 button, empty «Iluminación» / «Guardabarros» groups in the desktop mega-menu).
// Real Chromium, after JS and after the clicks a visitor makes, phone 390 + PC 1280, all languages (LANGS env or 20):
//  1. controls without text: visible a / button / summary / [role=button|tab] / input[type=submit] with no visible text,
//     no aria-label/title and no picture with alt → error («botón vacío»).
//  2. empty blocks: visible lists/grids with 0 visible items, headings whose section has nothing else in it.
//  3. junk text on screen: «undefined», «NaN», «[object Object]», «{{ … }}», «Liquid error», «translation missing».
//  4. menu: every top tab is opened (PC: pointer over the tab; phone: drawer → each tab): an open submenu must have links,
//     in the PC mega-menu a group heading without links next to groups with links = «grupo vacío», every label has text.
//     The menu tree is written to OUT/menu-<lang>.json for menu.py (empty collections, translations, approved menu).
// usage: [PREVIEW_THEME_ID=<id>] [LANGS=es,en] [VACIOS_PAGES=all|short] node vacios.mjs OUT
import { chromium } from 'playwright';
import fs from 'fs';
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const PV = (process.env.PREVIEW_THEME_ID || '').trim();
const OUT = process.argv[2] || 'livecheck-out';
const ALL = 'es,en,pt,fr,de,it,nl,el,hr,bg,pl,cs,hu,ro,sv,ru,uk,nb,tr,ar'.split(',');
const LANGS = (process.env.LANGS || ALL.join(',')).split(',').map(s => s.trim()).filter(Boolean);
const UA = 'Mozilla/5.0 (compatible; mp-livecheck/1.1) Chrome';
// es + ar (RTL) see every page type; the other languages the pages where texts come from the theme / JS
const LONG = ['/', '/collections/cargadores', '/collections/frenos', '/collections/patinetes-electricos', '/collections/bicicletas-electricas',
  '/collections/all', '/collections', '/collections/xiaomi-m365', '/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi',
  '/search?q=casco', '/search?q=zzqqxxw', '/cart', '/blogs/blog', '/pages/envios', '/pages/contact'];
const SHORT = ['/', '/collections/cargadores', '/collections/patinetes-electricos', '/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi'];
const U = p => BASE + p + (PV ? (p.includes('?') ? '&' : '?') + 'preview_theme_id=' + PV : '');
const errs = [], notes = [];
const push = (l, w, path, m) => errs.push(`[${l} ${w}px] ${path}: ${m}`);

function scan() {   // runs in the page; returns problems of classes 1–3 inside <main> and the footer
  const out = [];
  const shown = e => { if (!e.checkVisibility || !e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return false;
    const r = e.getBoundingClientRect(); return r.width >= 8 && r.height >= 8; };
  const hidden = e => e.closest('[aria-hidden="true"], [inert], dialog:not([open]), details:not([open]) > :not(summary), template, .visually-hidden, .sr-only, #shopify-pc__banner, [id^="shopify-section-"][id*="header"], .menu-drawer, .header');
  const text = e => { let t = (e.innerText || e.value || '').trim();
    if (!t && e.checkVisibility && !e.checkVisibility({ contentVisibilityAuto: true })) t = (e.textContent || '').trim();
    return t.replace(/\s+/g, ' '); };
  const label = e => e.getAttribute('aria-label') || e.getAttribute('title') || [...e.querySelectorAll('img[alt]')].map(i => i.alt).join(' ').trim()
    || (e.getAttribute('aria-labelledby') || '').split(' ').map(id => (document.getElementById(id) || {}).textContent || '').join(' ').trim()
    || [...e.querySelectorAll('svg title')].map(t => t.textContent).join(' ').trim();
  const nm = e => `${e.tagName.toLowerCase()}${e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : ''}`;
  const roots = [document.querySelector('main') || document.body, document.querySelector('footer')].filter(Boolean);
  for (const root of roots) {
    // 1. controls without text
    for (const c of root.querySelectorAll('a[href], button, summary, [role=button], [role=tab], input[type=submit], input[type=button]')) {
      if (!shown(c) || hidden(c)) continue;
      if (c.closest('[class*="slideshow"] [class*="dot"], [class*="pagination__"], .swatch, [class*="swatch"], .quantity, [class*="facets__"]')) continue;
      const r = c.getBoundingClientRect(); if (r.width < 20 || r.height < 16) continue;
      if (text(c) || label(c)) continue;
      const pic = c.querySelector('img:not([alt=""]), svg, picture') || getComputedStyle(c).backgroundImage !== 'none';
      const bg = getComputedStyle(c).backgroundColor; const filled = bg && !/rgba\(0, 0, 0, 0\)|transparent/.test(bg);
      // a picture-only link without alt is an accessibility hole; a coloured box without anything is what Alex saw
      if (!pic || (filled && r.width >= 100)) out.push(`control vacío sin texto (${Math.round(r.width)}×${Math.round(r.height)}px${filled ? ', con fondo' : ''}): ${nm(c)}`);
      else if (c.tagName === 'A' && !c.querySelector('img[alt]:not([alt=""]), svg title')) out.push(`enlace con solo imagen y sin texto alternativo: ${nm(c)} → ${c.getAttribute('href')}`);
    }
    // 2a. lists / grids that are shown but have no visible item
    for (const l of root.querySelectorAll('ul, ol, [class*="grid"], [class*="__list"], [class*="-list"], [class*="cards"], [class*="products"], [class*="chips"], [class*="tiles"]')) {
      if (!shown(l) || hidden(l) || l.closest('form, nav, [class*="facets"], [class*="pagination"], [role=tablist]')) continue;
      if (l.matches('ul, ol') ? l.children.length !== 0 && [...l.children].some(shown) : [...l.children].some(shown)) continue;
      if (l.matches('ul, ol') && l.children.length === 0 && l.getBoundingClientRect().height < 8) continue;
      if (!l.matches('ul, ol') && l.children.length === 0 && l.getBoundingClientRect().height < 30) continue;   // empty flex wrappers of the theme
      if (!l.matches('ul, ol') && l.children.length === 0 && l.textContent.trim().length > 0) continue;   // 24.12: a heading whose class says «grid» (main-collection-grid__title) is text, not an empty grid
      if (l.matches('ul, ol') || l.getBoundingClientRect().height >= 30) out.push(`lista/rejilla visible sin elementos (${Math.round(l.getBoundingClientRect().height)}px alto): ${nm(l)}`);
    }
    // 2b. a heading whose block has nothing else: no other text, link, picture or control
    for (const h of root.querySelectorAll('h1, h2, h3, h4, [class*="__title"], [class*="__heading"], [class*="__h"]')) {
      if (!shown(h) || hidden(h) || !text(h)) continue;
      const box = h.closest('[class^="mp-"]:not([class*="__"]), [class*=" mp-"]:not([class*="__"])'); if (!box || box === h) continue;   // own blocks only: Horizon section headers sit above a separate grid
      if (box.matches('main, body') || !shown(box)) continue;
      const others = [...box.querySelectorAll('a[href], button, img, picture, video, input, select, textarea, li, p, [class*="card"], svg')].filter(x => !h.contains(x) && !x.contains(h) && shown(x));
      const extra = text(box).replace(text(h), '').trim();
      if (!others.length && extra.length < 3) out.push(`bloque con solo título y nada debajo: «${text(h).slice(0, 50)}» en ${nm(box)}`);
    }
    // 2c (Alex 18.12, helmets page): every price shown on a product tile / buy box carries «Precio solo online» (rule, 20 languages)
    const PRICE = /\d[\d.\u00a0 ]*,\d\d\s?€|€\s?\d[\d.,]*|\d+\.\d\d\s?€/;
    const seen = new Set();
    for (const el of root.querySelectorAll('*')) {
      if (el.children.length > 2 || !PRICE.test(el.textContent || '') || (el.textContent || '').length > 40) continue;
      if (!shown(el) || hidden(el) || el.closest('button, a.button, [class*="btn"], cart-items, .cart-items, [class*="cart"], [class*="freebar"], [class*="mp-ship"], table, details, .mp-minrow, [class*="kit__sum"], [class*="gx__sum"], [class*="sum"]')) continue;
      const tile = el.closest('product-card, .product-card, [class*="card"], [class*="prod"], li, product-info, .product-details, [class*="buy"]');
      if (!tile || seen.has(tile)) continue; seen.add(tile);
      if (!tile.querySelector('a[href*="/products/"]') && !tile.closest('.product-details, product-info')) continue;
      const on = [...tile.querySelectorAll('.mp-online')].some(shown) || !!(tile.closest('.mp-kit, .mp-hk, .mp-gx, .mp-pc') && [...tile.closest('.mp-kit, .mp-hk, .mp-gx, .mp-pc').querySelectorAll('.mp-online--block')].some(shown));   // 18.12: one block-level line above kit buttons is enough
      if (!on) out.push(`precio sin «Precio solo online»: ${nm(tile)} «${text(el).slice(0, 20)}»`);
    }
    // 3. junk text
    const t = root.innerText || '';
    for (const [re, what] of [[/\bundefined\b/, 'undefined'], [/(^|[\s>(:])NaN\b/, 'NaN'], [/\[object Object\]/, '[object Object]'], [/\{\{|\}\}|\{%/, 'código Liquid {{ }}'],
      [/Liquid (syntax )?error/i, 'Liquid error'], [/translation missing/i, 'translation missing'], [/\bnull\b €|€ ?null\b/, 'precio null']]) {
      const m = t.match(re); if (m) out.push(`texto basura en pantalla «${what}»: …${t.slice(Math.max(0, m.index - 40), m.index + 40).replace(/\s+/g, ' ')}…`);
    }
  }
  // 5 (Alex 18.12 /collections/all photo): rows cut at the edge with no way to scroll. A row whose content is wider than
  //    the box: clipped (overflow hidden/clip) = error; scrollable but on PC without visible scrollbar AND without arrow
  //    buttons = error (a mouse cannot swipe). Phones swipe, so there only clipped counts.
  const pc = innerWidth >= 900;
  for (const e of document.querySelectorAll('main *, header *')) {
    if (e.children.length < 2 || !shown(e) || e.closest('[aria-hidden="true"], [inert], dialog:not([open]), .menu-drawer, .visually-hidden')) continue;
    if (e.scrollWidth <= e.clientWidth + 4) continue;
    const cs = getComputedStyle(e); const kids = [...e.children].filter(shown); if (kids.length < 2) continue;
    const r = e.getBoundingClientRect(); const lastR = kids[kids.length - 1].getBoundingClientRect();
    if (lastR.right <= r.right + 2 && lastR.left >= r.left - 2) continue;
    if (/slideshow|carousel|swiper|media-gallery|product-media|slider/i.test(e.className + ' ' + e.tagName)) continue;   // galleries have their own arrows
    const scroll = /auto|scroll/.test(cs.overflowX);
    const arrows = [...(e.parentElement || e).querySelectorAll('button, [role=button]')].some(b => !e.contains(b) && shown(b) && /prev|next|arrow|left|right|scroll|more|flecha|anterior|siguiente|ver m[aá]s/i.test(b.className + ' ' + (b.getAttribute('aria-label') || '')));
    const bar = e.offsetHeight - e.clientHeight > 2 && cs.scrollbarWidth !== 'none';
    if (!scroll && /hidden|clip/.test(cs.overflowX)) out.push(`fila cortada en el borde sin poder desplazarla: ${nm(e)} (${kids.length} elementos, se ve hasta ${Math.round(r.right)}px de ${Math.round(e.scrollWidth + r.left)}px)`);
    else if (scroll && pc && !bar && !arrows) out.push(`fila cortada en el ordenador: se desplaza solo con gesto, sin barra ni flechas: ${nm(e)} (${kids.length} elementos)`);
  }
  // 6 (Alex 18.12 «прижаты», «расстояния одинаковые»): chips/buttons/cards of one row: gaps between neighbours equal (±2 px)
  //    and ≥ 6 px; consecutive stacked rows/blocks with a box (border or background) at least 8 px apart.
  const boxed = el => { const c = getComputedStyle(el); return parseFloat(c.borderTopWidth) > 0 || !/rgba\(0, 0, 0, 0\)|transparent/.test(c.backgroundColor); };
  for (const par of document.querySelectorAll('main *')) {
    if (par.children.length < 3 || !shown(par) || hidden(par) || /^(TR|TBODY|THEAD|TABLE|SLIDESHOW-SLIDES)$/.test(par.tagName) || /slide|carousel|gallery|segment|tabs/i.test(par.className)) continue;
    const kids = [...par.children].filter(k => shown(k) && boxed(k));
    if (kids.length < 3) continue;
    const rows = new Map();
    for (const k of kids) { const b = k.getBoundingClientRect(); const key = Math.round(b.top / 4); (rows.get(key) || rows.set(key, []).get(key)).push(b); }
    for (const row of rows.values()) {
      if (row.length < 3) continue; row.sort((a, b) => a.left - b.left);
      const gaps = []; for (let i = 1; i < row.length; i++) gaps.push(row[i].left - row[i - 1].right);
      const vis = gaps.filter((g, i) => row[i + 1].left < innerWidth && row[i + 1].right > 0);
      if (!vis.length) continue;
      const mn = Math.min(...vis), mx = Math.max(...vis);
      if (mn > -1 && mn < 6) out.push(`elementos de una fila pegados (${Math.round(mn)}px entre ellos): ${nm(par)}`);
      else if (mx - mn > 2.5 && mn >= 0) out.push(`espacios distintos entre elementos de una fila (${Math.round(mn)}–${Math.round(mx)}px): ${nm(par)}`);
    }
    const st = kids.map(k => k.getBoundingClientRect()).sort((a, b) => a.top - b.top);
    for (let i = 1; i < st.length; i++) { const g = st[i].top - st[i - 1].bottom;
      if (g > -1 && g < 8 && Math.min(st[i].right, st[i - 1].right) - Math.max(st[i].left, st[i - 1].left) > 40 && !rows.has(Math.round(st[i].top / 4)) ) { out.push(`bloques uno encima de otro pegados (${Math.round(g)}px): ${nm(par)}`); break; } }
  }
  // 7 (category thread 18.12 «серый на сером»): text contrast WCAG AA (4.5:1, large text 3:1) against the real background
  const rgb = c => (c.match(/[\d.]+/g) || []).map(Number);
  const lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = getComputedStyle(e); if (c.backgroundImage !== 'none') return null;
    const v = rgb(c.backgroundColor); if (v.length >= 3 && (v[3] === undefined || v[3] > 0.9)) return v; } return [255, 255, 255]; };
  let low = 0; const seenC = new Set();
  const tw = document.createTreeWalker(document.querySelector('main') || document.body, NodeFilter.SHOW_TEXT); let tn;
  while ((tn = tw.nextNode()) && low < 12) {
    const t = tn.textContent.trim(); if (t.length < 2) continue; const el = tn.parentElement;
    if (!el || !shown(el) || hidden(el) || el.closest('[disabled], [aria-disabled="true"], .price--sold-out, s, del, [class*="placeholder"]')) continue;
    const c = getComputedStyle(el); const fg = rgb(c.color); if (fg[3] !== undefined && fg[3] < 0.95) continue;
    const bg = bgOf(el); if (!bg) continue;
    const L1 = lum(fg), L2 = lum(bg); const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const big = parseFloat(c.fontSize) >= 24 || (parseFloat(c.fontSize) >= 18.6 && +c.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) {
      // grey on grey/white = error (category thread 18.12); brand orange (#FF6A13 / #E85700, Alex's colours) = note for the design thread
      const chroma = v => Math.max(...v.slice(0, 3)) - Math.min(...v.slice(0, 3));
      const grey = chroma(fg) < 40 && chroma(bg) < 40;
      if (!grey) continue;   // brand orange on buttons/links: Alex decided 19.12 to keep the colours, accepted, not reported
      const key = `${c.color}|${bg.join(',')}|${nm(el)}`; if (seenC.has(key)) continue; seenC.add(key); low++;
      out.push(`${grey ? '' : 'NOTA: '}texto poco legible (contraste ${ratio.toFixed(1)}:1, mínimo ${big ? 3 : 4.5}): ${c.color} sobre rgb(${bg.slice(0, 3).join(', ')}) en ${nm(el)}${grey ? '' : ' (color de marca)'}`);
    }
  }
  // 9 (category thread 18.12: charger picker 766 px wide on a 390 px phone, flex child with min-width:auto): nothing inside main
  //    may stick out of the screen unless an ancestor scrolls or clips it on purpose.
  { let n = 0; const W = document.documentElement.clientWidth;
    for (const e of document.querySelectorAll('main *')) {
      if (n >= 3) break; const b = e.getBoundingClientRect(); if (b.width < 20 || b.height < 8 || (b.right <= W + 2 && b.left >= -2)) continue;
      if (!shown(e) || hidden(e)) continue;
      let ok = false; for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const c = getComputedStyle(a);
        if (/auto|scroll|hidden|clip/.test(c.overflowX)) { const ar = a.getBoundingClientRect(); if (ar.right <= W + 2 && ar.left >= -2) { ok = true; break; } } }
      if (ok || getComputedStyle(e).position === 'fixed') continue;
      if (e.parentElement && e.parentElement.getBoundingClientRect().right > W + 2) continue;   // report the outermost only
      n++; out.push(`bloque más ancho que la pantalla (${Math.round(b.left)}–${Math.round(b.right)}px de ${W}px): ${nm(e)}`);
    } }
  // 8 tiles/options without a photo (placeholder «?» or broken image) and dropdowns longer than 15 options
  for (const img of document.querySelectorAll('main img')) if (shown(img) && img.complete && img.naturalWidth === 0 && img.getAttribute('src')) out.push(`imagen rota: ${(img.getAttribute('src') || '').slice(0, 80)}`);
  for (const ph of document.querySelectorAll('main svg.placeholder-svg, main [class*="placeholder-svg"], main [class*="no-image"], main [class*="noimg"]')) if (shown(ph)) out.push(`plantilla sin foto en lugar de imagen: ${nm(ph.parentElement || ph)}`);
  for (const sel of document.querySelectorAll('main select')) if (shown(sel) && sel.options.length > 16 && !sel.closest('[class*="locali"], [class*="country"], form[action*="localization"], .cart, [class*="address"]')) out.push(`desplegable con ${sel.options.length - 1} opciones (más de 15, difícil de elegir): ${nm(sel)}`);
  return [...new Set(out)].slice(0, 40);
}

async function open(page, path) {
  let r = await page.goto(U(path), { waitUntil: 'load', timeout: 60000 });
  for (const wait of [20000, 60000]) { if (!r || r.status() !== 429) break; await page.waitForTimeout(wait); r = await page.goto(U(path), { waitUntil: 'load', timeout: 60000 }); }
  const st = r ? r.status() : 0;
  const rej = page.locator('#shopify-pc__banner button:has-text("Rechaz"), button:has-text("Rechazar")');
  if (await rej.count()) await rej.first().click({ timeout: 2000 }).catch(() => {});
  // let lazy blocks and JS fill in (content-visibility, product recommendations, kits)
  await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } window.scrollTo(0, 0); });
  await page.waitForTimeout(900);
  if (/Just a moment|Un momento/i.test(await page.title())) {   // Cloudflare check after a burst of other crawlers: wait once
    await page.waitForTimeout(20000); r = await page.goto(U(path), { waitUntil: 'load', timeout: 60000 });
    await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } window.scrollTo(0, 0); });
  }
  const id = await page.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
  const title = await page.title();
  return { st: r ? r.status() : st, id, cf: /Just a moment|Un momento/i.test(title) };
}

async function pickers(page) {   // Alex 18.12: the charger picker must WORK, not only render: choose, then the button must say what it adds
  const out = [];
  if (await page.locator('.mp-gx').count()) {
    for (const g of ['c', 'a']) {
      const b = page.locator(`.mp-gx [data-g="${g}"] button:not([disabled]), .mp-gx [data-g="${g}"] [role=radio], .mp-gx [data-g="${g}"] label`).first();
      if (!(await b.count())) { out.push(`subtipo cargador GX16: grupo «${g === 'c' ? 'voltaje' : 'conector'}» sin opciones para elegir`); continue; }
      await b.click({ timeout: 4000 }).catch(e => out.push('subtipo cargador GX16: no se puede tocar la opción: ' + String(e).split('\n')[0].slice(0, 80)));
      await page.waitForTimeout(500);
    }
    const st = await page.evaluate(() => { const b = document.querySelector('.mp-gx__btn'); const sum = document.querySelector('.mp-gx__sum');
      return b ? { vis: b.checkVisibility(), txt: (b.innerText || '').trim(), ids: b.getAttribute('data-ids') || '', sum: sum ? sum.innerText.trim() : '' } : null; });
    if (!st) out.push('subtipo cargador GX16: falta el botón «Añadir todo»');
    else if (!st.vis || !st.txt || !st.ids) out.push(`subtipo cargador GX16: tras elegir voltaje y conector el botón no funciona (visible=${st.vis}, texto «${st.txt}», productos «${st.ids}»)`);
  }
  if (await page.locator('.mp-hk select[data-hk-model]').count()) {
    const sel = page.locator('.mp-hk select[data-hk-model]').first();
    const v = await sel.evaluate(e => (e.options[1] || {}).value || '');
    if (!v) out.push('kit por modelo: el selector no tiene modelos');
    else {
      await sel.selectOption(v).catch(() => {}); await page.waitForTimeout(2500);
      const st = await page.evaluate(() => { const l = document.querySelector('.mp-hk [data-hk-list]'); const w = document.querySelector('.mp-hk [data-hk-warn]');
        const b = document.querySelector('.mp-hk__btn'); return { items: l ? l.querySelectorAll('input, a[href*="/products/"], li, label').length : 0,
          warn: w && !w.hidden ? w.innerText.trim() : '', btn: b && b.checkVisibility() ? (b.innerText || '').trim() : null }; });
      if (!st.items && !st.warn) out.push(`kit por modelo: al elegir «${v}» no aparece nada (ni piezas ni aviso)`);
      if (st.btn === '') out.push(`kit por modelo: al elegir «${v}» el botón de añadir sale vacío`);
    }
  }
  return out;
}

async function menuDesktop(page) {   // PC: pointer over every top tab, read the open mega-menu / dropdown
  const res = { tabs: [], errs: [] };
  const n = await page.locator('header .menu-list__list-item').count();
  for (let i = 0; i < n; i++) {
    const li = page.locator('header .menu-list__list-item').nth(i);
    if (!(await li.isVisible().catch(() => false))) continue;
    const top = await li.evaluate(e => { const a = e.querySelector('.menu-list__link'); return { label: (a && a.innerText || '').trim(), href: a && a.getAttribute('href'), sub: !!e.querySelector('.menu-list__submenu') }; });
    if (!top.label) res.errs.push(`menú PC: pestaña ${i + 1} sin texto (${top.href})`);
    const tab = { label: top.label, href: top.href, groups: [] };
    if (top.sub) {
      await page.mouse.move(5, 5); await page.waitForTimeout(300);
      await li.hover(); await page.waitForTimeout(700);
      const got = await li.evaluate(e => {
        const sm = e.querySelector('.menu-list__submenu'); if (!sm) return { open: false };
        const r = sm.getBoundingClientRect(); const open = r.height > 20 && !sm.hasAttribute('inert') && getComputedStyle(sm).visibility !== 'hidden';
        const vis = x => { const b = x.getBoundingClientRect(); return b.width > 2 && b.height > 2 && getComputedStyle(x).visibility !== 'hidden'; };
        const groups = [];
        // mega menu: columns with a parent link + nested list; simple dropdown: plain links
        const parents = [...sm.querySelectorAll('.mega-menu__link--parent')];
        if (parents.length) for (const p of parents) {
          const li2 = p.closest('li') || p.parentElement;
          const kids = [...(li2.querySelectorAll('.mega-menu__nested-list a') || [])].filter(vis).map(a => ({ label: a.innerText.trim(), href: a.getAttribute('href') }));
          groups.push({ label: p.innerText.trim(), href: p.getAttribute('href'), shown: vis(p), kids });
        } else for (const a of sm.querySelectorAll('a[href]')) if (vis(a)) groups.push({ label: a.innerText.trim(), href: a.getAttribute('href'), shown: true, kids: [] });
        const links = [...sm.querySelectorAll('a[href]')].filter(vis).length;
        return { open, groups, links };
      });
      if (!got.open) res.errs.push(`menú PC: «${top.label}» tiene submenú pero no se abre al pasar el ratón`);
      else {
        if (!got.links) res.errs.push(`menú PC: submenú de «${top.label}» abierto y vacío (0 enlaces)`);
        const withKids = got.groups.filter(g => g.kids.length).length;
        for (const g of got.groups) {
          if (!g.label) res.errs.push(`menú PC: «${top.label}»: grupo sin texto (${g.href})`);
          if (withKids && !g.kids.length && g.shown) res.errs.push(`menú PC: «${top.label}» → grupo «${g.label}» sin subenlaces (los otros ${withKids} grupos sí tienen): se ve como un título vacío`);
          for (const k of g.kids) if (!k.label) res.errs.push(`menú PC: «${top.label}» → «${g.label}»: enlace sin texto (${k.href})`);
        }
        tab.groups = got.groups.map(g => ({ label: g.label, href: g.href, kids: g.kids }));
      }
    }
    res.tabs.push(tab);
  }
  await page.mouse.move(5, 5);
  if (!res.tabs.length) res.errs.push('menú PC: SCRIPT CIEGO: no encontré pestañas (.menu-list__list-item)');
  return res;
}

async function menuPhone(page) {   // phone: open the drawer, every tab with a submenu must show links
  const res = { tabs: [], errs: [] };
  const opener = page.locator('header-drawer summary, .header__icon--menu, button[aria-controls*="menu-drawer" i]').first();
  if (!(await opener.count())) { res.errs.push('menú móvil: SCRIPT CIEGO: no encontré el botón del menú'); return res; }
  await opener.click({ timeout: 5000 }).catch(() => {}); await page.waitForTimeout(700);
  const items = page.locator('.menu-drawer__menu-item--mainlist');
  const n = await items.count();
  if (!n) { res.errs.push('menú móvil: SCRIPT CIEGO: el menú no se abrió o no tiene pestañas'); return res; }
  for (let i = 0; i < n; i++) {
    const it = items.nth(i);
    if (!(await it.isVisible().catch(() => false))) continue;
    const label = (await it.innerText().catch(() => '')).trim();
    if (!label) res.errs.push(`menú móvil: pestaña ${i + 1} sin texto`);
    const isSum = await it.evaluate(e => e.tagName === 'SUMMARY');
    const tab = { label, groups: [] };
    if (isSum) {
      await it.click({ timeout: 4000 }).catch(() => {}); await page.waitForTimeout(600);
      const got = await it.evaluate(e => {
        const d = e.closest('details'); const sm = d && d.querySelector('.menu-drawer__submenu'); if (!sm) return null;
        const vis = x => { const b = x.getBoundingClientRect(); return b.width > 2 && b.height > 2 && getComputedStyle(x).visibility !== 'hidden'; };
        const links = [...sm.querySelectorAll('a[href]')];
        return { shown: links.filter(vis).length, total: links.length, empty: links.filter(a => !a.innerText.trim() && !a.getAttribute('aria-label')).map(a => a.getAttribute('href')),
          groups: [...sm.querySelectorAll('.menu-drawer__menu-item--parent')].map(a => ({ label: a.innerText.trim(), href: a.getAttribute('href') })) };
      });
      if (!got || !got.total) res.errs.push(`menú móvil: «${label}» abre un submenú vacío`);
      else {
        if (!got.shown) res.errs.push(`menú móvil: «${label}»: el submenú tiene ${got.total} enlaces pero no se ven tras tocar`);
        for (const h of got.empty) res.errs.push(`menú móvil: «${label}»: enlace sin texto (${h})`);
        tab.groups = got.groups;
      }
      const back = page.locator('.menu-drawer__back-button:visible').first();
      if (await back.count()) await back.click({ timeout: 3000 }).catch(() => {}); else await it.click({ timeout: 3000 }).catch(() => {});
      await page.waitForTimeout(400);
    }
    res.tabs.push(tab);
  }
  return res;
}

const browser = await chromium.launch();
fs.mkdirSync(OUT, { recursive: true });
let blind = 0;
for (const w of [1280, 390]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 600 ? 844 : 900 }, isMobile: w < 600, hasTouch: w < 600, locale: 'es-ES', userAgent: UA });
  const page = await ctx.newPage();
  for (const l of LANGS) {
    const pre = l === 'es' ? '' : '/' + l;
    const pages = (process.env.VACIOS_PAGES === 'all' || l === 'es' || l === 'ar') ? LONG : SHORT;
    for (const p of pages) {
      const path = pre + p;
      try {
        const g = await open(page, path);
        if (g.cf) { push(l, w, path, 'SCRIPT CIEGO: Cloudflare «Just a moment» en vez de la tienda'); blind++; continue; }
        if (g.st === 429) { push(l, w, path, 'NO VERIFICADO (429 tras 3 intentos)'); continue; }
        if (g.st >= 400 && !p.includes('zzqq')) { push(l, w, path, `HTTP ${g.st}`); continue; }
        if (PV && g.id !== PV) { push(l, w, path, `SCRIPT CIEGO: tema ${g.id || '(sin Shopify.theme)'} en vez de la copia ${PV}`); blind++; continue; }
        for (const m of await page.evaluate(scan)) push(l, w, path, m);
        if (p === '/collections/cargadores' || p === '/collections/frenos') for (const m of await pickers(page)) push(l, w, path, m);
        if (p === '/') {
          const m = w < 600 ? await menuPhone(page) : await menuDesktop(page);
          for (const e of m.errs) push(l, w, path, e);
          if (w >= 600) fs.writeFileSync(`${OUT}/menu-${l}.json`, JSON.stringify(m.tabs, null, 1));
        }
      } catch (e) { push(l, w, path, 'no carga: ' + String(e).split('\n')[0].slice(0, 120)); }
    }
  }
  await ctx.close();
}
await browser.close();
const nts = errs.filter(e => e.includes(': NOTA: ')).map(e => e.replace(': NOTA: ', ': '));
const bad = errs.filter(e => !e.includes(': NOTA: ')); errs.length = 0; errs.push(...bad);
const md = `## Vacíos${PV ? ' copia ' + PV : ''} (${errs.length})\n` + errs.map(e => '- ' + e).join('\n') + '\n' +
  `## Avisos vacíos (${nts.length})\n` + nts.map(e => '- ' + e).join('\n') + '\n';
fs.writeFileSync(`${OUT}/vacios.md`, md); console.log(md);
console.log(`done vacios: ${LANGS.length} idiomas, ${errs.length} problemas, ${blind} páginas ciegas`);
process.exit(errs.length ? 1 : 0);

// Visual layout checker for tienda.mi-patin.es (read-only).
// usage: node check.js <outdir> [langs comma] [widths comma]
const pw = require('playwright'); const BR = process.env.BROWSER || 'chromium'; const chromium = pw[BR];
const fs = require('fs');
const path = require('path');

const B = 'https://tienda.mi-patin.es';
const OUT = process.argv[2] || '/tmp/vq/out';
const LANGS = (process.argv[3] || 'es,en,pt,fr,de,it,nl,el,hr,bg,pl,cs,hu,ro,sv,ru,uk,nb,tr,ar').split(',');
const WIDTHS = (process.argv[4] || '360,1280').split(',').map(Number);
const PAR = +(process.env.PAR || 2);
const VARIANT = 61124657742169;

const PATHS0 = [
  ['home', '/'],
  ['coll-all', '/collections/all'],
  ['coll-cat', '/collections/cargadores'],
  ['coll-brand', '/collections/xiaomi'],
  ['coll-model', '/collections/xiaomi-m365'],
  ['coll-list', '/collections'],
  ['prod-instock', '/products/cargador-36v-3a-original-ninebot-g65'],
  ['prod-soldout', '/products/cargador-xiaomi-mi3-36v-1-3a-salida-41v-original'],
  ['prod-other', '/products/neumatico-10x2-6-1-wanda'],
  ['blog', '/blogs/blog'],
  ['blog-noticias', '/blogs/noticias'],
  ['article-1', '/blogs/blog/casco-luces-chaleco-patinete-electrico'],
  ['article-2', '/blogs/blog/codigos-error-patinete-xiaomi'],
  ['page-contact', '/pages/contact'],
  ['page-envios', '/pages/envios'],
  ['page-devoluciones', '/pages/devoluciones'],
  ['page-garantia', '/pages/garantia'],
  ['page-faq', '/pages/preguntas-frecuentes'],
  ['page-aviso', '/pages/aviso-legal'],
  ['page-condiciones', '/pages/condiciones-de-venta'],
  ['page-pol-envio', '/pages/politica-de-envio'],
  ['page-pol-devol', '/pages/politica-de-devoluciones'],
  ['page-pol-garantia', '/pages/politica-de-garantia'],
  ['page-privacidad', '/pages/politica-de-privacidad'],
  ['page-cookies', '/pages/politica-de-cookies'],
  ['withdrawal', '/apps/withdrawal'],
  ['cart-empty', '/cart'],
  ['cart-full', '/cart', 'fill'],
  ['search', '/search?q=xiaomi'],
  ['search-none', '/search?q=zzqqxxw'],
  ['404', '/esta-pagina-no-existe-xyz'],
];
const PATHS = process.env.TYPES ? PATHS0.filter(p => process.env.TYPES.split(',').includes(p[0])) : PATHS0;

// In-page analysis
const ANALYZE = () => {
  const W = window.innerWidth;
  const out = { hscroll: null, offscreen: [], edge: [], overlap: [], clipped: [], empty: [], brokenImg: [], screenEdge: [] };
  const vis = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const sel = (el) => {
    const parts = [];
    let e = el;
    for (let i = 0; e && e.nodeType === 1 && i < 5; i++, e = e.parentElement) {
      let s = e.tagName.toLowerCase();
      if (e.id && !/\d{4,}/.test(e.id)) s += '#' + e.id;
      const cls = [...e.classList].filter(c => !/\d{4,}|shopify-section-template|is-|active/.test(c)).slice(0, 2);
      if (cls.length) s += '.' + cls.join('.');
      parts.unshift(s);
      if (e.id && i > 0) break;
    }
    return parts.join('>');
  };
  const txt = (el) => (el.innerText || el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60);
  const sx = window.scrollX, sy = window.scrollY;
  const abs = (r) => ({ x: Math.round(r.left + sx), y: Math.round(r.top + sy), w: Math.round(r.width), h: Math.round(r.height) });
  // hidden-ancestor check (in closed drawer/dialog etc.)
  const hiddenAnc = (el) => {
    for (let e = el; e; e = e.parentElement) {
      if (e.tagName === 'DIALOG' && !e.open) return true;
      if (e.tagName === 'DETAILS' && !e.open && el !== e && !(el.closest('summary'))) return true;
      if (e.getAttribute && e.getAttribute('aria-hidden') === 'true') return true;
      if (e.hasAttribute && e.hasAttribute('inert')) return true;
      const cs = getComputedStyle(e);
      if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return true;
    }
    return false;
  };
  const clipAnc = (el) => { // nearest ancestor that clips horizontally (carousel etc.)
    for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.overflowX !== 'visible' || cs.overflow === 'hidden' || cs.overflow === 'clip') return e;
    }
    return null;
  };
  out.hscroll = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - W;

  const all = [...document.body.querySelectorAll('*')].filter(el => !['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'LINK', 'META'].includes(el.tagName));

  // text nodes -> rects
  const textItems = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    const p = n.parentElement;
    if (!p || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'OPTION'].includes(p.tagName)) continue;
    if (hiddenAnc(p)) continue;
    const range = document.createRange();
    range.selectNodeContents(n);
    const rects = [...range.getClientRects()].filter(r => r.width > 1 && r.height > 1);
    if (!rects.length) continue;
    const cs = getComputedStyle(p);
    if (cs.position === 'absolute' && (cs.clip !== 'auto' || cs.clipPath !== 'none') && p.getBoundingClientRect().width <= 2) continue; // visually-hidden
    if (p.closest('.visually-hidden,.sr-only,.skip-to-content-link')) continue;
    textItems.push({ el: p, rects, text: n.nodeValue.trim().slice(0, 50) });
  }

  // clip text rects by every clipping ancestor; note scrollable ones
  const clipChain = new Map();
  const chainOf = (el) => {
    if (clipChain.has(el)) return clipChain.get(el);
    const ch = [];
    for (let e = el; e && e !== document.body && e !== document.documentElement; e = e.parentElement) {
      const cs = getComputedStyle(e);
      const cx = cs.overflowX !== 'visible', cy = cs.overflowY !== 'visible';
      if (cx || cy) ch.push({ e, cx, cy, scroll: /auto|scroll/.test(cs.overflowX) });
    }
    clipChain.set(el, ch); return ch;
  };
  out.innerScroll = [];
  for (const t of textItems) {
    const ch = chainOf(t.el);
    t.visRects = [];
    for (const r0 of t.rects) {
      let l = r0.left, rt = r0.right, tp = r0.top, bt = r0.bottom, scrollAnc = null;
      for (const c of ch) {
        const cr = c.e.getBoundingClientRect();
        if (c.scroll && (r0.right > cr.right + 1 || r0.left < cr.left - 1)) scrollAnc = c.e;
        if (c.cx) { l = Math.max(l, cr.left); rt = Math.min(rt, cr.right); }
        if (c.cy) { tp = Math.max(tp, cr.top); bt = Math.min(bt, cr.bottom); }
      }
      if (scrollAnc) out.innerScroll.push({ sel: sel(scrollAnc), text: t.text });
      if (rt - l > 1 && bt - tp > 1) t.visRects.push({ left: l, right: rt, top: tp, bottom: bt, width: rt - l, height: bt - tp, full: r0 });
    }
    for (const r of t.visRects) {
      if (r.right > W + 1 || r.left < -1) { out.offscreen.push({ sel: sel(t.el), text: t.text, ...abs(r) }); break; }
      if ((r.left >= 0 && r.left < 6) || (r.right <= W && r.right > W - 6)) { out.screenEdge.push({ sel: sel(t.el), text: t.text, ...abs(r) }); break; }
    }
  }
  { const s2 = new Set(); out.innerScroll = out.innerScroll.filter(x => !s2.has(x.sel) && s2.add(x.sel)); }
  if (out.hscroll > 1) {
    for (const el of all) {
      if (!vis(el) || hiddenAnc(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.right > W + 1 && !clipAnc(el)) out.offscreen.push({ sel: sel(el), text: txt(el).slice(0, 30), ...abs(r), box: 1 });
    }
  }

  // boxes: elements with visible bg differing from parent, or border, or shadow
  const effBg = (el) => {
    for (let e = el; e; e = e.parentElement) {
      const c = getComputedStyle(e).backgroundColor;
      if (c && c !== 'transparent' && !/rgba\(.*,\s*0\)$/.test(c)) return c;
    }
    return 'rgb(255, 255, 255)';
  };
  const isBox = (el) => {
    const cs = getComputedStyle(el);
    const bg = cs.backgroundColor;
    const hasBg = bg && bg !== 'transparent' && !/rgba\(.*,\s*0\)$/.test(bg) && bg !== effBg(el.parentElement);
    const hasBorder = ['Left', 'Right'].every(s => parseFloat(cs['border' + s + 'Width']) > 0 && cs['border' + s + 'Style'] !== 'none');
    const hasShadow = cs.boxShadow && cs.boxShadow !== 'none';
    const hasBgImg = cs.backgroundImage && cs.backgroundImage !== 'none' && !/gradient/.test(cs.backgroundImage) ;
    return hasBg || hasBorder || hasShadow || hasBgImg;
  };
  const boxSet = new Set();
  for (const el of all) {
    if (['HTML', 'BODY', 'IMG', 'SVG', 'svg', 'INPUT', 'BUTTON', 'SELECT', 'TEXTAREA', 'path', 'LABEL', 'A', 'SPAN', 'STRONG', 'EM', 'B', 'I', 'TD', 'TH', 'TR', 'SUMMARY'].includes(el.tagName)) continue;
    if (!vis(el) || hiddenAnc(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 80 || r.height < 30 || r.width >= W - 2) continue;
    if (isBox(el)) boxSet.add(el);
  }
  for (const t of textItems) {
    // nearest box ancestor
    let box = null;
    for (let e = t.el; e && e !== document.body; e = e.parentElement) if (boxSet.has(e)) { box = e; break; }
    if (!box) continue;
    if (t.el.closest('button,input,select,a.button,.button,[role=button]') && t.el.closest('button,input,select,a.button,.button,[role=button]').contains(box) === false && box.contains(t.el.closest('button,input,select,a.button,.button,[role=button]'))) {
      // text inside a button within the box: the button has its own padding; skip
      continue;
    }
    const br = box.getBoundingClientRect();
    const bcs = getComputedStyle(box);
    const radius = parseFloat(bcs.borderTopLeftRadius) || 0;
    for (const r of t.visRects) {
      const dl = r.left - br.left, dr = br.right - r.right, dt = r.top - br.top, db = br.bottom - r.bottom;
      const m = Math.min(dl, dr);
      if (m < 4 && m > -2) { out.edge.push({ sel: sel(t.el), box: sel(box), text: t.text, gapL: Math.round(dl), gapR: Math.round(dr), ...abs(r) }); break; }
    }
  }
  // dedupe edge by box
  const seen = new Set();
  out.edge = out.edge.filter(e => { const k = e.box + '|' + e.sel; if (seen.has(k)) return false; seen.add(k); return true; });

  // overlap between text of unrelated elements
  const items = textItems.filter(t => t.visRects.length).slice(0, 3000);
  const grid = new Map();
  const G = 100;
  items.forEach((t, i) => t.visRects.forEach(r => {
    for (let gx = Math.floor(r.left / G); gx <= Math.floor(r.right / G); gx++)
      for (let gy = Math.floor((r.top + sy) / G); gy <= Math.floor((r.bottom + sy) / G); gy++) {
        const k = gx + ',' + gy; if (!grid.has(k)) grid.set(k, []); grid.get(k).push([i, r]);
      }
  }));
  const pairs = new Set();
  for (const cell of grid.values()) {
    for (let a = 0; a < cell.length; a++) for (let b = a + 1; b < cell.length; b++) {
      const [i, ra] = cell[a], [j, rb] = cell[b];
      if (i === j) continue;
      const ei = items[i].el, ej = items[j].el;
      if (ei === ej) continue;
      const ix = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
      const iy = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
      if (ix > 3 && iy > Math.min(ra.height, rb.height) * 0.35) {
        const k = Math.min(i, j) + '-' + Math.max(i, j);
        if (pairs.has(k)) continue; pairs.add(k);
        out.overlap.push({ a: sel(ei), at: items[i].text, b: sel(ej), bt: items[j].text, ...abs(ra) });
      }
    }
  }
  out.overlap = out.overlap.slice(0, 40);

  // clipped text
  for (const el of all) {
    if (!vis(el) || hiddenAnc(el)) continue;
    const cs = getComputedStyle(el);
    if (!(cs.overflow === 'hidden' || cs.overflowX === 'hidden' || cs.overflowY === 'hidden' || cs.overflow === 'clip')) continue;
    if (!txt(el)) continue;
    if (el.querySelector('img,video,iframe,slideshow-slides,[class*=slide],[class*=carousel]') && el.scrollWidth > el.clientWidth + 2) continue;
    const ellipsis = cs.textOverflow === 'ellipsis' || cs.webkitLineClamp !== 'none' && cs.webkitLineClamp;
    const ow = el.scrollWidth > el.clientWidth + 2 && (cs.overflowX !== 'auto' && cs.overflowX !== 'scroll');
    const oh = el.scrollHeight > el.clientHeight + 2 && (cs.overflowY !== 'auto' && cs.overflowY !== 'scroll');
    if ((ow || oh) && el.children.length < 40) {
      // check that it actually has text beyond the box
      const br = el.getBoundingClientRect();
      const cut = textItems.some(t => el.contains(t.el) && t.rects.some(r => r.right > br.right + 2 || r.bottom > br.bottom + 2 || r.left < br.left - 2));
      if (cut && !ellipsis) out.clipped.push({ sel: sel(el), text: txt(el), ow, oh, ellipsis: !!ellipsis, ...abs(br) });
    }
  }
  // empty blocks
  for (const el of all) {
    if (!['SECTION', 'DIV', 'ARTICLE', 'ASIDE', 'LI', 'P', 'H1', 'H2', 'H3'].includes(el.tagName)) continue;
    if (!vis(el) || hiddenAnc(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.height < 60 || r.width < 120) continue;
    if (txt(el)) continue;
    if (el.querySelector('img,svg,video,iframe,input,canvas,picture,button,select,textarea,model-viewer,shopify-accelerated-checkout')) continue;
    const cs = getComputedStyle(el);
    if (cs.backgroundImage !== 'none') continue;
    if (cs.position === 'absolute' || cs.position === 'fixed') continue;
    // only report outermost
    out.empty.push({ sel: sel(el), ...abs(r), _el: el });
  }
  out.empty = out.empty.filter(e => !out.empty.some(o => o !== e && o._el.contains(e._el))).map(({ _el, ...e }) => e);
  // elements touching or cut by the edge of a box / clipping container (e.g. badge cut by card bottom)
  out.clipEdge = [];
  {
    const seenCE = new Set();
    const hasPaint = (el) => { const cs = getComputedStyle(el); const bg = cs.backgroundColor; return (bg && bg !== 'transparent' && !/rgba\(.*,\s*0\)$/.test(bg)) || (parseFloat(cs.borderBottomWidth) > 0 && cs.borderBottomStyle !== 'none'); };
    const cands = new Set(textItems.map(t => t.el));
    for (const el of all) if (!cands.has(el) && el.childElementCount <= 3 && hasPaint(el) && vis(el) && !hiddenAnc(el)) { const r = el.getBoundingClientRect(); if (r.width < W * 0.8 && r.height < 120 && r.height > 8) cands.add(el); }
    for (const el of cands) {
      if (el.closest('img,picture,svg,video,slideshow-component,[class*=slideshow],[class*=carousel],[class*=marquee],input,select,textarea,button')) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) continue;
      for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
        const cs = getComputedStyle(a);
        const clipY = /hidden|clip/.test(cs.overflowY), clipX = /hidden|clip/.test(cs.overflowX);
        const box = boxSet.has(a);
        if (!clipY && !clipX && !box) continue;
        if (/auto|scroll/.test(cs.overflowX + cs.overflowY)) break;
        const ar = a.getBoundingClientRect();
        if (ar.height < 30) break;
        const gb = ar.bottom - r.bottom, gt = r.top - ar.top, gl = r.left - ar.left, gr = ar.right - r.right;
        // card/box: content must keep >=4px from the box edges; clipping container: element must not be cut
        const lim = box ? 4 : 1;
        const bad = [];
        if (gb < lim && r.bottom > ar.top + 10) bad.push('bottom ' + Math.round(gb));
        if (gt < lim && gt > -r.height && r.top < ar.bottom - 10 && (clipY || box) && !box) bad.push('top ' + Math.round(gt));
        if (bad.length) {
          const k = sel(a) + '|' + sel(el);
          if (!seenCE.has(k)) { seenCE.add(k); out.clipEdge.push({ sel: sel(el), box: sel(a), text: txt(el).slice(0, 40), gaps: bad.join(','), clips: clipY, ...abs(r) }); }
        }
        break;
      }
    }
    out.clipEdge = out.clipEdge.slice(0, 40);
  }
  // broken images
  for (const img of document.images) {
    if (hiddenAnc(img)) continue;
    if (img.complete && img.naturalWidth === 0 && (img.currentSrc || img.src)) out.brokenImg.push({ src: (img.currentSrc || img.src).slice(0, 120), sel: sel(img), alt: img.alt });
  }
  return out;
};

async function run() {
  fs.mkdirSync(path.join(OUT, 'shots'), { recursive: true });
  const browser = await chromium.launch();
  const jobs = [];
  for (const w of WIDTHS) for (const l of LANGS) for (const p of PATHS) jobs.push({ w, l, p });
  const prev = fs.existsSync(path.join(OUT, 'results.json')) ? JSON.parse(fs.readFileSync(path.join(OUT, 'results.json'))) : [];
  const results = prev.filter(x => x.status === 200 || x.status === 404);
  const doneK = new Set(results.map(x => x.width + '|' + x.lang + '|' + x.type));
  for (let i = jobs.length - 1; i >= 0; i--) if (doneK.has(jobs[i].w + '|' + jobs[i].l + '|' + jobs[i].p[0])) jobs.splice(i, 1);
  console.log('todo', jobs.length);
  let idx = 0;
  const worker = async () => {
    const ctxs = {};
    while (idx < jobs.length) {
      const { w, l, p } = jobs[idx++];
      const key = w + (p[2] ? '-fill' : '');
      if (!ctxs[w]) ctxs[w] = await browser.newContext({ viewport: { width: w, height: w < 600 ? 780 : 900 }, deviceScaleFactor: 1, isMobile: BR !== 'firefox' && w < 600, hasTouch: w < 600, locale: l === 'nb' ? 'nb-NO' : l });
      const ctx = ctxs[w];
      const page = await ctx.newPage();
      const pref = l === 'es' ? '' : '/' + l;
      const url = B + pref + (p[1] === '/' && pref ? '' : p[1]);
      const rec = { lang: l, width: w, type: p[0], url };
      try {
        await ctx.clearCookies();
        if (p[2] === 'fill') {
          await page.goto(B + pref + '/', { waitUntil: 'domcontentloaded', timeout: 45000 });
          await page.evaluate(async (v) => { await fetch('/cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ items: [{ id: v, quantity: 1 }] }) }); }, VARIANT);
        }
        let resp;
        for (let a = 0; a < 6; a++) {
          resp = await page.goto(url, { waitUntil: 'load', timeout: 60000 });
          if (!resp || resp.status() !== 429) break;
          await page.waitForTimeout(20000 * (a + 1));
        }
        rec.status = resp ? resp.status() : 0;
        if (rec.status === 429) throw new Error('429');
        rec.finalUrl = page.url();
        // scroll to trigger lazy images
        await page.evaluate(async () => {
          const h = () => document.documentElement.scrollHeight;
          for (let y = 0; y < h() && y < 40000; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); }
          window.scrollTo(0, 0);
        });
        await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
        await page.waitForTimeout(500);
        // desktop: the theme scrolls inside .page-wrapper (height 100vh, overflow auto). ANALYZE clips every text rect by its
        // clipping ancestors, so without this only the FIRST SCREEN was analysed at >=990 px (Fable 17.12: planted overlap not seen).
        await page.addStyleTag({ content: 'html,body,.page-wrapper{height:auto!important;max-height:none!important;overflow:visible!important}' }).catch(() => {});
        await page.waitForTimeout(250);
        rec.res = await page.evaluate(ANALYZE);
        if (w >= 990) { await page.addStyleTag({ content: 'html,body{height:auto!important;overflow:visible!important}.page-wrapper{height:auto!important;overflow:visible!important}' }); await page.waitForTimeout(300); }
        const shot = `${p[0]}_${l}_${w}.jpg`;
        await page.screenshot({ path: path.join(OUT, 'shots', shot), fullPage: true, type: 'jpeg', quality: 55 });
        rec.shot = shot;
        if (p[2] === 'fill') await ctx.clearCookies();
      } catch (e) { rec.error = String(e).slice(0, 200); }
      await page.close();
      results.push(rec);
      if (results.length % 25 === 0) { console.log(results.length + '/' + jobs.length); fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(results)); }
    }
    for (const c of Object.values(ctxs)) await c.close();
  };
  await Promise.all(Array.from({ length: PAR }, worker));
  fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(results));
  await browser.close();
  console.log('done', results.length);
}
run();

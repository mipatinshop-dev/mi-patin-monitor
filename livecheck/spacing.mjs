// spacing.mjs — R38 (Alex 18.12): distancias iguales entre bloques/chips/plitkas y nada cortado de lado sin scroll.
//   [PREVIEW=<id tema>] [SP_PAGES=/,/collections/all,...] [SP_WIDTHS=390,1440] node spacing.mjs OUTDIR
// Reglas por página y ancho:
//  A) OVERFLOW: elemento visible dentro de <main> que sobresale del viewport (>2 px) sin ningún antepasado con overflow-x auto/scroll/hidden.
//  B) CORTADO: fila con overflow-x hidden cuyo contenido es más ancho que ella (texto «Casc…» cortado sin flechas ni scroll).
//  E) PEGADOS VERTICAL: dos bloques con borde/fondo, uno bajo otro (solape horizontal >50 %), sin ser padre/hijo, con hueco vertical <4 px (p.ej. botón «Ver todas las marcas» pegado a la última fila de plitkas).
//  F) BORDES DESIGUALES (SP_EDGES=0 la apaga): bloques con borde de casi todo el ancho con margen izquierdo/derecho distinto (>2 px) en una misma pagina.
//  C) GAP DESIGUAL: contenedor flex/grid con ≥3 hijos visibles (chips, plitkas, tarjetas): huecos entre vecinos de la misma fila
//     difieren >2 px, o algún hueco < 8 px entre chips/botones/tarjetas con borde (pegados).
// Escribe OUTDIR/spacing.json; exit 1 si hay problemas, 2 si ciego.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2] || '.';
const BASE = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, '');
const PV = (process.env.PREVIEW || process.env.PREVIEW_THEME_ID || '').trim();
const PAGES = (process.env.SP_PAGES || '/,/collections,/collections/all,/collections/cargadores,/collections/frenos,/collections/ruedas,/collections/cascos-chalecos,/collections/accesorios,/collections/bolsas-transporte,/collections/bicicletas-electricas,/collections/patinetes-electricos,/collections/xiaomi,/collections/xiaomi-m365,/products/cargador-36v-3a-original-ninebot-g65,/products/neumatico-10x2-6-1-wanda,/products/patinete-niu-kqi2-pro-es-gy,/products/commando-fatbike-verde-militar-blanco,/products/integra-sport-negro-3,/search?q=xiaomi,/cart,/blogs/blog,/blogs/blog/casco-luces-chaleco-patinete-electrico,/pages/contact,/pages/envios,/pages/devoluciones,/pages/garantia,/pages/preguntas-frecuentes').split(',').filter(Boolean);
const WIDTHS = (process.env.SP_WIDTHS || '390,1440').split(',').map(Number);
const res = { preview: PV || 'live', at: Math.floor(Date.now() / 1000), problems: [] };
let code = 0;
const EDGES = process.env.SP_EDGES !== '0'; // regla F activa por defecto (SP_EDGES=0 la apaga)
const b = await chromium.launch();
try {
  for (const w of WIDTHS) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 }, locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; MiPatinTienda-QA)' });
    const p = await ctx.newPage();
    if (process.env.SP_SELFTEST) await p.addInitScript(() => document.addEventListener('DOMContentLoaded', () => {
      const m = document.querySelector('main') || document.body; const d = document.createElement('div');
      d.innerHTML = '<div style="display:flex;gap:0"><a style="border:1px solid #000;padding:4px">uno</a><a style="border:1px solid #000;padding:4px;margin-left:14px">dos</a><a style="border:1px solid #000;padding:4px">tres</a></div><div style="width:900px;height:20px;background:red">ancho</div><div class="st-a" style="border:1px solid #000;height:40px">a</div><div class="st-b" style="border:1px solid #000;height:40px">b</div>';
      m.prepend(d);
    }));
    if (PV) await p.goto(`${BASE}/?preview_theme_id=${PV}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    for (const path of PAGES) {
      const r = await p.goto(BASE + path, { waitUntil: 'load', timeout: 60000 }).catch(() => null);
      await p.waitForTimeout(1500);
      const tid = await p.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
      if (!r || r.status() !== 200 || (PV && tid !== PV)) { res.error = `SCRIPT CIEGO: ${path} HTTP ${r && r.status()} tema «${tid}»`; code = 2; break; }
      const found = await p.evaluate((EDGES) => {
        const out = [], W = document.documentElement.clientWidth, root = document.querySelector('main') || document.body;
        const vis = (e) => { const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
        const name = (e) => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
        const clipAnc = (e) => { for (let s = e.parentElement; s && s !== document.body; s = s.parentElement) { const o = getComputedStyle(s).overflowX; if (o !== 'visible') return s; } return null; };
        for (const e of root.querySelectorAll('*')) {
          if (!vis(e)) continue; const r = e.getBoundingClientRect();
          if (r.right > W + 2 && getComputedStyle(e).position !== 'fixed' && !clipAnc(e)) out.push(['OVERFLOW', name(e), Math.round(r.right) + 'px > ' + W]);
          const cs = getComputedStyle(e);
          if (cs.overflowX === 'hidden' && e.scrollWidth > e.clientWidth + 4 && e.children.length >= 3 && /flex|grid/.test(cs.display)) {
            const kids = [...e.children].filter(vis); const er = e.getBoundingClientRect();
            if (kids.some(k => { const kr = k.getBoundingClientRect(); return kr.left < er.right && kr.right > er.right + 2; })) out.push(['CORTADO', name(e), 'contenido ' + e.scrollWidth + ' > ' + e.clientWidth + ' sin scroll']);
          }
          if ((cs.overflowX === 'auto' || cs.overflowX === 'scroll') && W >= 1024 && e.scrollWidth > e.clientWidth + 4 && e.children.length >= 3) {
            // D) fila que se corta en escritorio: debe haber barra visible o flechas (botón hermano/antepasado cercano con aria-label/clase prev|next|arrow)
            const bar = e.offsetHeight - e.clientHeight > 4;
            const host = e.parentElement && e.parentElement.parentElement || e.parentElement;
            const arrows = host && host.querySelector('[class*="arrow"],[class*="prev"],[class*="next"],[aria-label*="iguiente"],[aria-label*="revious"],[aria-label*="next" i],[class*="__more"]:not([hidden])');
            if (!bar && !arrows) out.push(['CORTADO SIN PISTA', name(e), 'contenido ' + e.scrollWidth + ' > ' + e.clientWidth + ' sin barra ni flechas (escritorio)']);
          }
          if (/flex|grid/.test(cs.display)) {
            const kids = [...e.children].filter(k => vis(k) && getComputedStyle(k).position !== 'absolute' && getComputedStyle(k).position !== 'fixed');
            if (kids.length < 3) continue;
            const boxed = kids.filter(k => { const c = getComputedStyle(k); const t = k.matches('a,button,li') ? (k.querySelector('a,button') || k) : k; const ct = getComputedStyle(t); return parseFloat(ct.borderTopWidth) > 0 || (ct.backgroundColor !== 'rgba(0, 0, 0, 0)' && ct.backgroundColor !== c.color); });
            if (boxed.length < 3) continue;
            const rows = {}; kids.forEach(k => { const r = k.getBoundingClientRect(); const key = Math.round(r.top / 4); (rows[key] = rows[key] || []).push(r); });
            const gaps = [];
            Object.values(rows).forEach(rs => { rs.sort((a, b) => a.left - b.left); for (let i = 1; i < rs.length; i++) gaps.push(rs[i].left - rs[i - 1].right); });
            const hg = gaps.filter(g => g > -1 && g < 200);
            if (hg.length >= 2) {
              const mn = Math.min(...hg), mx = Math.max(...hg);
              if (mx - mn > 2) out.push(['GAP DESIGUAL', name(e), hg.map(g => Math.round(g)).join('/') + ' px']);
              else if (mn < 8 && !/swatch|dot|pag|thumb|media|slide/i.test(name(e))) out.push(['PEGADOS', name(e), 'hueco ' + Math.round(mn) + ' px < 8']);
            }
          }
        }
        {
          const boxed2 = (e) => { const c = getComputedStyle(e); return parseFloat(c.borderTopWidth) > 0 || parseFloat(c.borderBottomWidth) > 0 || (c.backgroundColor !== 'rgba(0, 0, 0, 0)' && c.backgroundColor !== 'rgb(255, 255, 255)'); };
          const bx = [...root.querySelectorAll('*')].filter(e => vis(e) && boxed2(e) && e.getBoundingClientRect().height < 700 && e.getBoundingClientRect().width > 40 && !/swatch|dot|slide|thumb|sticky|progress/i.test(typeof e.className === 'string' ? e.className : ''));
          for (const a of bx) { const ra = a.getBoundingClientRect(); if (getComputedStyle(a).position === 'fixed' || getComputedStyle(a).position === 'sticky') continue; if (a.closest('[class*="sticky"]')) continue;
            for (const c of bx) { if (a === c || a.contains(c) || c.contains(a)) continue; if (c.closest('[class*="sticky"]')) continue; if (a.parentElement === c.parentElement && a.tagName === c.tagName && a.className === c.className) continue; if (/^(TABLE|THEAD|TBODY|TFOOT|TR|TH|TD|CAPTION)$/.test(a.tagName) || /^(TABLE|THEAD|TBODY|TFOOT|TR|TH|TD|CAPTION)$/.test(c.tagName)) continue; const rc = c.getBoundingClientRect();
              const ov = Math.min(ra.right, rc.right) - Math.max(ra.left, rc.left); if (ov < Math.min(ra.width, rc.width) * 0.5) continue;
              const gap = rc.top - ra.bottom; if (gap >= -1 && gap < 4) out.push(['PEGADOS VERTICAL', name(a) + ' / ' + name(c), 'hueco ' + Math.round(gap) + ' px (y=' + Math.round(ra.bottom + scrollY) + ')']); } }
        }
        {
          // F) BORDES DESIGUALES: bloques de ancho casi completo (>=80 %), con borde, no anidados en otro bloque con borde: mismo margen izquierdo/derecho (+-2 px).
          const bx2 = (e) => { const c = getComputedStyle(e); return parseFloat(c.borderTopWidth) > 0 && parseFloat(c.borderTopLeftRadius) > 4 && c.display !== 'inline'; };
          const top = [...root.querySelectorAll('*')].filter(e => vis(e) && bx2(e) && e.getBoundingClientRect().width >= W * 0.8 && e.getBoundingClientRect().height > 40 && getComputedStyle(e).position !== 'fixed' && !e.matches('media-gallery,button,.button,[class*="btn"]') && ![...(function* () { for (let a = e.parentElement; a && a !== root; a = a.parentElement) yield a; })()].some(bx2));
          const L = top.map(e => Math.round(e.getBoundingClientRect().left)), R = top.map(e => Math.round(W - e.getBoundingClientRect().right));
          if (EDGES && top.length >= 2 && (Math.max(...L) - Math.min(...L) > 2 || Math.max(...R) - Math.min(...R) > 2)) out.push(['BORDES DESIGUALES', top.length + ' bloques', 'izq ' + [...new Set(L)].join('/') + ' der ' + [...new Set(R)].join('/') + ' px']);
        }
        const seen = new Set(); return out.filter(x => { const k = x.join('|'); if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 40);
      }, EDGES);
      found.forEach(f => res.problems.push(`${w}px ${path}: ${f[0]} ${f[1]} — ${f[2]}`));
    }
    await ctx.close(); if (code) break;
  }
} finally { await b.close(); }
if (!code && res.problems.length) code = 1;
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(`${OUT}/spacing.json`, JSON.stringify(res, null, 1));
console.log(res.error || (res.problems.length ? 'ESPACIADO: ' + res.problems.length + ' problemas\n' + res.problems.join('\n') : 'ESPACIADO OK'));
process.exit(code);
// selftest: SP_SELFTEST=1 SP_PAGES=/collections/frenos SP_WIDTHS=390 -> exit 1 (GAP DESIGUAL + OVERFLOW)

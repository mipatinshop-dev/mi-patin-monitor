// hdr_overlap: 28.12 los iconos de la cabecera no se solapan (buscar, cuenta, carrito, idioma, menú) en móvil 320–430 px, tablet y PC,
// y el botón de cuenta tiene un solo svg. Causa del hallazgo (captura iPhone de Alex): desde el 18.12 la cuenta es un enlace normal y buscar y cuenta compartían columna.
// Uso: node hdr_overlap_check.mjs THEME_ID|live [langs]   (por defecto: es en todos los anchos; los 17 idiomas a 390 y 320)
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T = process.argv[2], B = 'https://tienda.mi-patin.es';
if (!T) { console.log('uso: hdr_overlap_check.mjs THEME_ID|live [langs]'); process.exit(2); }
const ALL = 'es,en,de,fr,it,pt,nl,pl,ru,uk,cs,hu,ro,bg,el,hr,sv'.split(',');
const WIDTHS = [320, 340, 360, 375, 390, 414, 430, 768, 1280];
const only = process.argv[3] ? process.argv[3].split(',') : null;
const q = T === 'live' ? '' : `?preview_theme_id=${T}`;
const br = await chromium.launch(); const P = [];
async function probe(l, w) {
  const ctx = await br.newContext({ userAgent: 'mp-gate/1.0', locale: 'es-ES', viewport: { width: w, height: 800 } }); const pg = await ctx.newPage();
  const u = `${B}${l === 'es' ? '' : '/' + l}/${q}`;
  await pg.goto(u, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(2500);
  if (q) { await pg.goto(u, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(2500); }
  const r = await pg.evaluate(() => {
    const vis = s => [...document.querySelectorAll(s)].filter(e => e.getBoundingClientRect().width > 0).map(e => { const b = e.getBoundingClientRect(); return [s.split(' ').pop().replace(/[.\[\]*="]/g, '').slice(0, 14), Math.round(b.left), Math.round(b.right)]; });
    const boxes = [].concat(vis('header .header__icon--menu'), vis('header .mp-locbtn'), vis('header .search-action'), vis('header .account-button'), vis('header .header-actions__cart-icon'));
    const ov = []; for (let a = 0; a < boxes.length; a++) for (let c = a + 1; c < boxes.length; c++) { const o = Math.min(boxes[a][2], boxes[c][2]) - Math.max(boxes[a][1], boxes[c][1]); if (o > 2) ov.push(`${boxes[a][0]}/${boxes[c][0]} ${o}px`); }
    const acc = document.querySelector('header .account-button');
    return { ov, svgs: acc ? acc.querySelectorAll('svg').length : -1, out: boxes.filter(b => b[2] > innerWidth + 1).map(b => b[0]) };
  });
  await ctx.close();
  return r;
}
for (const l of (only || ALL)) {
  const widths = (only || l === 'es') ? WIDTHS : [390, 320];
  for (const w of widths) {
    const r = await probe(l, w);
    if (r.ov.length) P.push(`${l} ${w} px: iconos de la cabecera solapados (${r.ov.join(', ')})`);
    if (r.svgs !== 1) P.push(`${l} ${w} px: el botón de cuenta tiene ${r.svgs} svg (debe ser 1)`);
    if (r.out.length) P.push(`${l} ${w} px: sale de la pantalla (${r.out.join(', ')})`);
    await new Promise(x => setTimeout(x, 1500));
  }
}
await br.close();
console.log(`## Cabecera sin solapes (${P.length})`); P.forEach(x => console.log('  ' + x)); process.exit(P.length ? 1 : 0);

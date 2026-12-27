// hdr_sticky: T81 (la barra «añadir al carrito» oculta no recibe foco con Tab) y T82 (a 320 px los iconos de la cabecera caben).
// Uso: node hdr_sticky_check.mjs THEME_ID [langs]   (por defecto los 17 idiomas; pausa entre idiomas)
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T = process.argv[2], B = 'https://tienda.mi-patin.es';
if (!T) { console.log('uso: hdr_sticky_check.mjs THEME_ID [langs]'); process.exit(2); }
const LANGS = (process.argv[3] || 'es,en,de,fr,it,pt,nl,pl,ru,uk,cs,hu,ro,bg,el,hr,sv').split(',');
const br = await chromium.launch(); const P = [];
for (const l of LANGS) {
  const ctx = await br.newContext({ userAgent: 'mp-gate/1.0', locale: 'es-ES', viewport: { width: 320, height: 700 }, isMobile: true, hasTouch: true }); const pg = await ctx.newPage();
  await pg.goto(`${B}${l === 'es' ? '' : '/' + l}/?preview_theme_id=${T}`, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(3500);
  const bad = await pg.evaluate(() => [...document.querySelectorAll('header a, header button')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 0)
    .map(e => { const b = e.getBoundingClientRect(); return { t: (e.getAttribute('aria-label') || e.textContent || '').trim().slice(0, 20), r: Math.round(b.right), l: Math.round(b.left) }; }).filter(x => x.r > innerWidth + 1 || x.l < -1));
  for (const x of bad) P.push(`${l} 320 px: «${x.t}» sale de la pantalla (${x.l}…${x.r})`);
  if (l === LANGS[0]) {
    const h = await (await pg.request.get(`${B}/collections/cargadores/products.json?limit=1`, { headers: { 'user-agent': 'mp-gate/1.0' } })).json();
    await pg.goto(`${B}/products/${h.products[0].handle}?preview_theme_id=${T}`, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(4000);
    const f = await pg.evaluate(() => { const b = document.querySelector('.sticky-add-to-cart__bar'); if (!b) return null;
      return { stuck: b.dataset.stuck, vis: getComputedStyle(b).visibility, btn: getComputedStyle(b.querySelector('button')||b).visibility }; });
    if (f && f.stuck !== 'true' && f.btn !== 'hidden') P.push(`ficha: barra sticky oculta (stuck=${f.stuck}) pero enfocable (visibility ${f.btn})`);
  }
  await ctx.close(); await new Promise(x => setTimeout(x, 3500));
}
await br.close();
console.log(`## Cabecera 320 px y barra sticky (${P.length})`); P.forEach(x => console.log('  ' + x)); process.exit(P.length ? 1 : 0);

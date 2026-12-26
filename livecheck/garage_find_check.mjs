// garage_find: ventana «Mi patinete» (hallazgos 90/91, 26.12).
// 90: el buscador debe ignorar espacios/guiones («mi4 ultra», «xiaomi mi3», «mi4» encuentran los Xiaomi Mi 4 / Mi 3).
// 91: sin resultados («zhepir») debe aparecer el aviso con enlace a /search?q=<consulta>.
// Uso: node garage_find_check.mjs THEME_ID [langs=es,de,ru]
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T = process.argv[2], B = 'https://tienda.mi-patin.es'; const LANGS = (process.argv[3] || 'es,de,ru').split(',');
if (!T) { console.log('uso: garage_find_check.mjs THEME_ID [langs]'); process.exit(2); }
const MIN = { 'mi4 ultra': 1, 'xiaomi mi3': 1, 'mi4': 8, 'xiaomi mi4': 8, 'kqi3': 1, 'm365': 1 };
const br = await chromium.launch(); const P = [];
for (const lang of LANGS) {
  const ctx = await br.newContext({ userAgent: 'mp-gate/1.0', locale: 'es-ES', viewport: { width: 1280, height: 900 } }); const pg = await ctx.newPage();
  await pg.goto(`${B}${lang === 'es' ? '' : '/' + lang}/?preview_theme_id=${T}`, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(4000);
  await pg.locator('[data-mp-gopen]').first().click({ force: true }).catch(() => {}); await pg.waitForTimeout(2000);
  if (!(await pg.$('[data-gd-q]'))) { P.push(`${lang}: no abre la ventana «Mi patinete»`); await ctx.close(); continue; }
  for (const [q, min] of Object.entries(MIN)) {
    await pg.fill('[data-gd-q]', q); await pg.waitForTimeout(600);
    const n = await pg.evaluate(() => [...document.querySelectorAll('#mp-gd .mp-gd__b li[data-n]')].filter(l => !l.hidden && !l.closest('[hidden]')).length);
    if (n < min) P.push(`${lang}: «${q}» da ${n} resultados (mínimo ${min})`);
  }
  for (const q of ['zhepir', 'kugoo kirin g2']) {
    await pg.fill('[data-gd-q]', q); await pg.waitForTimeout(600);
    const r = await pg.evaluate(() => { const n = document.querySelector('[data-gd-none]'); const a = n && n.querySelector('[data-gd-all]');
      return { vis: !!n && !n.hidden && n.offsetParent !== null, href: a ? a.getAttribute('href') : '', txt: n ? n.innerText.trim() : '' }; });
    if (!r.vis) P.push(`${lang}: «${q}» sin resultados y sin aviso`);
    else if (!r.href.includes('search?q=' + encodeURIComponent(q))) P.push(`${lang}: «${q}» el enlace no lleva la consulta (${r.href})`);
    else if (lang !== 'es' && /No encontramos/.test(r.txt)) P.push(`${lang}: aviso sin traducir`);
  }
  await pg.fill('[data-gd-q]', 'xiaomi'); await pg.waitForTimeout(500);
  const hid = await pg.evaluate(() => { const n = document.querySelector('[data-gd-none]'); return !n || n.hidden; });
  if (!hid) P.push(`${lang}: el aviso sigue visible con resultados`);
  await ctx.close(); await new Promise(x => setTimeout(x, 5000));
}
await br.close();
console.log(`## Mi patinete: búsqueda (${P.length})`); P.forEach(x => console.log('  ' + x)); process.exit(P.length ? 1 : 0);

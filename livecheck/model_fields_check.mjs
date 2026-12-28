// model_fields: hallazgo 95 (28.12) — TODOS los campos de búsqueda de modelo ignoran espacios, guiones y puntos
// («mi4 ultra», «mi4», «mi3», «mi4 lite», «xiaomi mi3» deben encontrar los Xiaomi Mi 4 / Mi 3, igual que «mi 4 ultra»).
// Campos: selector de cargador de /collections/cargadores (.mp-chg__q) y buscador de la página /pages/marcas (.mp-marcas__q); la ventana «Mi patinete» la cubre garage_find.
// Uso: node model_fields_check.mjs THEME_ID|live [langs=es,de,ru]   (móvil 390 y PC 1280)
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T = process.argv[2], B = 'https://tienda.mi-patin.es'; const LANGS = (process.argv[3] || 'es,de,ru').split(',');
if (!T) { console.log('uso: model_fields_check.mjs THEME_ID|live [langs]'); process.exit(2); }
const q = T === 'live' ? '' : `?preview_theme_id=${T}`;
const QS = ['mi4 ultra', 'mi4', 'mi3', 'mi4 lite', 'xiaomi mi3'];
const br = await chromium.launch(); const P = [];
async function open(pg, url) { await pg.goto(url, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(2500); if (q) { await pg.goto(url, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(2500); } }
for (const lang of LANGS) for (const w of [390, 1280]) {
  const ctx = await br.newContext({ userAgent: 'mp-gate/1.0', locale: 'es-ES', viewport: { width: w, height: 900 } }); const pg = await ctx.newPage(); const pre = lang === 'es' ? '' : '/' + lang;
  await open(pg, `${B}${pre}/collections/cargadores${q}`);
  const chg = pg.locator('.mp-chg__q input[data-q]');
  if (!(await chg.count())) P.push(`${lang} ${w}: no hay selector de cargador en /collections/cargadores`);
  else for (const s of QS) { await chg.fill(''); await chg.fill(s); await pg.waitForTimeout(400);
    const n = await pg.evaluate(() => document.querySelectorAll('.mp-chg__sug li button[data-m]').length);
    if (n < 1) P.push(`${lang} ${w}: selector de cargador, «${s}» no encuentra nada`); }
  await open(pg, `${B}${pre}/pages/marcas${q}`);
  const mq = pg.locator('.mp-marcas__q');
  if (!(await mq.count())) P.push(`${lang} ${w}: no hay buscador en /pages/marcas`);
  else for (const s of QS) { await mq.fill(''); await mq.fill(s); await pg.waitForTimeout(300);
    const n = await pg.evaluate(() => [...document.querySelectorAll('.mp-marcas__b li')].filter(l => !l.hidden && !l.closest('[hidden]')).length);
    if (n < 1) P.push(`${lang} ${w}: buscador de marcas, «${s}» no encuentra nada`); }
  await ctx.close(); await new Promise(x => setTimeout(x, 2500));
}
await br.close();
console.log(`## Campos de búsqueda de modelo (${P.length})`); P.forEach(x => console.log('  ' + x)); process.exit(P.length ? 1 : 0);

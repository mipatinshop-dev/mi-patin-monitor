// gx_pre_check: bloque GX16 «¿No sabes qué conector tiene tu cargador?» (hallazgo 88).
// Reglas: (1) en la ficha el conector/adaptador NO viene marcado y «Añadir todo» está oculto hasta elegir;
//         (2) tras elegir un adaptador, el botón aparece; (3) en cargadores NIU no hay bloque.
// Uso: node gx_pre_check.mjs THEME_ID    (lee /collections/cargadores/products.json; ~6 fichas, pausa entre ellas)
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T = process.argv[2], B = 'https://tienda.mi-patin.es';
if (!T) { console.log('uso: gx_pre_check.mjs THEME_ID'); process.exit(2); }
const j = await (await fetch(`${B}/collections/cargadores/products.json?limit=250`, { headers: { 'user-agent': 'mp-gate/1.0' } })).json();
const volt = h => { const m = h.match(/cargador-(36|48|60)v-salida/); return m ? m[1] : null; };
const gx = j.products.filter(p => volt(p.handle) && /gx16/.test(p.handle)).slice(0, 2).map(p => p.handle);
const other = j.products.filter(p => volt(p.handle) && !/gx16|niu/.test(p.handle)).slice(0, 2).map(p => p.handle);
const niu = j.products.filter(p => /niu/.test(p.handle) && /48v|36v|60v/.test(p.handle)).slice(0, 2).map(p => p.handle);
const br = await chromium.launch(); const ctx = await br.newContext({ userAgent: 'mp-gate/1.0', locale: 'es-ES', viewport: { width: 390, height: 844 } });
const pg = await ctx.newPage(); const P = [];
for (const [kind, hs] of [['gx', gx], ['otro', other], ['niu', niu]]) for (const h of hs) {
  await pg.goto(`${B}/products/${h}?preview_theme_id=${T}`, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(4500);
  const r = await pg.evaluate(() => { const b = document.querySelector('[data-mp-gx]'); if (!b) return { box: false };
    const pr = [...b.querySelectorAll('[data-g=a] button[aria-pressed=true]')].length, btn = b.querySelector('.mp-gx__btn');
    return { box: !b.hidden, pressedAdapters: pr, btnHidden: !btn || btn.hidden }; });
  if (kind === 'niu' && r.box) P.push(`${h}: bloque GX16 en cargador NIU`);
  if (r.box && r.pressedAdapters > 0) P.push(`${h}: adaptador marcado de antemano`);
  if (r.box && !r.btnHidden) P.push(`${h}: «Añadir todo» activo sin elegir adaptador`);
  if (r.box) { await pg.locator('[data-mp-gx] [data-g=a] button').first().click(); await pg.waitForTimeout(500);
    const after = await pg.evaluate(() => { const btn = document.querySelector('[data-mp-gx] .mp-gx__btn'); return !!btn && !btn.hidden; });
    if (!after) P.push(`${h}: tras elegir adaptador no aparece «Añadir todo»`); }
  console.log(`· ${kind} ${h}: ${JSON.stringify(r)}`); await new Promise(x => setTimeout(x, 6000));
}
if (!gx.length) P.push('no se encontró ficha de cargador GX16 para probar');
await br.close();
console.log(`## GX16 preselección (${P.length})`); P.forEach(x => console.log('  ' + x)); process.exit(P.length ? 1 : 0);

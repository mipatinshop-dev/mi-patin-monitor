// /ar /tr /nb dan 404 A PROPÓSITO; la página 404 debe llevar al visitante a una sección o a la home.
// Pasa si tras 6 s la URL final ya no empieza por /<loc>/ y la página final carga (sin «404»). 1 página cada ≥3 s.
import { createRequire } from 'module';
const { chromium } = createRequire('/home/user/')('playwright');
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const LOCS = (process.env.LOCS || 'ar,tr,nb').split(',');
const PATHS = (process.env.PATHS || '/,/collections/ruedas,/collections/frenos').split(',');
export function judge(loc, startUrl, finalUrl, status, title) {
  if (status === 429 || /just a moment/i.test(title)) return 'BLIND';
  if (new RegExp(`^https?://[^/]+/${loc}(/|$)`).test(finalUrl)) return `${startUrl}: se queda en ${finalUrl} (la 404 no redirige)`;
  if (/404|no encontrada|not found/i.test(title)) return `${startUrl}: acaba en página de error (${title})`;
  return '';
}
if (process.env.NAV_SELFTEST) {
  const t = [[['ar','h/ar/x','https://h/ar/x',404,'404'],'se queda'],[['ar','h/ar/x','https://h/es',200,'Inicio'],''],
             [['ar','h/ar/x','https://h/es/z',200,'Página no encontrada'],'error']];
  let bad = 0; for (const [a, w] of t) { const g = judge(...a); if (w ? !g.includes(w) : g) { bad++; console.log('FALLO', a, g); } }
  console.log(`langs_cerrados_nav selftest: ${t.length} casos, ${bad} fallos`); process.exit(bad ? 1 : 0);
}
const b = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await b.newContext({ userAgent: 'Mozilla/5.0 mp-livecheck/1.1', viewport: { width: 390, height: 844 }, locale: 'es-ES' });
const pg = await ctx.newPage(); let probs = [], blind = 0;
for (const l of LOCS) for (const p of PATHS) {
  const u = `${BASE}/${l}${p === '/' ? '' : p}`;
  let st = 0; try { const r = await pg.goto(u, { waitUntil: 'load', timeout: 30000 }); st = r ? r.status() : 0; await pg.waitForTimeout(6000); } catch (e) {}
  const j = judge(l, u, pg.url(), st, await pg.title().catch(() => ''));
  console.log((j ? 'MAL  ' : 'OK   ') + u + ' [' + st + '] -> ' + pg.url());
  if (j === 'BLIND') blind++; else if (j) probs.push(j);
  await new Promise(r => setTimeout(r, 3000));
}
await b.close(); probs.forEach(x => console.log('PROBLEMA', x));
console.log(`${probs.length} problemas, ${blind} a ciegas`); process.exit(probs.length ? 1 : (blind ? 2 : 0));

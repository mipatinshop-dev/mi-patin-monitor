// liquid_errors.mjs — «Liquid error» / «Liquid syntax error» visibles en el HTML (el storefront real, no theme_screenshot).
//   [PREVIEW=<id tema>] [LE_LANGS=es,en,de,ru,ar,uk] [LE_PAGES=/,/collections,...] node liquid_errors.mjs OUTDIR   exit 1 = errores, 2 = ciego
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2] || '.';
const BASE = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, '');
const PV = (process.env.PREVIEW || process.env.PREVIEW_THEME_ID || '').trim();
const LANGS = (process.env.LE_LANGS || 'es,en,de,ru,ar,uk').split(',').filter(Boolean);
const PAGES = (process.env.LE_PAGES || '/,/collections,/collections/all,/collections/cargadores,/collections/frenos,/collections/cascos-chalecos,/collections/accesorios,/collections/patinetes-electricos,/products/adaptador-aereo-gx16-a-xlr').split(',').filter(Boolean);
const res = { preview: PV || 'live', at: Math.floor(Date.now() / 1000), problems: [] };
let code = 0;
const b = await chromium.launch();
try {
  const ctx = await b.newContext({ locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; MiPatinTienda-QA)' });
  const p = await ctx.newPage();
  if (PV) await p.goto(`${BASE}/?preview_theme_id=${PV}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  for (const l of LANGS) for (const path of PAGES) {
    const url = BASE + (l === 'es' ? '' : '/' + l) + (path === '/' && l !== 'es' ? '' : path);
    const r = await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 }).catch(() => null);
    const tid = await p.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
    if (!r || r.status() !== 200 || (PV && tid !== PV)) { res.error = `SCRIPT CIEGO: ${url} HTTP ${r && r.status()} tema «${tid}»`; code = 2; break; }
    const html = await p.content();
    const m = html.match(/Liquid (syntax )?error[^<]{0,140}/g);
    if (m) res.problems.push(`${url}: ${[...new Set(m)].slice(0, 3).join(' || ')}`);
  }
} finally { await b.close(); }
if (!code && res.problems.length) code = 1;
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(`${OUT}/liquid_errors.json`, JSON.stringify(res, null, 1));
console.log(res.error || (res.problems.length ? 'LIQUID: ' + res.problems.length + ' páginas con error\n' + res.problems.join('\n') : 'LIQUID OK'));
process.exit(code);

// reviews.mjs — comprueba que las reseñas Judge.me siguen instaladas en el tema (se perdieron? -> FALLO).
//   [PREVIEW=<id tema>] [REV_PRODUCTS=handle1,handle2] [REV_LANGS=es,en,de] node reviews.mjs OUTDIR
// Por cada producto y idioma: bloque .jdgm-review-widget presente, jdgmSettings (app embed activo),
// insignia .jdgm-prev-badge con data-number-of-reviews; en idiomas != es, script mp-jdgm-<lang>.js cargado.
// Con 0 reseñas la insignia se oculta a propósito (mp-ui.css): solo se exige que exista en el HTML.
// Escribe OUTDIR/reviews.json; exit 1 si hay problemas, 2 si el script está ciego (tema equivocado/HTTP).
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2] || '.';
const BASE = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, '');
const PV = (process.env.PREVIEW || process.env.PREVIEW_THEME_ID || '').trim();
const PRODS = (process.env.REV_PRODUCTS || 'adaptador-aereo-gx16-a-xlr').split(',').filter(Boolean);
const LANGS = (process.env.REV_LANGS || 'es,en,de').split(',').filter(Boolean);
const res = { preview: PV || 'live', at: Math.floor(Date.now() / 1000), checks: [], problems: [] };
let code = 0;
const b = await chromium.launch();
try {
  const ctx = await b.newContext({ locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; MiPatinTienda-QA)' });
  const p = await ctx.newPage();
  // REV_SELFTEST=1: quita todo rastro de Judge.me del HTML -> el script DEBE fallar (exit 1)
  if (process.env.REV_SELFTEST) await p.route(/\/products\//, async (route) => { const r = await route.fetch(); const t = (await r.text()).replace(/jdgm/gi, 'xxxx').replace(/mp-jdgm-/g, 'mp-xxxx-'); await route.fulfill({ response: r, body: t }); });
  if (PV) await p.goto(`${BASE}/?preview_theme_id=${PV}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  for (const h of PRODS) for (const l of LANGS) {
    const url = `${BASE}${l === 'es' ? '' : '/' + l}/products/${h}`;
    const r = await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.waitForTimeout(1500);
    const html = await p.content();
    const tid = await p.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
    if (!r || r.status() !== 200 || (PV && tid !== PV)) { res.error = `SCRIPT CIEGO: ${url} HTTP ${r && r.status()} tema «${tid}»`; code = 2; break; }
    const c = {
      url,
      ...(await p.evaluate(() => ({
        widget: !!document.querySelector('.jdgm-review-widget'),
        embed: !!(window.jdgmSettings || document.documentElement.innerHTML.includes('jdgmSettings')),
        badge: !!document.querySelector('.jdgm-prev-badge[data-number-of-reviews], .jdgm-preview-badge'),
      }))),
      lang: l === 'es' ? true : new RegExp(`mp-jdgm-${l}\\.js`).test(html),
    };
    res.checks.push(c);
    for (const k of ['widget', 'embed', 'badge', 'lang']) if (!c[k]) res.problems.push(`${url}: falta ${k === 'widget' ? 'bloque de reseñas (review_widget en templates/product.json)' : k === 'embed' ? 'app embed Judge.me (judgeme_core disabled?)' : k === 'badge' ? 'insignia de estrellas (preview_badge)' : 'traducción mp-jdgm-' + l + '.js (layout/theme.liquid)'}`);
  }
} finally { await b.close(); }
if (!code && res.problems.length) code = 1;
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(`${OUT}/reviews.json`, JSON.stringify(res, null, 1));
console.log(res.error || (res.problems.length ? 'RESEÑAS: ' + res.problems.length + ' problemas\n' + res.problems.join('\n') : `RESEÑAS OK (${res.checks.length} páginas)`));
process.exit(code);
// selftest: REV_SELFTEST=1 node reviews.mjs /tmp/x -> exit 1 (12 problemas); sin él en el tema bueno -> exit 0

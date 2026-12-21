// chg_langs.mjs — el buscador de cargadores (/collections/cargadores) debe llevar los MISMOS datos en todos los idiomas
// (fallo 18.12: seleccion por p.type traducido -> 2 productos en de/fr/en/ru/ar en vez de 61).
//   [PREVIEW=<id tema>] [CHG_LANGS=es,en,de,fr,ru,ar] [CHG_MIN=50] node chg_langs.mjs OUTDIR   exit 1 = datos distintos / pocos, 2 = ciego
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2] || '.';
const BASE = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, '');
const PV = (process.env.PREVIEW || process.env.PREVIEW_THEME_ID || '').trim();
const LANGS = (process.env.CHG_LANGS || 'es,en,de,fr,ru,ar,uk,pl,it,nl,cs,bg,el,hr,hu,nb,pt,ro,sv,tr').split(',').filter(Boolean);
const MIN = parseInt(process.env.CHG_MIN || '50', 10);
const res = { preview: PV || 'live', at: Math.floor(Date.now() / 1000), counts: {}, ids: {}, problems: [] };
let code = 0;
const b = await chromium.launch();
try {
  const ctx = await b.newContext({ locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; MiPatinTienda-QA)' });
  const p = await ctx.newPage();
  if (PV) await p.goto(`${BASE}/?preview_theme_id=${PV}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  for (const l of LANGS) {
    const url = `${BASE}${l === 'es' ? '' : '/' + l}/collections/cargadores`;
    const r = await p.goto(url, { waitUntil: 'load', timeout: 60000 }).catch(() => null);
    await p.waitForTimeout(2500);
    const tid = await p.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
    if (!r || r.status() !== 200 || (PV && tid !== PV)) { res.error = `SCRIPT CIEGO: ${url} HTTP ${r && r.status()} tema «${tid}»`; code = 2; break; }
    res.ids[l] = await p.evaluate(() => { const d = document.querySelector('[data-mp-chg] [data-d]'); return d ? JSON.parse(d.textContent).p.map(x => x.id).sort((a, b) => a - b) : null; });
    res.counts[l] = await p.evaluate(() => { const d = document.querySelector('[data-mp-chg] [data-d]'); if (!d) return -1; const j = JSON.parse(d.textContent); const m = j.p.filter(x => (x.m || []).includes('Xiaomi M365')).length; return [j.p.length, m, document.querySelectorAll('[data-volts] button').length, document.querySelectorAll('[data-plugs] button').length].join('/'); });
  }
} finally { await b.close(); }
if (!code) {
  const v = Object.entries(res.counts);
  for (const [l, c] of v) { if (c === -1) res.problems.push(`${l}: no hay buscador de cargadores`); else if (parseInt(c) < MIN) res.problems.push(`${l}: solo ${c.split('/')[0]} cargadores (min ${MIN})`); }
  if (new Set(v.map(x => x[1])).size > 1) res.problems.push('datos distintos por idioma (productos/M365/voltajes/enchufes): ' + JSON.stringify(res.counts));
  const base = res.ids[LANGS[0]] || [];
  for (const l of LANGS) { const ids = res.ids[l] || []; const miss = base.filter(x => !ids.includes(x)).length, extra = ids.filter(x => !base.includes(x)).length; if (miss || extra) res.problems.push(`${l}: conjunto de productos distinto de ${LANGS[0]} (faltan ${miss}, sobran ${extra})`); }
  if (res.problems.length) code = 1;
}
fs.mkdirSync(OUT, { recursive: true });
delete res.ids; fs.writeFileSync(`${OUT}/chg_langs.json`, JSON.stringify(res, null, 1));
console.log(res.error || (res.problems.length ? 'CARGADORES: ' + res.problems.join('\n') : 'CARGADORES OK ' + JSON.stringify(res.counts)));
process.exit(code);

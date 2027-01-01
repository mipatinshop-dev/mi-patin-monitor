// 1.01.2027 audit MP06-05: link blocks («Otros productos del mismo tipo», related collections) must be in the page language.
// Fails when, on a non-ES language, a .mp-lk heading equals the Spanish heading, or an anchor contains Spanish words. Usage: node links_lang_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
const ES_WORDS = /(^|\s)(soporte|patinete|patinetes|cámara|rueda|ruedas|freno|frenos|cargador|piezas|modelos|otros)(\s|$)/i;
export function verdict(lang, blocks, esHeadings) { // blocks: [{h, a:[anchor]}]
  const p = [];
  for (const b of blocks) {
    if (esHeadings.includes(b.h)) p.push(`${lang}: heading still Spanish: ${b.h.slice(0, 50)}`);
    for (const a of b.a) if (ES_WORDS.test(a)) { p.push(`${lang}: Spanish anchor: ${a.slice(0, 50)}`); break; }
  }
  return p;
}
if (process.argv[2] === '--selftest') {
  const bad = verdict('en', [{h: 'Otros productos del mismo tipo', a: ['Soporte móvil EWS004']}], ['Otros productos del mismo tipo']);
  const good = verdict('en', [{h: 'Other products of the same type', a: ['Mobile Holder EWS004']}], ['Otros productos del mismo tipo']);
  const ok = bad.length === 2 && good.length === 0; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es';
const PATHS = ['/products/ews003-phone-holders', '/collections/frenos', '/collections/xiaomi-mi-4-pro-plus'];
const LANGS = ['en', 'pt', 'fr', 'de', 'it', 'nl', 'el', 'hr', 'bg', 'pl', 'cs', 'hu', 'ro', 'sv', 'ru', 'uk'];
const b = await chromium.launch(); const c = await b.newContext({locale: 'es-ES'}); const pg = await c.newPage();
for (let i = 0; i < 2; i++) { await pg.goto(`${H}/?preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'}); await pg.waitForTimeout(1500); }
if (String(await pg.evaluate(() => Shopify.theme.id)) !== String(T)) { console.log('BLIND: preview not applied'); process.exit(2); }
const grab = async (url) => pg.evaluate(async (u) => { const h = await (await fetch(u)).text(); const d = new DOMParser().parseFromString(h, 'text/html'); return [...d.querySelectorAll('nav.mp-lk')].map(n => ({h: n.querySelector('h2')?.textContent.trim() || '', a: [...n.querySelectorAll('a')].map(a => a.textContent.trim())})); }, url);
let problems = 0, n = 0;
for (const path of PATHS) {
  const es = await grab(H + path); const esH = es.map(x => x.h);
  if (!es.length) { console.log(`BLIND ${path}: no link blocks in ES`); problems++; continue; }
  for (const l of LANGS) { await new Promise(r => setTimeout(r, 700)); const bl = await grab(`${H}/${l}${path}`); n++; for (const v of verdict(l + path, bl, esH)) { problems++; console.log('PROBLEMA ' + v); } }
}
await b.close(); console.log(`links_lang: ${problems} problemas (${n} pages)`); process.exit(problems ? 1 : 0);

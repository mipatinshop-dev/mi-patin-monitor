// 28.12 (Alex 16:23): ES-version scooters (handle patinete-...-es-...) are sold only with delivery country ES.
// For delivery countries outside Spain the ES version page has a note + no buy form; the EU version page is normal.
// In Spain it is the other way round (EU version blocked). Usage: node es_only_spain_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
export function verdict(country, kind, r) { // kind: 'es' | 'eu' product page; r: {note:boolean, formHidden:boolean, extras:number}
  const blocked = (country === 'ES') ? kind === 'eu' : kind === 'es';
  if (blocked && !(r.note && r.formHidden)) return `${country} ${kind}: expected note + no buy form, got note=${r.note} formHidden=${r.formHidden}`;
  if (blocked && r.extras > 0) return `${country} ${kind}: blocked version still shows ${r.extras} delivery/kit element(s) (finding 107)`;
  if (!blocked && (r.note || r.formHidden)) return `${country} ${kind}: should be sellable, got note=${r.note} formHidden=${r.formHidden}`;
  return null;
}
if (process.argv[2] === '--selftest') {
  const bad = verdict('DE', 'es', {note: false, formHidden: false}), good = verdict('DE', 'es', {note: true, formHidden: true, extras: 0}), bad3 = verdict('DE', 'es', {note: true, formHidden: true, extras: 2});
  const bad2 = verdict('ES', 'es', {note: true, formHidden: true}), good2 = verdict('FR', 'eu', {note: false, formHidden: false});
  const ok = bad && bad3 && !good && bad2 && !good2; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2]; const H = 'https://tienda.mi-patin.es';
const PAGES = {es: '/products/patinete-niu-kqi-300p-es-bk', eu: '/products/patinete-niu-kqi-300p-eu-bk'};
const COUNTRIES = ['ES', 'DE', 'FR', 'IT', 'PL', 'PT', 'SE', 'GR'];
const b = await chromium.launch(); let problems = 0;
for (const cc of COUNTRIES) {
  const c = await b.newContext({locale: 'es-ES', viewport: {width: 390, height: 800}});
  await c.addCookies([{name: 'localization', value: cc, domain: 'tienda.mi-patin.es', path: '/'}]);
  const p = await c.newPage();
  for (const [kind, path] of Object.entries(PAGES)) {
    for (let i = 0; i < 2; i++) { await p.goto(`${H}${path}?${cc === 'ES' ? '' : 'country=' + cc + '&'}preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(i ? 2500 : 800); }
    const r = await p.evaluate(() => { const f = document.querySelector('product-form-component'); return {note: !!document.querySelector('.mp-euw'), formHidden: !f || getComputedStyle(f).display === 'none', extras: [...document.querySelectorAll('.mp-ship__row:not(.mp-ship__dest):not(.mp-ship__more),.mp-equip,.mp-kit__all')].filter(e => e.offsetParent !== null).length}; });
    const v = verdict(cc, kind, r); if (v) { problems++; console.log('PROBLEMA ' + v); }
  }
  await c.close();
}
await b.close(); console.log(`es_only_spain: ${problems} problemas (${COUNTRIES.length} paises x 2 paginas)`); process.exit(problems ? 1 : 0);

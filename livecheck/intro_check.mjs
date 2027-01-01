// 1.01.2027 contract CONTRATO-METACAMPOS-bh: mp_text.intro under H1 (page 1, no filters), tipos[<slug>].intro on /tipo-<slug>, tipos[<slug>].description as meta description. Usage: node intro_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
export const verdict = (k, r) => {
  const p = [];
  if (k.intro && !r.intro) p.push(`${k.u}: no intro block`);
  if (k.intro && r.intro && r.intro.length < 20) p.push(`${k.u}: intro too short`);
  if (!k.intro && r.intro) p.push(`${k.u}: intro block where none expected`);
  if (k.metaNot && r.meta && r.meta.includes(k.metaNot)) p.push(`${k.u}: meta description is the generic one`);
  if (k.clamp && r.intro && r.clamp !== '3') p.push(`${k.u}: phone clamp ${r.clamp}`);
  return p;
};
if (process.argv[2] === '--selftest') {
  const ok = verdict({u: '/a', intro: true}, {intro: ''}).length === 1 && verdict({u: '/a', intro: false}, {intro: 'x'.repeat(30)}).length === 1
    && verdict({u: '/a', intro: true, metaNot: 'productos compatibles'}, {intro: 'x'.repeat(30), meta: '5 productos compatibles'}).length === 1
    && verdict({u: '/a', intro: true, clamp: true}, {intro: 'x'.repeat(30), clamp: '3'}).length === 0;
  console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es';
const CASES = [
  {p: '/collections/xiaomi-m365', intro: true},
  {p: '/collections/xiaomi-m365/tipo-frenos', intro: true, metaNot: 'productos compatibles'},
  {p: '/collections/xiaomi-m365?page=2', intro: false},
  {p: '/collections/xiaomi-m365/tipo-frenos?page=2', intro: false},
];
const LANGS = [['es', 'ES', ''], ['de', 'DE', '/de'], ['fr', 'FR', '/fr'], ['ru', 'RU', '/ru']];
const b = await chromium.launch(); let n = 0, probs = 0;
for (const [lang, iso, pre] of LANGS) for (const [vn, vp] of [['pc', {width: 1280, height: 900}], ['phone', {width: 390, height: 844}]]) {
  const c = await b.newContext({viewport: vp, locale: lang}); await c.addCookies([{name: 'localization', value: iso, domain: 'tienda.mi-patin.es', path: '/'}]);
  const pg = await c.newPage();
  for (const k of CASES) {
    const u = `${pre}${k.p}`, sep = u.includes('?') ? '&' : '?';
    for (let i = 0; i < 2; i++) await pg.goto(`${H}${u}${sep}preview_theme_id=${T}`, {waitUntil: 'domcontentloaded'});
    const r = await pg.evaluate(() => { const e = document.querySelector('.mp-intro p'); return {intro: e ? e.textContent.trim() : '', clamp: e ? getComputedStyle(e).webkitLineClamp : '', meta: (document.querySelector('meta[name=description]') || {}).content || '', th: String(Shopify.theme.id)}; });
    if (r.th !== String(T)) { console.log('BLIND: preview not applied ' + u); process.exit(2); }
    n++; for (const v of verdict({...k, u: `${lang}/${vn} ${u}`, clamp: vn === 'phone'}, r)) { probs++; console.log('PROBLEMA ' + v); }
    await new Promise(r => setTimeout(r, 1500));
  }
  await c.close();
}
await b.close(); console.log(`intro: ${probs} problemas (${n} pages)`); process.exit(probs ? 1 : 0);

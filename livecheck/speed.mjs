// Speed gate (17.12): Lighthouse mobile, LIVE theme vs COPY (PREVIEW_THEME_ID) on key pages.
// Performance drop > 10 points on the copy = error (re-measured once to rule out noise; best of 2 counts).
// usage: PREVIEW_THEME_ID=<id> node speed.mjs [OUTDIR]   (needs: npm i lighthouse@12; Chrome = Playwright's Chromium)
import { execFileSync } from 'child_process';
import fs from 'fs';
import { chromium } from 'playwright';
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const PV = (process.env.PREVIEW_THEME_ID || '').trim();
const OUT = process.argv[2] || 'livecheck-out';
const PAGES = (process.env.SPEED_PAGES || '/,/collections/frenos,/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi,/collections/cargadores').split(',');
const LH = process.env.LH_BIN || 'node_modules/.bin/lighthouse';
const CHROME = chromium.executablePath();
const proxy = process.env.HTTPS_PROXY || process.env.https_proxy;
const flags = `--headless=new --no-sandbox${proxy ? ' --proxy-server=' + proxy : ''}`;
function run(url) {
  const f = `/tmp/lh-${Date.now()}.json`;
  try {
    execFileSync(LH, [url, '--quiet', '--output=json', '--output-path=' + f, '--only-categories=performance', '--form-factor=mobile',
      '--chrome-path=' + CHROME, '--chrome-flags=' + flags, '--blocked-url-patterns=*preview_bar*', '--blocked-url-patterns=*googletagmanager.com*'],
      { stdio: 'ignore', timeout: 200000 });
    const j = JSON.parse(fs.readFileSync(f, 'utf8')), a = j.audits;
    if (j.runtimeError) return { err: j.runtimeError.code };
    return { perf: Math.round(j.categories.performance.score * 100), LCP: a['largest-contentful-paint'].displayValue,
      CLS: a['cumulative-layout-shift'].displayValue, TBT: a['total-blocking-time'].displayValue, kb: Math.round(a['total-byte-weight'].numericValue / 1024) };
  } catch (e) { return { err: String(e.message || e).slice(0, 120) }; }
}
// 28.12: the id of the published theme is found here when SPEED_CONTROL is not given. gate.sh never set it, so every gate
// since 24.12 still compared «published without preview» with «copy with preview» and reported +600 KB / −12 points.
export const mainId = html => { const m = /Shopify\.theme\s*=\s*\{[^}]*?"id":\s*(\d+)[^}]*?"role":\s*"main"/.exec(html || ''); return m ? m[1] : ''; };
async function findMain() {
  for (let i = 0; i < 3; i++) {
    try { const r = await fetch(BASE + '/', { headers: { 'User-Agent': 'mp-livecheck/1.1' } }); if (r.ok) { const id = mainId(await r.text()); if (id) return id; } } catch {}
    await new Promise(r => setTimeout(r, 15000));
  }
  return '';
}
const SELF = process.argv.includes('--selftest');
let CTL = (process.env.SPEED_CONTROL || '').trim();
if (!SELF && PV && !CTL) CTL = await findMain();
if (CTL && CTL === PV) CTL = '';   // the copy IS the published theme: both sides are the same page, no preview needed on the reference
   // 24.12: id of the LIVE theme; measured through ?preview_theme_id too, so the preview overhead (+~620 KB, LCP +3 s) is on both sides
const u = (p, copy) => BASE + p + (copy || CTL ? (p.includes('?') ? '&' : '?') + 'preview_theme_id=' + (copy ? PV : CTL) : '');
// pure decision, selftest below: errors for one page given reference L and copy C
export const judge = (p, L, C) => { const e = [];
  if (C && !L.err && !C.err && L.perf - C.perf > 10) e.push(`${p}: velocidad móvil ${L.perf} → ${C.perf} en la copia (−${L.perf - C.perf} puntos)`);
  if (C && !C.err && C.kb > L.kb * 1.3 && C.kb - L.kb > 150) e.push(`${p}: peso ${L.kb} KB → ${C.kb} KB en la copia`); return e; };
if (process.argv.includes('--selftest')) {
  const ok = [judge('/', { perf: 75, kb: 2000 }, { perf: 59, kb: 2000 }).length === 1, judge('/', { perf: 60, kb: 2000 }, { perf: 60, kb: 2700 }).length === 1,
    judge('/', { perf: 60, kb: 2700 }, { perf: 58, kb: 2740 }).length === 0,
    mainId('x Shopify.theme = {"name":"MP bc","id":214753149273,"schema_name":"Horizon","theme_store_id":2481,"role":"main"}; y') === '214753149273',
    mainId('Shopify.theme = {"name":"copia","id":214906798425,"schema_name":"Horizon","role":"unpublished"};') === '',
    mainId('<title>Just a moment...</title>') === ''].every(Boolean);
  console.log(ok ? 'selftest ok' : 'selftest FAILED'); process.exit(ok ? 0 : 1); }
const rows = [], errors = [];
for (const p of PAGES) {
  let L = run(u(p, false)), C = PV ? run(u(p, true)) : null;
  if (C && !L.err && !C.err && L.perf - C.perf > 10) {            // noise check: measure both again, keep the best
    const L2 = run(u(p, false)), C2 = run(u(p, true));
    if (!L2.err && L2.perf > L.perf) L = L2; if (!C2.err && C2.perf > C.perf) C = C2;
  }
  rows.push({ p, L, C });
  if (L.err) errors.push(`${p}: Lighthouse falló en el tema publicado (${L.err})`);
  if (C && C.err) errors.push(`${p}: Lighthouse falló en la copia (${C.err})`);
  errors.push(...judge(p, L, C));
}
const f = r => r ? (r.err ? 'ERROR ' + r.err : `${r.perf} pts · LCP ${r.LCP} · CLS ${r.CLS} · TBT ${r.TBT} · ${r.kb} KB`) : '-';
const md = [`## Velocidad Lighthouse móvil${PV ? ' publicado vs copia ' + PV : ''}`, `Referencia: ${CTL ? 'tema publicado ' + CTL + ' medido también con vista previa (comparación justa)' : PV ? 'tema publicado SIN vista previa (no se pudo leer su id: la copia pesa ~600 KB más solo por la barra de vista previa)' : 'tema publicado'}`, `### Errores (${errors.length})`, ...errors.map(e => '- ' + e),
  '### Medidas', ...rows.map(r => `- ${r.p}: publicado ${f(r.L)} | copia ${f(r.C)}`)].join('\n') + '\n';
fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(OUT + '/speed.md', md); console.log(md);
process.exit(errors.length ? 1 : 0);

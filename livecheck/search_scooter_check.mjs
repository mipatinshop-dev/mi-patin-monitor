// 2.01.2027 auditors (pl «hulajnoga hamulec» gives whole scooters instead of brake parts): «generic scooter word + part type» must show PARTS (no whole scooter
// first), «scooter + brand» / «scooter + adjective» must still show scooters. 17 languages, predictive search endpoint of the theme (same rewrite as the page).
// Usage: node search_scooter_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
const isScooter = t => t === true;   // product flagged as scooter by its tag tipo:patinetes
export function verdict(where, kind, handles) {   // kind 'part': no scooter among the first 4; 'scooter': at least one scooter among the first 4
  const top = handles.slice(0, kind === 'scooter' ? 8 : 4), sc = top.filter(isScooter).length;
  if (!top.length) return `${where}: no results`;
  if (kind === 'part' && sc) return `${where}: whole scooters among the first results`;
  if (kind === 'scooter' && !sc) return `${where}: scooter query shows no scooter (${top[0]})`;
  return null;
}
if (process.argv[2] === '--selftest') {
  const bad = verdict('pl', 'part', [true, false]), bad2 = verdict('pl', 'scooter', [false, false]);
  const good = verdict('pl', 'part', [false, false]), good2 = verdict('pl', 'scooter', [true, false]);
  const ok = bad && bad2 && !good && !good2; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es', Q = `?preview_theme_id=${T}`;
const S = {'': 'patinete', en: 'scooter', pt: 'trotinete', fr: 'trottinette', de: 'roller', it: 'monopattino', nl: 'step', el: 'πατίνι', hr: 'romobil', bg: 'тротинетка', pl: 'hulajnoga', cs: 'koloběžka', hu: 'roller', ro: 'trotinetă', sv: 'elsparkcykel', ru: 'самокат', uk: 'самокат'};
const P = {'': ['freno', 'batería'], en: ['brake', 'battery'], pt: ['travão', 'bateria'], fr: ['frein', 'batterie'], de: ['bremse', 'akku'], it: ['freno', 'batteria'], nl: ['rem', 'accu'], el: ['φρένα', 'μπαταρία'], hr: ['kočnice', 'baterija'], bg: ['спирачка', 'батерия'], pl: ['hamulec', 'bateria'], cs: ['brzda', 'baterie'], hu: ['fék', 'akkumulátor'], ro: ['frână', 'baterie'], sv: ['broms', 'batteri'], ru: ['тормоз', 'батарея'], uk: ['гальма', 'акумулятор']};
const BR = ['niu'];
const b = await chromium.launch(); let problems = 0, n = 0;
for (const l of (process.env.LANGS ? process.env.LANGS.split(",").map(x => x === "es" ? "" : x) : Object.keys(S))) {
  const c = await b.newContext({locale: 'es-ES'}); const p = await c.newPage();
  for (let i = 0; i < 2; i++) { await p.goto(`${H}/${Q}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1000); }
  const t = await p.evaluate(() => String(Shopify.theme.id));
  if (t !== String(T)) { console.log(`BLIND ${l || 'es'}: preview not applied (${t})`); problems++; await c.close(); continue; }
  const run = async (q, kind) => {
    const pre = l ? "/" + l : "";
    await p.goto(`${H}${pre}/search?q=${encodeURIComponent(q)}&type=product${Q.replace('?', '&')}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1500); await p.waitForLoadState('load').catch(() => {}); await p.waitForSelector('.product-grid__item', {timeout: 8000}).catch(() => {}); n++;
    const hs = await p.evaluate(() => [...document.querySelectorAll('.product-grid__item a[href*="/products/"], product-card a[href*="/products/"]')].map(a => (a.getAttribute('href').split('/products/')[1] || '').split('?')[0]).filter((x, i, a) => x && a.indexOf(x) === i));
    const flags = []; for (const h of hs.slice(0, kind === 'scooter' ? 8 : 4)) flags.push(await p.evaluate(async (u) => { try { const r = await fetch(u); const j = await r.json(); return (j.tags || []).includes("tipo:patinetes"); } catch { return false; } }, `${pre}/products/${h}.js`));
    const v = verdict(`${l || "es"} «${q}»`, kind, flags); if (v) { problems++; console.log("PROBLEMA " + v); }
    await new Promise(r => setTimeout(r, 1500));
  };
  for (const w of P[l]) await run(`${S[l]} ${w}`, 'part');
  for (const br of BR) await run(`${S[l]} ${br}`, 'scooter');
  await c.close();
}
await b.close(); console.log(`search_scooter: ${problems} problemas (${n} queries)`); process.exit(problems ? 1 : 0);

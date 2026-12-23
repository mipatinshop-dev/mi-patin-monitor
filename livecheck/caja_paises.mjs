// caja_paises.mjs — lo que el comprador ve en la CAJA real por país: subtotal, método y precio de envío, total y botón de pago,
// comparado con el carrito (Storefront API) y con la tabla de envío (envio_paises.py --tabla). No paga ni envía nada.
//   carrito con dirección (cartCreate sin token) -> checkoutUrl -> texto de la caja en un navegador.
// Reglas: subtotal de la caja = subtotal del carrito; un solo método con el precio de la tabla (gratis desde el umbral);
//   total = subtotal + envío = botón «Pagar ahora»; se ofrece pago con tarjeta; por debajo del mínimo (MT, CY, TR) no hay método.
// uso: [DESTINOS=ES,FR] [CASOS=normal,gratis,minimo] [VIEW=1280|390] [TANDA=4] [PAUSA=720] node caja_paises.mjs [OUTDIR]
//      CAJA_SELFTEST=1 node caja_paises.mjs    (sin red: muestras malas fallan, buenas pasan)
// Cloudflare cierra tras ~5 cajas seguidas: TANDA cajas, luego PAUSA segundos. Código: 0 bien, 1 problemas, 2 a ciegas.
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const SHOP = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, ''), API = `${SHOP}/api/2025-10/graphql.json`;
const OUT = process.argv[2] || 'livecheck-out';
const VIEW = parseInt(process.env.VIEW || '1280', 10);
const TANDA = parseInt(process.env.TANDA || '4', 10), PAUSA = parseInt(process.env.PAUSA || '720', 10);
const CASOS = (process.env.CASOS || 'normal').split(',');
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const num = (s) => { if (s == null) return null; if (/gratis|free/i.test(s)) return 0; const m = String(s).replace(/[\u00a0\u202f\s]/g, '').match(/(\d{1,3}(?:\.\d{3})*|\d+),(\d\d)/); return m ? parseFloat(m[1].replace(/\./g, '') + '.' + m[2]) : null; };
const eur = (n) => n == null ? '—' : n.toFixed(2).replace('.', ',') + ' €';

// texto de la caja (innerText) -> lo que se ve
export function leer(text) {
  const L = text.split('\n').map(s => s.trim()).filter(Boolean);
  const after = (label, from = 0) => { const i = L.findIndex((x, k) => k >= from && (x === label || x.startsWith(label + ' · '))); return i < 0 ? [null, -1] : [L.slice(i + 1, i + 4), i]; };
  const iRes = L.findIndex(x => /^Resumen de costos$/i.test(x));
  const [sub] = after('Subtotal', Math.max(iRes, 0)), [env] = after('Envío', Math.max(iRes, 0)), [tot] = after('Total', Math.max(iRes, 0));
  const first = (a) => a ? a.map(num).find(v => v !== null) ?? null : null;
  const iM = L.findIndex(x => /^Métodos? de envío$/i.test(x)), iP = L.findIndex((x, k) => k > iM && x === 'Pago');
  const zona = iM >= 0 ? L.slice(iM + 1, iP > iM ? iP : iM + 12) : [];
  const metodos = [];
  zona.forEach((x, k) => { if (/ · /.test(x)) { const p = zona.slice(k + 1, k + 4).find(y => num(y) !== null && !/ · /.test(y)); metodos.push([x, p === undefined ? null : num(p)]); } });
  const iB = L.findIndex(x => /^Pagar ahora$/i.test(x));
  return { subtotal: first(sub), envio: first(env), total: first(tot), metodos, boton: iB >= 0 ? num(L[iB + 1]) : null,
    tarjeta: /Tarjeta de crédito|Número de tarjeta/i.test(text), sinMetodo: /no hay métodos de envío|no se puede enviar|no realizamos envíos|Ingresa tu dirección de envío para ver|no está disponible para/i.test(zona.join(' ')) };
}
// esperado según la tabla: null = sin método
export function esperado(dest, subtotal, recargo) {
  if (dest[3] == null || subtotal < dest[5]) return null;
  if (subtotal >= dest[4]) return 0;
  return Math.round((dest[3] + (subtotal < recargo[0] ? recargo[1] : 0)) * 100) / 100;
}
export function juzgar(o, recargo) {
  const P = [], t = `[${o.key} ${o.caso} ${o.view}]`, add = (s) => P.push(`${t} ${s}`), eq = (a, b) => a != null && b != null && Math.abs(a - b) < 0.011;
  const exp = esperado(o.dest, o.cart.subtotal, recargo), v = o.caja;
  if (!eq(v.subtotal, o.cart.subtotal)) add(`subtotal en la caja ${eur(v.subtotal)}, en el carrito ${eur(o.cart.subtotal)}`);
  if (exp === null) {
    if (v.metodos.some(m => m[1] !== null)) add(`pedido de ${eur(o.cart.subtotal)} por debajo del mínimo de ${o.dest[5]} € y la caja ofrece envío: ${v.metodos.map(m => m[0] + ' ' + eur(m[1])).join('; ')}`);
    return P;
  }
  if (!v.metodos.length) { add(`la caja no muestra ningún método de envío (esperado ${eur(exp)})`); return P; }
  if (v.metodos.length !== 1) add(`${v.metodos.length} métodos de envío en la caja: ${v.metodos.map(m => m[0] + ' ' + eur(m[1])).join('; ')}`);
  if (!eq(v.metodos[0][1], exp)) add(`método «${v.metodos[0][0]}» a ${eur(v.metodos[0][1])}, la tabla dice ${eur(exp)}`);
  if (!eq(v.envio, exp)) add(`línea «Envío» del resumen ${eur(v.envio)}, la tabla dice ${eur(exp)}`);
  if (o.cart.envio != null && !eq(o.cart.envio, exp)) add(`el carrito (API) calcula el envío en ${eur(o.cart.envio)}, la tabla dice ${eur(exp)}`);
  if (v.subtotal != null && v.envio != null && !eq(v.total, v.subtotal + v.envio)) add(`total ${eur(v.total)} ≠ subtotal ${eur(v.subtotal)} + envío ${eur(v.envio)}`);
  if (v.boton != null && !eq(v.boton, v.total)) add(`el botón «Pagar ahora» dice ${eur(v.boton)} y el total ${eur(v.total)}`);
  if (!v.tarjeta) add('la caja no ofrece pago con tarjeta');
  return P;
}
if (process.env.CAJA_SELFTEST) {
  const R = [6.05, 2.12], ES = ['28001', 'Madrid', 'M', 3.95, 100, 0], MT = ['VLT', 'Valletta', '', 19.95, 600, 150];
  const txt = (sub, met, env, tot, btn) => `Métodos de envío\nSelecciona un método de envío\n${met}\nPago\nTarjeta de crédito\nPagar ahora\n${btn}\nResumen del pedido\nCantidad\n1\nRueda\n1\n${sub}\nResumen de costos\nArtículo\nValor\nSubtotal\n${sub}\nEnvío\n${env}\nTotal\nEUR\n${tot}\n`;
  const ok = leer(txt('29,95 €', 'Envío estándar · 24 h laborables\njue, 24 dic\n3,95 €', '3,95 €', '33,90 €', '33,90 €'));
  let bad = 0; const chk = (name, c) => { if (!c) { bad++; console.log('FALLO', name); } };
  chk('leer', ok.subtotal === 29.95 && ok.envio === 3.95 && ok.total === 33.9 && ok.boton === 33.9 && ok.metodos.length === 1 && ok.metodos[0][1] === 3.95 && ok.tarjeta);
  chk('subtotal con varios artículos', leer(txt('313,90 €', 'Envío estándar · 3–6 días\n49,95 €', '49,95 €', '363,85 €', '363,85 €').replace('Valor\nSubtotal\n', 'Valor\nSubtotal · 2 artículos\n')).subtotal === 313.9);
  const gratis = leer(txt('1.129,95 €', 'Envío estándar · 24 h laborables\njue, 24 dic\nGratis', 'Gratis', '1.129,95 €', '1.129,95 €'));
  chk('leer gratis', gratis.subtotal === 1129.95 && gratis.envio === 0 && gratis.metodos[0][1] === 0);
  const o = (dest, sub, caja, envio) => ({ key: 'ES', caso: 'normal', view: 1280, dest, cart: { subtotal: sub, envio }, caja });
  const T = [
    [o(ES, 29.95, ok, 3.95), 0], [o(ES, 1129.95, gratis, 0), 0],
    [o(ES, 39.95, ok, 3.95), 1],                                                             // subtotal distinto
    [o(ES, 29.95, leer(txt('29,95 €', 'Envío estándar · 24 h\n4,95 €', '4,95 €', '34,90 €', '34,90 €')), 3.95), 1],   // precio de otro país
    [o(ES, 129.95, leer(txt('129,95 €', 'Envío estándar · 24 h\n3,95 €', '3,95 €', '133,90 €', '133,90 €')), 3.95), 1], // gratis no aplicado
    [o(ES, 29.95, leer(txt('29,95 €', 'Envío estándar · 24 h\n3,95 €', '3,95 €', '39,90 €', '39,90 €')), 3.95), 1],   // total mal sumado
    [o(ES, 29.95, leer(txt('29,95 €', 'Envío estándar · 24 h\n3,95 €', '3,95 €', '33,90 €', '30,00 €')), 3.95), 1],   // botón distinto
    [o(ES, 29.95, leer(txt('29,95 €', 'A · 24 h\n3,95 €\nB · 48 h\n9,00 €', '3,95 €', '33,90 €', '33,90 €')), 3.95), 1], // dos métodos
    [o(ES, 29.95, leer(txt('29,95 €', 'Ingresa tu dirección de envío para ver los métodos disponibles.', '—', '29,95 €', '29,95 €')), 3.95), 1], // sin método
    [o(ES, 29.95, { ...ok, tarjeta: false }, 3.95), 1],
    [o(ES, 29.95, ok, 9.95), 1],                                                             // el carrito calcula otro envío
    [o(MT, 99, leer(txt('99,00 €', 'No hay métodos de envío disponibles', '—', '99,00 €', '99,00 €')), null), 0],
    [o(MT, 99, leer(txt('99,00 €', 'Envío estándar · 2–4 días\n19,95 €', '19,95 €', '118,95 €', '118,95 €')), 19.95), 1], // mínimo no aplicado
    [o(MT, 199, leer(txt('199,00 €', 'Envío estándar · 2–4 días\n19,95 €', '19,95 €', '218,95 €', '218,95 €')), 19.95), 0],
    [o(ES, 4.95, leer(txt('4,95 €', 'Envío estándar (pedido pequeño) · 24 h\n6,07 €', '6,07 €', '11,02 €', '11,02 €')), 6.07), 0],
    [o(ES, 4.95, leer(txt('4,95 €', 'Envío estándar · 24 h\n3,95 €', '3,95 €', '8,90 €', '8,90 €')), 3.95), 1],        // falta el recargo
  ];
  for (const [x, want] of T) { const got = juzgar(x, R).length; if ((got > 0) !== (want > 0)) { bad++; console.log('FALLO', x.cart.subtotal, JSON.stringify(x.caja).slice(0, 160), '→', juzgar(x, R)); } }
  console.log(`caja selftest: ${T.length + 2} casos, ${bad} fallos`); process.exit(bad ? 1 : 0);
}

const { recargo, destinos } = JSON.parse(execFileSync('python3', [path.join(HERE, 'envio_paises.py'), '--tabla'], { encoding: 'utf8' }));
const ONLY = (process.env.DESTINOS || '').split(',').filter(Boolean);
async function sf(query, variables) {
  for (let i = 0; i < 3; i++) {
    try { const r = await fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json', 'User-Agent': 'mp-livecheck/1.1' }, body: JSON.stringify({ query, variables }) }); const d = await r.json(); await sleep(1200); if (d.data) return d; } catch (e) {}
    await sleep(15000);
  }
  return {};
}
// productos en stock (recambios) para componer carritos por importe
const pool = [];
for (const q of ['variants.price:>120 variants.price:<260', 'variants.price:>25 variants.price:<60', 'variants.price:>7 variants.price:<15', 'variants.price:<5']) {
  const d = await sf('query($q:String!){products(first:25,query:$q){nodes{title variants(first:1){nodes{id availableForSale price{amount}}}}}}', { q: `available_for_sale:true ${q} -tag:"tipo:bicicletas" -tag:"tipo:patinetes"` });
  for (const n of d.data?.products?.nodes || []) { const v = n.variants.nodes[0]; if (v.availableForSale) pool.push([v.id, parseFloat(v.price.amount)]); }
}
if (pool.length < 8) { console.log('SCRIPT CIEGO: la Storefront API no dio productos'); process.exit(2); }
function componer(lo, hi) { const lines = []; let tot = 0; for (const [id, p] of [...pool].sort((a, b) => b[1] - a[1])) { const n = Math.min(Math.floor((hi - 0.01 - tot) / p), 2); if (n > 0) { lines.push({ merchandiseId: id, quantity: n }); tot = Math.round((tot + n * p) * 100) / 100; } if (tot >= lo) return lines; } return lo <= tot && tot < hi ? lines : null; }
const plan = [];
for (const [key, dest] of Object.entries(destinos)) {
  if (ONLY.length && !ONLY.includes(key)) continue;
  if (dest[3] == null) continue;                       // cerrados: la API ni admite el artículo (envio_paises.py lo comprueba)
  const g = dest[4], mn = dest[5];
  if (CASOS.includes('normal')) plan.push([key, 'normal', Math.max(mn, 25), Math.max(mn, 25) + 45]);
  if (CASOS.includes('gratis')) plan.push([key, 'gratis', g, g + 60]);
  if (CASOS.includes('pequeno')) plan.push([key, 'pequeño', 0.5, recargo[0]]);
  if (CASOS.includes('minimo') && mn) plan.push([key, 'bajo mínimo', mn - 30, mn]);
}
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const browser = await chromium.launch();
const issues = [], notes = [], rows = []; let ok = 0, ciego = 0, n = 0, pagos = null;
fs.mkdirSync(OUT, { recursive: true });
const M = `mutation($l:[CartLineInput!]!,$b:CartBuyerIdentityInput,$d:[CartSelectableAddressInput!],$c:CountryCode) @inContext(language: ES, country: $c){cartCreate(input:{lines:$l,buyerIdentity:$b,delivery:{addresses:$d}}){cart{checkoutUrl cost{subtotalAmount{amount} totalAmount{amount}} deliveryGroups(first:5){nodes{deliveryOptions{title estimatedCost{amount}}}}} userErrors{message}}}`;
async function caja(url) {
  const page = await browser.newPage({ locale: 'es-ES', viewport: { width: VIEW, height: VIEW < 700 ? 844 : 900 }, isMobile: VIEW < 700, hasTouch: VIEW < 700 });
  let text = '', over = 0;
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    for (let i = 0; i < 14; i++) { await sleep(3000); text = await page.evaluate(() => document.body.innerText).catch(() => ''); if (/Resumen de costos/i.test(text) && (/ · /.test(text) || i >= 9)) break; }
    if (VIEW < 700) { await page.locator('button[aria-controls*="disclosure"], button:has-text("Resumen del pedido")').first().click({ timeout: 2500 }).catch(() => {}); await sleep(1200); text = await page.evaluate(() => document.body.innerText).catch(() => text); }
    over = await page.evaluate(() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)).catch(() => 0);
    // formas de pago que la caja ofrece de verdad (informativo: radios de «Pago», marcas de tarjeta, botones exprés)
    pagos = await page.evaluate(() => {
      const t = e => (e.getAttribute('alt') || e.getAttribute('aria-label') || e.getAttribute('title') || e.textContent || '').trim().replace(/\s+/g, ' ');
      const radios = [...document.querySelectorAll('input[type=radio]')].filter(r => /payment|basic|pago/i.test(r.name + r.id)).map(r => { const l = r.id && document.querySelector(`label[for="${CSS.escape(r.id)}"]`); return { m: l ? l.innerText.trim().split('\n')[0] : r.value, img: l ? [...l.querySelectorAll('img')].map(t).filter(Boolean) : [] }; });
      const marcas = [...new Set([...document.querySelectorAll('img')].map(t).filter(x => /visa|master|maestro|amex|american|bizum|bancontact|ideal|klarna|paypal|apple|google|shop pay|mb ?way|multibanco|union|discover|diners|jcb|satispay|eps|przelewy|blik/i.test(x)))];
      const expres = [...document.querySelectorAll('[data-testid*="express" i] iframe, [id*="express" i] iframe, [aria-label*="expr" i] iframe, [data-testid*="express" i] button, [aria-label*="expr" i] button, [aria-label*="expr" i] a')].map(e => e.getAttribute('title') || e.getAttribute('aria-label') || e.getAttribute('name') || e.id || e.tagName).filter(Boolean);
      return { radios, marcas, expres };
    }).catch(e => ({ error: String(e).slice(0, 80) }));
    await page.screenshot({ path: `${OUT}/caja-${n}.png`, fullPage: true }).catch(() => {});
  } catch (e) { text = ''; }
  await page.close();
  return [text, over];
}
for (const [key, caso, lo, hi] of plan) {
  const dest = destinos[key], cc = key.split('-')[0], lines = componer(lo, hi);
  if (!lines) { notes.push(`${key} ${caso}: no se pudo componer un carrito de ${lo}–${hi} €`); continue; }
  const addr = { countryCode: cc, firstName: 'Prueba', lastName: 'Livecheck', address1: 'Calle Mayor 1', city: dest[1], zip: dest[0], ...(dest[2] ? { provinceCode: dest[2] } : {}) };
  const r = await sf(M, { l: lines, c: cc, b: { countryCode: cc, email: 'monitor@example.com' }, d: [{ address: { deliveryAddress: addr }, selected: true, oneTimeUse: true }] });
  const c = r.data?.cartCreate?.cart;
  if (!c) { notes.push(`NO VERIFICADO ${key} ${caso}: la API no creó el carrito`); ciego++; continue; }
  const opts = c.deliveryGroups.nodes.flatMap(g => g.deliveryOptions);
  const cart = { subtotal: parseFloat(c.cost.subtotalAmount.amount), envio: opts.length ? parseFloat(opts[0].estimatedCost.amount) : null };
  if (n && n % TANDA === 0) { console.log(`  pausa ${PAUSA} s (Cloudflare)`); await sleep(PAUSA * 1000); }
  n++;
  let [text, over] = await caja(c.checkoutUrl);
  if (!/Resumen de costos/i.test(text)) { console.log(`  ${key}: la caja no cargó, espera 600 s y repite`); await sleep(600000); [text, over] = await caja(c.checkoutUrl); }
  if (!/Resumen de costos/i.test(text)) { notes.push(`NO VERIFICADO ${key} ${caso}: la caja no cargó (reto de Cloudflare)`); ciego++; continue; }
  const o = { key, caso, view: VIEW, dest, cart, caja: leer(text), over, pagos };
  const P = juzgar(o, recargo);
  if (over > 2) P.push(`[${key} ${caso} ${VIEW}] la caja se sale ${over} px a lo ancho`);
  issues.push(...P); ok++; rows.push(o);
  fs.appendFileSync(`${OUT}/caja_paises.jsonl`, JSON.stringify({ ...o, shot: `caja-${n}.png` }) + '\n');
  console.log(`${P.length ? 'BAD' : 'OK '} ${key} ${caso}: subtotal ${eur(o.caja.subtotal)} · ${o.caja.metodos.map(m => m[0] + ' ' + eur(m[1])).join('; ') || 'sin método'} · total ${eur(o.caja.total)}`);
  await sleep(4000);
}
await browser.close();
const rep = `# Caja por país ${new Date().toISOString().slice(0, 16)} UTC — ${ok} cajas, ${VIEW} px\n## Problemas (${issues.length})\n${issues.map(i => '- ' + i).join('\n')}\n## Notas\n${notes.map(i => '- ' + i).join('\n')}\n`;
fs.writeFileSync(`${OUT}/caja_paises.md`, rep); console.log(rep);
if (!ok || ciego > ok) { console.log('SCRIPT CIEGO: la caja no cargó'); process.exit(2); }
process.exit(issues.length ? 1 : 0);

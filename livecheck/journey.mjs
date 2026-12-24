// Buyer journey check (free, read-only: never pays, empties the cart at the end). Moved here from tester/ 17.12 for the gate.
// PREVIEW_THEME_ID=<id>: shop pages are opened on the theme COPY (checkout is Shopify's own, same for all themes).
// Also (17.12): forms without sending anything (search submit, contact / newsletter / «Avísame» fields and buttons).
// usage: [PREVIEW_THEME_ID=<id>] node journey.mjs [OUTDIR]  — at most 4 checkouts per run (Cloudflare: <=5 at a time).
// What the other scripts do not test: add to cart -> cart -> checkout really works in several languages,
// the checkout offers exactly the allowed countries and the expected shipping price, closed regions get no
// shipping method, Spain cannot buy the EU version of a scooter, minimum-order countries are told the minimum.
//   node tester/journey.mjs            (needs playwright + chromium; hosts cdn.shopify.com and shop.app reachable)
// Keeps <= 1 page load per second and waits 12 s between checkouts (Cloudflare blocks bursts for ~5 min).
import { chromium, devices } from 'playwright';
import fs from 'fs';
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const PRODUCT = process.env.PRODUCT || 'cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi';
const LOCALES = (process.env.LOCALES || 'es,en,de,fr,ru,ar').split(',');
// the 24 countries open for shipping (rule T11; update together with the Shopify markets)
const COUNTRIES = 'AT BE BG CH CY CZ DE EE ES FI FR GR HR HU IE IT LT LU LV MA MK MT NL PL PT RO RS SE SK TR'.split(' ');
// [country, zip, city, province text or '', expected text in shipping methods ('' = no method must be offered)]
const ADDRESSES = [['ES', '28001', 'Madrid', 'Madrid', '3,95'], ['ES', '35001', 'Las Palmas', 'Las Palmas', ''],
  ['FR', '75001', 'Paris', '', '4,95'], ['CH', '8001', 'Zurich', '', '9,95']];
const EU_SCOOTER = process.env.EU_SCOOTER || 'patinete-niu-kqi-100p-eu-gy';
const MIN_ORDER = { MT: '150', CY: '300', TR: '150' };
const issues = [], notes = [];
const PV = (process.env.PREVIEW_THEME_ID || '').trim();
const OUT = process.argv[2] || 'livecheck-out';
const pv = (path) => PV ? path + (path.includes('?') ? '&' : '?') + 'preview_theme_id=' + PV : path;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
// R30 (auditoría lógica 2): la caja dice «24 h» y debajo muestra una fecha de entrega. Si la fecha queda a más de
// 2 días hábiles de hoy, la promesa «24 h» y la fecha se contradicen. Función pura: JOURNEY_SELFTEST=1 node journey.mjs la prueba sin red.
const MESES = { ene: 0, feb: 1, mar: 2, abr: 3, may: 4, jun: 5, jul: 6, ago: 7, sep: 8, oct: 9, nov: 10, dic: 11 };
// hoy según Madrid (de noche la fecha UTC va un día por detrás)
const hoyMadrid = (now) => { const [y, m, d] = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Madrid', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now).split('-').map(Number); return Date.UTC(y, m - 1, d); };
export function promesaIssue(ship, now) {
  ship = ship.split(/Pago\b/)[0];                            // solo los métodos de envío, no el bloque de pago
  if (!/(?<![\d.,\-–])24\s?h(?:oras|rs?|s)?\b(?!\s?[-–])/i.test(ship) || /abiert[oa]\s+24\s?h/i.test(ship)) return '';
  const rx = /(?<![\d\/])(\d{1,2})\s*(?:de\s+|-)?(ene(?:ro)?|feb(?:rero)?|mar(?:zo)?|abr(?:il)?|may(?:o)?|jun(?:io)?|jul(?:io)?|ago(?:sto)?|sep(?:t|tiembre)?|oct(?:ubre)?|nov(?:iembre)?|dic(?:iembre)?)\.?(?![a-záéíóúñ])/gi;
  let m, worst = 0, txt = '';
  while ((m = rx.exec(ship))) {
    const t0 = hoyMadrid(now);
    const d = new Date(Date.UTC(new Date(t0).getUTCFullYear(), MESES[m[2].toLowerCase().slice(0, 3)], parseInt(m[1], 10)));
    if (d.getTime() < t0 - 180 * 864e5) d.setUTCFullYear(d.getUTCFullYear() + 1);   // «3 ene» visto en diciembre
    let bd = 0;
    for (let t = t0 + 864e5; t <= d.getTime(); t += 864e5) { const wd = new Date(t).getUTCDay(); if (wd !== 0 && wd !== 6) bd++; }
    if (bd > worst) { worst = bd; txt = m[0]; }
  }
  return worst > 2 ? `la caja promete «24 h» pero la fecha de entrega es «${txt}» (${worst} días hábiles)` : '';
}
if (process.env.JOURNEY_SELFTEST) {
  const thu = new Date(Date.UTC(2026, 11, 17, 15, 0)), fri = new Date(Date.UTC(2026, 11, 18, 15, 0)), dec30 = new Date(Date.UTC(2026, 11, 30, 10, 0));
  const T = [
    ['Envío estándar · 24 h mar, 22 dic 3,95 €', thu, true], ['Envío estándar · 24 h vie, 18 dic 3,95 €', thu, false],
    ['Envío estándar · 24 h lun, 21 dic 3,95 €', thu, false], ['Envío estándar 3,95 € mar, 22 dic', thu, false],
    ['Envío 24 horas · 23 de diciembre – 28 de diciembre Gratis', fri, true], ['Envío estándar · 24 h lun, 21 dic Gratis', fri, false],
    ['Envío estándar · 24 h 8 ene 3,95 €', dec30, true], ['Envío estándar · 24 h 31 dic 3,95 €', dec30, false],
    ['Envío 4,24 h 22 dic', thu, false], ['Envío estándar · 24 h 3,95 €', thu, false],
    ['Envío estándar · 24 h vie, 18 dic 3,95 € Pago Cargo previsto el 28 dic', thu, false], ['Envío · 24 h 18 martes 1 mayorista', thu, false],
    ['Envío estándar · 24 h 22 de diciembre 3,95 €', thu, true], ['Recogida (abierto 24 h) mié, 23 dic', thu, false], ['Envío 24-48 h mar, 22 dic', thu, false],
  ];
  let bad = 0;
  for (const [s, now, want] of T) { const got = !!promesaIssue(s, now); if (got !== want) { bad++; console.log('FALLO', s, '→', got); } }
  console.log(`promesaIssue: ${T.length} casos, ${bad} fallos`); process.exit(bad ? 1 : 0);
}
const browser = await chromium.launch();
async function ctx(locale = 'es-ES') {
  const c = await browser.newContext({ ...devices['iPhone 13'], deviceScaleFactor: 1, locale });
  const p = await c.newPage(); return [c, p];
}
async function go(p, path) {
  await sleep(1200);
  // one more try after a pause when the page does not answer in time: a slow answer is not a defect of the theme (21.12)
  let r;
  try { r = await p.goto(BASE + pv(path), { waitUntil: 'domcontentloaded', timeout: 60000 }); }
  catch (e) { if (!/Timeout/.test(String(e))) throw e; await sleep(20000); r = await p.goto(BASE + pv(path), { waitUntil: 'domcontentloaded', timeout: 60000 }); }
  await p.waitForTimeout(2500);
  return r;
}
const cartCount = (p) => p.evaluate(async () => (await (await fetch('/cart.js')).json()).item_count);
const setCountry = (p, cc) => p.evaluate(async (cc) => { await fetch('/localization', { method: 'POST', body: new URLSearchParams({ form_type: 'localization', utf8: '✓', _method: 'put', country_code: cc, language_code: 'es', return_to: '/' }) }); }, cc);

// 1. product -> cart in every language
for (const loc of LOCALES) {
  const pre = loc === 'es' ? '' : '/' + loc;
  const [c, p] = await ctx(loc);
  try {
    const r = await go(p, `${pre}/products/${PRODUCT}`);
    if (r.status() !== 200) { issues.push(`[${loc}] ficha HTTP ${r.status()}`); continue; }
    if (!p.url().includes(pre + '/products/')) issues.push(`[${loc}] la ficha redirige a ${p.url()}`);
    await p.locator('#shopify-pc__banner button').last().click({timeout:3000}).catch(()=>{});  // cookie banner covers the buy button on phones
    const add = p.locator('button[name=add]').first();
    if (!(await add.isVisible())) { issues.push(`[${loc}] botón de compra no visible`); continue; }
    await add.click(); await p.waitForTimeout(3000);
    if (await cartCount(p) !== 1) issues.push(`[${loc}] el producto no entra en el carrito`);
    await go(p, `${pre}/cart`);
    const pay = p.locator('button[name=checkout], a[href*="/checkout"], .cart__ctas button').first();
    if (!(await pay.count()) || !(await pay.isVisible())) issues.push(`[${loc}] carrito sin botón de pago visible`);
    const html = await p.content();
    if (/translation missing|Liquid error/i.test(html)) issues.push(`[${loc}] carrito: translation missing / Liquid error`);
  } catch (e) { issues.push(`[${loc}] ${String(e).slice(0, 120)}`); }
  await c.close();
}

// 2. checkout: countries + shipping methods
for (const [cc, zip, city, prov, expect] of ADDRESSES) {
  const [c, p] = await ctx();
  try {
    await go(p, '/');
    await setCountry(p, cc);
    const pid = await p.evaluate(async (h) => (await (await fetch(`/products/${h}.js`)).json()).variants[0].id, PRODUCT);
    await p.evaluate(async (id) => { await fetch('/cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, quantity: 1 }) }); }, pid);
    await sleep(12000);
    await p.goto(BASE + '/checkout', { waitUntil: 'domcontentloaded', timeout: 60000 }); await p.waitForTimeout(6000);
    const sel = p.locator('select[name=countryCode]').first();
    if (!(await sel.count())) { notes.push(`NO VERIFICADO checkout ${cc} ${city}: la página de pago no cargó (reto de Cloudflare); repetir más tarde`); await c.close(); continue; }
    const opts = (await sel.locator('option').evaluateAll(o => o.map(x => x.value))).filter(Boolean).sort();
    const extra = opts.filter(o => !COUNTRIES.includes(o)), missing = COUNTRIES.filter(o => !opts.includes(o));
    if (extra.length) issues.push(`[checkout] países NO permitidos se pueden elegir: ${extra.join(' ')}`);
    if (missing.length) issues.push(`[checkout] faltan países: ${missing.join(' ')}`);
    await p.locator('input[name=email], #email').first().fill('prueba.livecheck@example.com');
    await sel.selectOption(cc); await p.waitForTimeout(2500);
    const fill = async (n, v) => { const l = p.locator(`input[name=${n}]`).first(); if (await l.count()) await l.fill(v); };
    await fill('firstName', 'Prueba'); await fill('lastName', 'Livecheck'); await fill('address1', 'Calle Mayor 1'); await p.keyboard.press('Escape');
    await fill('postalCode', zip); await fill('city', city);
    if (prov) { const z = p.locator('select[name=zone]').first(); if (await z.count()) { const zo = await z.locator('option').evaluateAll(o => o.map(x => [x.value, x.textContent])); const m = zo.find(o => o[1].includes(prov)); if (m) await z.selectOption(m[0]); } }
    await fill('phone', '600000000'); await p.keyboard.press('Tab'); await p.waitForTimeout(7000);
    const body = (await p.locator('body').innerText()).replace(/\s+/g, ' ');
    const m = body.match(/M[ée]todos? de env[ií]o(.{0,220})/i); const ship = m ? m[1] : '';
    const offered = /\d,\d\d\s*€|Gratis/i.test(ship.split(/Pago\b/)[0]);
    if (expect && !ship.includes(expect)) issues.push(`[checkout ${cc} ${city}] envío esperado ${expect} €, se ve: «${ship.slice(0, 90)}»`);
    if (!expect && offered) issues.push(`[checkout ${cc} ${city}] destino cerrado pero se ofrece envío: «${ship.slice(0, 90)}»`);
    const pi = offered ? promesaIssue(ship, new Date()) : ''; if (pi) issues.push(`[checkout ${cc} ${city}] ${pi}: «${ship.slice(0, 90)}»`);
    notes.push(`checkout ${cc} ${city}: ${ship.slice(0, 80)}`);
    await p.goto(BASE + '/cart/clear', { waitUntil: 'domcontentloaded' });
  } catch (e) { issues.push(`[checkout ${cc}] ${String(e).slice(0, 120)}`); }
  await c.close();
}

// 3. Spain: EU version of a scooter cannot be bought, and is not offered in lists or cart recommendations
{
  const [c, p] = await ctx();
  try {
    await go(p, '/'); await setCountry(p, 'ES');
    const r = await go(p, `/products/${EU_SCOOTER}`);
    if (r.status() === 200) {
      if (await p.locator('button[name=add]').first().isVisible().catch(() => false)) issues.push('[ES] la versión EU del patinete se puede añadir al carrito');
      const pid = await p.evaluate(async (h) => (await (await fetch(`/products/${h}.js`)).json()).variants[0].id, EU_SCOOTER);
      await p.evaluate(async (id) => { await fetch('/cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, quantity: 1 }) }); }, pid);
      await go(p, '/cart');
      const shown = await p.locator('a[href*="/products/patinete-"][href*="-eu-"]').evaluateAll(a => a.filter(x => x.offsetParent && !x.closest('.cart-items, cart-items-component, table')).map(x => x.getAttribute('href')));
      if (shown.length) issues.push(`[ES] el carrito recomienda patinetes versión EU: ${[...new Set(shown)].slice(0, 3).join(', ')}`);
      const pay = p.locator('button[name=checkout]').first();
      if (await pay.isVisible().catch(() => false)) issues.push('[ES] carrito con patinete EU: botón de pago visible');
      await p.goto(BASE + '/cart/clear', { waitUntil: 'domcontentloaded' });
      await go(p, '/collections/patinetes-electricos');
      const eu = await p.locator('.product-card a[href*="-eu-"]').evaluateAll(a => a.filter(x => x.offsetParent).length);
      if (eu) issues.push(`[ES] la colección de patinetes muestra ${eu} versiones EU`);
    } else notes.push(`patinete EU ${EU_SCOOTER}: HTTP ${r.status()} (actualizar EU_SCOOTER)`);
  } catch (e) { issues.push(`[ES patinete EU] ${String(e).slice(0, 120)}`); }
  await c.close();
}

// 4. countries with a minimum order: the product page or cart must say it (else the buyer only sees «enter another address» at checkout)
for (const [cc, min] of Object.entries(MIN_ORDER)) {
  const [c, p] = await ctx();
  try {
    await go(p, '/'); await setCountry(p, cc);
    await go(p, `/products/${PRODUCT}`);
    const t = (await p.locator('body').innerText()).replace(/\s+/g, ' ');
    if (!new RegExp(`m[ií]nimo[^.]{0,40}${min}`, 'i').test(t)) issues.push(`[${cc}] la ficha no avisa del pedido mínimo de ${min} €`);
  } catch (e) { issues.push(`[${cc}] ${String(e).slice(0, 120)}`); }
  await c.close();
}
// 5. forms (nothing is sent: no e-mails, no customers, no waitlist entries)
for (const loc of ['es', 'de']) {
  const pre = loc === 'es' ? '' : '/' + loc;
  const [c, p] = await ctx(loc);
  try {
    await go(p, `${pre}/`);
    const sb = p.locator('button[data-mp-search]:visible').first();  // 17.12: search row is a button that opens the search dialog
    if (await sb.count()) { await p.locator('#shopify-pc__banner button').last().click({timeout:3000}).catch(()=>{}); await sb.click().catch(()=>{}); await p.waitForTimeout(900); }
    const q = p.locator('form[action*="/search"] input[name=q]:visible').first();
    if (await q.count()) { await q.fill('xiaomi'); await q.press('Enter'); await p.waitForTimeout(3500);
      if (!/\/search/.test(p.url())) issues.push(`[${loc}] el buscador no abre /search (${p.url()})`);
      else if (!(await p.locator('product-card, .product-card').count())) issues.push(`[${loc}] búsqueda «xiaomi» sin resultados`);
    } else issues.push(`[${loc}] no hay campo de búsqueda visible en la portada`);
    await go(p, `${pre}/pages/contact`);
    const cf = p.locator('form[action*="/contact"]').first();
    if (!(await cf.count())) issues.push(`[${loc}] /pages/contact sin formulario`);
    else { for (const n of ['contact[email]', 'contact[body]']) if (!(await cf.locator(`[name="${n}"]`).count())) issues.push(`[${loc}] formulario de contacto sin campo ${n}`);
      const b = cf.locator('button[type=submit], input[type=submit]').first(); if (!(await b.count()) || !(await b.isEnabled())) issues.push(`[${loc}] formulario de contacto sin botón de enviar activo`); }
    const nl = p.locator('form[action*="/contact"] input[name="contact[email]"][type=email], form input[name="contact[tags]"][value*="newsletter"]');
    if (!(await nl.count())) notes.push(`[${loc}] sin formulario de newsletter en /pages/contact (puede estar solo en el pie)`);
    await go(p, `${pre}/products/cargador-xiaomi-mi3-36v-1-3a-salida-41v-original`);
    const rs = p.locator('.mp-restock form, form.mp-restock__form').first();
    if (!(await rs.count())) notes.push(`[${loc}] producto agotado sin formulario «Avísame» (¿ya hay stock?)`);
    else { if (!(await rs.locator('input[type=email]').count())) issues.push(`[${loc}] «Avísame» sin campo de correo`);
      const b = rs.locator('button').first(); if (!(await b.isVisible())) issues.push(`[${loc}] «Avísame» sin botón visible`); }
  } catch (e) { issues.push(`[${loc} formularios] ${String(e).slice(0, 120)}`); }
  await c.close();
}
await browser.close();
const rep = `# Journey check${PV ? ' copia ' + PV : ''} ${new Date().toISOString().slice(0, 16)} UTC\n## Compra y formularios (${issues.length})\n${issues.map(i => '- ' + i).join('\n')}\n## Notas\n${notes.map(i => '- ' + i).join('\n')}\n`;
fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(OUT + '/journey.md', rep);
console.log(rep);
process.exit(issues.length ? 1 : 0);

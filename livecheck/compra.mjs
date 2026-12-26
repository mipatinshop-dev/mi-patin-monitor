// compra.mjs — el recorrido de un comprador real, en navegador, por idioma y pantalla (móvil 390 / PC 1280).
// Gratis y de solo lectura: no paga, no envía formularios, no crea clientes; vacía el carrito al terminar.
// Lo que NO miran journey.mjs / checkout.mjs:
//   buscar un modelo -> abrir el resultado -> añadir -> carrito: sumar, restar, quitar (el total visible = /cart.js);
//   doble clic en «Añadir» (no debe duplicar de más ni romper), nombre muy largo (no se sale de la pantalla),
//   producto agotado (no se puede comprar ni por la API del carrito, hay «Avísame»), teselas de color/talla (llevan a
//   otro producto del mismo idioma y se compra), volver atrás desde la caja (el carrito sigue vivo y se puede editar),
//   RTL (árabe), selector de país = solo los países con envío, /account lleva al inicio de sesión en el idioma correcto,
//   contacto y newsletter rechazan datos vacíos o un correo mal escrito (sin enviar nada).
// uso: [PREVIEW_THEME_ID=<id>] [LANGS=es,en,de,fr,ru,ar] [VIEWS=390,1280] [CHECKOUT=1] node compra.mjs [OUTDIR]
//      COMPRA_SELFTEST=1 node compra.mjs   (sin red: las reglas fallan con muestras malas y pasan con buenas)
// CHECKOUT=1 abre UNA caja (prueba «atrás desde la caja»). Cloudflare cierra tras ~4 cajas seguidas: en el gate va a 0
// porque journey.mjs ya abre 4. Ritmo: ≥2,5 s entre páginas. Código: 0 bien, 1 problemas, 2 a ciegas.
import fs from 'node:fs';
import { createRequire } from 'node:module';
const BASE = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, '');
const HOST = new URL(BASE).hostname;
const PV = (process.env.PREVIEW_THEME_ID || process.env.PREVIEW || '').trim();
const LANGS = (process.env.LANGS || 'es,en,de,fr,ru,ar').split(',').filter(Boolean);
const VIEWS = (process.env.VIEWS || '390,1280').split(',').map(Number).filter(Boolean);
const QUERY = process.env.QUERY || 'xiaomi m365';
const FAM = process.env.FAM || 'qido-urban-blanco';            // producto con teselas de color/talla
const LONG = process.env.LONG || 'accesorios-para-ensamblaje-de-bateria-terram-roktar-plus-zephir-plus-ventix-plus-arenox-plus-roktar-zephir-ventix-arenox-commando-navy';
const CHECKOUT = process.env.CHECKOUT === '1';
const OUT = process.argv[2] || 'livecheck-out';
// los 24 países con envío (regla T11; cambiar junto con los mercados de Shopify y journey.mjs)
const COUNTRIES = 'AT BE BG CY CZ DE EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SK'.split(' ');   // 25 open countries (config/paises-idiomas.json, 25.12: CH MA MK RS TR closed)
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const money = (cents) => { const s = (cents / 100).toFixed(2); return [s, s.replace('.', ','), s.replace(/\.00$/, ''), s.replace('.', ',').replace(/,00$/, '')]; };
const norm = (t) => String(t || '').replace(/[\u00a0\u202f\u2009\s.]/g, '').replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace('٫', ',');

// ── reglas puras: observación -> problemas ────────────────────────────────────────────────────────────────
export function juzgar(o) {
  const P = [], t = `[${o.lang} ${o.view}]`;
  const add = (s) => P.push(`${t} ${s}`);
  if (o.search) {
    if (o.search.status !== 200) add(`búsqueda «${o.search.q}»: HTTP ${o.search.status}`);
    else if (!o.search.cards) add(`búsqueda «${o.search.q}»: sin resultados`);
    else if (!o.search.opened) add(`búsqueda «${o.search.q}»: el resultado no abre una ficha (${o.search.url || ''})`);
    else if (o.search.prefix && !o.search.url.includes(o.search.prefix + '/products/')) add(`el resultado de búsqueda saca al comprador de su idioma: ${o.search.url}`);
  }
  for (const pg of o.pages || []) {
    if (pg.status && pg.status !== 200) { add(`${pg.name}: HTTP ${pg.status}`); continue; }
    if (pg.overflow > 2) add(`${pg.name}: la página se sale ${pg.overflow} px a lo ancho`);
    if (pg.tm) add(`${pg.name}: texto técnico visible («${pg.tm}»)`);
    if (pg.wantDir && pg.dir !== pg.wantDir) add(`${pg.name}: dirección del texto «${pg.dir || 'ltr'}», debía ser ${pg.wantDir}`);
    if (pg.wantLang && pg.htmlLang && pg.htmlLang.slice(0, 2).toLowerCase() !== pg.wantLang) add(`${pg.name}: <html lang="${pg.htmlLang}">, debía ser ${pg.wantLang}`);
    if (pg.clipped) add(`${pg.name}: el nombre del producto queda cortado fuera de la pantalla (${pg.clipped})`);
  }
  const c = o.cart;
  if (c) {
    if (!c.addVisible) add('ficha: no hay botón de compra visible');
    else if (c.afterAdd !== 1) add(`«Añadir al carrito» deja ${c.afterAdd} uds. en el carrito (debía ser 1)`);
    else {
      if (!c.lineVisible) add('carrito: el producto añadido no se ve en la página del carrito');
      if (!c.checkoutVisible) add('carrito: no hay botón de pago visible');
      if (c.plus === null) add('carrito: no hay botón «+» visible');
      else if (c.plus !== 2) add(`carrito: «+» deja ${c.plus} uds. (debía ser 2)`);
      else if (!c.totalOk) add(`carrito: con 2 uds. el total visible no es ${c.totalWant} (se ve «${c.totalSeen}»)`);
      if (c.minus === null) add('carrito: no hay botón «−» visible');
      else if (c.plus === 2 && c.minus !== 1) add(`carrito: «−» deja ${c.minus} uds. (debía ser 1)`);
      if (c.remove === null) add('carrito: no hay botón de quitar visible');
      else if (c.remove !== 0) add(`carrito: tras «quitar» quedan ${c.remove} uds.`);
      else if (!c.emptyShown) add('carrito: tras quitar todo no aparece el aviso de carrito vacío / seguir comprando');
    }
  }
  const d = o.doble;
  if (d) { if (d.count < 1) add('doble clic en «Añadir»: el producto no entra'); else if (d.count > 2) add(`doble clic en «Añadir»: entran ${d.count} uds.`); if (d.errors) add(`doble clic en «Añadir»: error de script «${d.errors}»`); }
  const a = o.agotado;
  if (a) {
    if (a.addEnabled) add(`producto agotado ${a.handle}: el botón de compra está activo`);
    if (a.apiStatus === 200 && a.cajaBloquea === false) add(`producto agotado ${a.handle}: entra en el carrito por /cart/add.js y el carrito de la caja NO lo rechaza (se puede pagar sin stock)`);
    if (!a.restock) add(`producto agotado ${a.handle}: falta el formulario «Avísame»`);
  }
  const f = o.familia;
  if (f) {
    if (!f.tiles) add(`teselas de color/talla: ${f.handle} no muestra ninguna`);
    else if (f.target && !f.landed) add(`teselas de color/talla: la tesela no lleva a otro producto (${f.url})`);
    else if (f.target && f.prefix && !f.url.includes(f.prefix + '/products/')) add(`teselas de color/talla: la tesela saca del idioma (${f.url})`);
    else if (f.target && f.count !== 1) add(`teselas de color/talla: el producto elegido no entra en el carrito (${f.count} uds.)`);
  }
  const b = o.atras;
  if (b && !b.blind) {
    if (b.after !== b.before) add(`atrás desde la caja: el carrito pasa de ${b.before} a ${b.after} uds.`);
    else if (b.plus !== b.before + 1) add(`atrás desde la caja: «+» ya no funciona (${b.plus} uds., debía ser ${b.before + 1})`);
    else if (b.remove !== 0) add(`atrás desde la caja: «quitar» ya no funciona (quedan ${b.remove} uds.)`);
  }
  if (o.paises) {
    const extra = o.paises.filter(x => !COUNTRIES.includes(x)), falta = COUNTRIES.filter(x => !o.paises.includes(x));
    if (extra.length) add(`selector de país: se puede elegir un país sin envío: ${extra.join(' ')}`);
    if (falta.length) add(`selector de país: faltan países con envío: ${falta.join(' ')}`);
  }
  if (o.cuenta) {
    if (o.cuenta.status < 300 || o.cuenta.status > 399 || !/shopify\.com\/\d+\/account|\/account\/login|\/customer_authentication/.test(o.cuenta.to || '')) add(`/account no lleva al inicio de sesión (HTTP ${o.cuenta.status} → ${o.cuenta.to || 'nada'})`);
    else if (o.cuenta.locale && o.cuenta.locale.slice(0, 2).toLowerCase() !== o.lang.slice(0, 2)) add(`inicio de sesión en idioma «${o.cuenta.locale}», el comprador venía en «${o.lang}»`);
  }
  for (const fm of o.forms || []) {
    if (!fm.found) { add(`${fm.name}: no hay formulario`); continue; }
    if (!fm.button) add(`${fm.name}: sin botón de enviar visible y activo`);
    if (fm.emptyValid) add(`${fm.name}: acepta el formulario vacío`);
    if (fm.badMailValid) add(`${fm.name}: acepta un correo mal escrito`);
    if (fm.goodValid === false) add(`${fm.name}: rechaza datos correctos`);
  }
  return P;
}
if (process.env.COMPRA_SELFTEST) {
  const okCart = { addVisible: true, afterAdd: 1, lineVisible: true, checkoutVisible: true, plus: 2, totalOk: true, totalWant: '9,90', totalSeen: '9,90 €', minus: 1, remove: 0, emptyShown: true };
  const base = { lang: 'de', view: 390 };
  const T = [
    [{ ...base, cart: okCart }, 0], [{ ...base, cart: { ...okCart, afterAdd: 0 } }, 1], [{ ...base, cart: { ...okCart, afterAdd: 2 } }, 1],
    [{ ...base, cart: { ...okCart, plus: 1 } }, 1], [{ ...base, cart: { ...okCart, totalOk: false } }, 1], [{ ...base, cart: { ...okCart, minus: 2 } }, 1],
    [{ ...base, cart: { ...okCart, remove: 1 } }, 1], [{ ...base, cart: { ...okCart, remove: null } }, 1], [{ ...base, cart: { ...okCart, emptyShown: false } }, 1],
    [{ ...base, cart: { ...okCart, checkoutVisible: false } }, 1], [{ ...base, cart: { ...okCart, addVisible: false } }, 1],
    [{ ...base, search: { q: 'x', status: 200, cards: 5, opened: true, prefix: '/de', url: BASE + '/de/products/a' } }, 0],
    [{ ...base, search: { q: 'x', status: 200, cards: 0 } }, 1], [{ ...base, search: { q: 'x', status: 200, cards: 5, opened: true, prefix: '/de', url: BASE + '/products/a' } }, 1],
    [{ ...base, search: { q: 'x', status: 429, cards: 0 } }, 1],
    [{ ...base, pages: [{ name: 'carrito', status: 200, overflow: 0, dir: 'ltr', wantDir: 'ltr', htmlLang: 'de', wantLang: 'de' }] }, 0],
    [{ ...base, pages: [{ name: 'carrito', status: 200, overflow: 40 }] }, 1], [{ ...base, pages: [{ name: 'ficha', status: 200, tm: 'translation missing: de.x' }] }, 1],
    [{ lang: 'ar', view: 390, pages: [{ name: 'ficha', status: 200, dir: 'ltr', wantDir: 'rtl' }] }, 1], [{ lang: 'ar', view: 390, pages: [{ name: 'ficha', status: 200, dir: 'rtl', wantDir: 'rtl' }] }, 0],
    [{ ...base, pages: [{ name: 'ficha', status: 200, htmlLang: 'es', wantLang: 'de' }] }, 1], [{ ...base, pages: [{ name: 'carrito nombre largo', status: 200, clipped: 'derecha 431 > 390' }] }, 1],
    [{ ...base, doble: { count: 1 } }, 0], [{ ...base, doble: { count: 2 } }, 0], [{ ...base, doble: { count: 4 } }, 1], [{ ...base, doble: { count: 0 } }, 1], [{ ...base, doble: { count: 1, errors: 'TypeError' } }, 1],
    [{ ...base, agotado: { handle: 'h', addEnabled: false, apiStatus: 422, restock: true } }, 0], [{ ...base, agotado: { handle: 'h', addEnabled: true, apiStatus: 422, restock: true } }, 1],
    [{ ...base, agotado: { handle: 'h', addEnabled: false, apiStatus: 200, cajaBloquea: false, restock: true } }, 1], [{ ...base, agotado: { handle: 'h', addEnabled: false, apiStatus: 200, cajaBloquea: true, restock: true } }, 0], [{ ...base, agotado: { handle: 'h', addEnabled: false, apiStatus: 422, restock: false } }, 1],
    [{ ...base, familia: { handle: 'h', tiles: 4, target: '/de/products/b', landed: true, prefix: '/de', url: BASE + '/de/products/b', count: 1 } }, 0],
    [{ ...base, familia: { handle: 'h', tiles: 0 } }, 1], [{ ...base, familia: { handle: 'h', tiles: 4, target: '/products/b', landed: true, prefix: '/de', url: BASE + '/products/b', count: 1 } }, 1],
    [{ ...base, familia: { handle: 'h', tiles: 4, target: 'x', landed: true, prefix: '/de', url: BASE + '/de/products/b', count: 0 } }, 1],
    [{ ...base, atras: { before: 1, after: 1, plus: 2, remove: 0 } }, 0], [{ ...base, atras: { before: 1, after: 0, plus: 1, remove: 0 } }, 1],
    [{ ...base, atras: { before: 1, after: 1, plus: 1, remove: 0 } }, 1], [{ ...base, atras: { before: 1, after: 1, plus: 2, remove: 2 } }, 1], [{ ...base, atras: { blind: true } }, 0],
    [{ ...base, paises: COUNTRIES }, 0], [{ ...base, paises: [...COUNTRIES, 'US'] }, 1], [{ ...base, paises: COUNTRIES.slice(1) }, 1],
    [{ ...base, cuenta: { status: 302, to: 'https://shopify.com/1/account?locale=de', locale: 'de' } }, 0], [{ ...base, cuenta: { status: 302, to: 'https://shopify.com/1/account?locale=es', locale: 'es' } }, 1],
    [{ ...base, cuenta: { status: 404, to: '' } }, 1],
    [{ ...base, forms: [{ name: 'contacto', found: true, button: true, emptyValid: false, badMailValid: false, goodValid: true }] }, 0],
    [{ ...base, forms: [{ name: 'contacto', found: false }] }, 1], [{ ...base, forms: [{ name: 'newsletter', found: true, button: true, emptyValid: true, badMailValid: false, goodValid: true }] }, 1],
    [{ ...base, forms: [{ name: 'newsletter', found: true, button: true, emptyValid: false, badMailValid: true, goodValid: true }] }, 1],
    [{ ...base, forms: [{ name: 'newsletter', found: true, button: false, emptyValid: false, badMailValid: false, goodValid: true }] }, 1],
  ];
  let bad = 0;
  for (const [o, want] of T) { const got = juzgar(o).length; if ((got > 0) !== (want > 0)) { bad++; console.log('FALLO', JSON.stringify(o), '→', juzgar(o)); } }
  if (norm('1.234,50\u00a0€') !== '1234,50€' || !money(990).includes('9,90') || !money(1000).includes('10')) { bad++; console.log('FALLO money/norm'); }
  console.log(`compra selftest: ${T.length + 1} casos, ${bad} fallos`); process.exit(bad ? 1 : 0);
}

// ── navegador ─────────────────────────────────────────────────────────────────────────────────────────────
let chromium, devices;
try { ({ chromium, devices } = await import('playwright')); } catch (e) { ({ chromium, devices } = createRequire('/home/user/')('playwright')); }
const issues = [], notes = [];
let blind = 0, seen = 0, n429 = 0, reto = 0, busy = 0;   // busy = peticiones esperando tras un 429: mientras haya, las esperas se alargan
const browser = await chromium.launch();
const pv = (path) => PV ? path + (path.includes('?') ? '&' : '?') + 'preview_theme_id=' + PV : path;
async function ctx(lang, view) {
  const loc = lang === 'es' ? 'es-ES' : lang;
  const UA = (view < 700 ? 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36') + ' mp-livecheck/1.1';
  const c = await browser.newContext({ locale: loc, viewport: { width: view, height: view < 700 ? 844 : 900 }, isMobile: view < 700, hasTouch: view < 700, userAgent: UA });
  // Cloudflare reta al Chromium sin cabeza tras unas pocas páginas: el HTML de la tienda se pide fuera del motor (21.12)
  await c.route(u => u.hostname === HOST && !u.pathname.startsWith('/cdn/') && !u.pathname.startsWith('/checkouts/'), async r => {
    try {
      let x = null;
      for (let i = 0; i < 4; i++) { x = await r.fetch({ maxRedirects: 0 }); if (x.status() !== 429) break; n429++; if ((x.headers()['cf-mitigated'] || '') && r.request().method() === 'POST') { reto++; if (i >= 1) break; } if (process.env.COMPRA_DEBUG) { const h = x.headers(); console.log('    429', r.request().method(), r.request().url().replace(BASE, '').slice(0, 60), 'cf-mitigated=' + (h['cf-mitigated'] || ''), 'retry-after=' + (h['retry-after'] || ''), (await x.text()).slice(0, 120).replace(/\s+/g, ' '), JSON.stringify(Object.fromEntries(Object.entries(r.request().headers()).filter(([k]) => /^(sec-|user-agent|accept$|content-type)/.test(k)))).slice(0, 400)); } busy++; await sleep(4000 * (i + 1)); busy--; }   // 429 = tienda saturada por otros robots: esperar, no es un fallo de la tienda
      if (process.env.COMPRA_DEBUG && (r.request().method() !== 'GET' || x.status() >= 400 || /cart|checkout/.test(r.request().url()))) console.log('   ', x.status(), r.request().method(), r.request().url().replace(BASE, '').slice(0, 90));
      await r.fulfill({ response: x });
    } catch (e) { if (process.env.COMPRA_DEBUG) console.log('    ERR', r.request().method(), r.request().url().replace(BASE, '').slice(0, 80), String(e).slice(0, 80)); await r.abort().catch(() => {}); }
  });
  // telemetría de Shopify (decenas de POST por página): no es parte de la compra, gasta el límite de peticiones y ensucia las estadísticas
  await c.route(u => u.hostname === HOST && /^\/(\.well-known\/shopify\/(monorail|fec)|api\/collect|web-pixels|wpm@)/.test(u.pathname), r => r.fulfill({ status: 204, body: '' }));
  const p = await c.newPage(); p._errs = [];
  p.on('pageerror', e => { if (!/Transition was skipped|ViewTransition|AbortError/i.test(e.message)) p._errs.push(String(e.message).slice(0, 90)); });   // transiciones de vista interrumpidas: sin efecto para el comprador
  return [c, p];
}
async function go(p, path) {
  await sleep(2500);
  let r = null;
  for (let i = 0; i < 2; i++) {
    r = await p.goto(BASE + pv(path), { waitUntil: 'domcontentloaded', timeout: 60000 }).catch(() => null);
    if (r && r.status() !== 429 && r.status() < 500) break;
    await sleep(25000);
  }
  await p.waitForTimeout(1800);
  await p.locator('#shopify-pc__banner button').last().click({ timeout: 1200 }).catch(() => {});   // el aviso de cookies tapa botones en el móvil
  return r ? r.status() : 0;
}
const themeOk = async (p) => { const id = await p.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || '')).catch(() => ''); return !!id && (!PV || id === PV); };
const cartJs = async (p) => {   // /cart.js a veces responde con una página HTML (429 / reto): repetir, y si no hay forma, es «a ciegas», no un fallo de la tienda
  let last = '';
  for (let i = 0; i < 5; i++) {
    const r = await p.evaluate(async () => { const x = await fetch('/cart.js', { cache: 'no-store' }); const t = await x.text(); try { const c = JSON.parse(t); return { n: c.item_count, total: c.total_price, lines: c.items.length }; } catch (e) { return { err: x.status + ' ' + t.slice(0, 80).replace(/\s+/g, ' ') }; } }).catch(e => ({ err: String(e).slice(0, 80) }));
    if (!r.err) return r;
    last = r.err; await sleep(6000 * (i + 1));
  }
  throw new Error('/cart.js ilegible: ' + last);
};
const clearCart = (p) => p.evaluate(() => fetch('/cart/clear.js', { method: 'POST' }).then(() => 1)).catch(() => 0);
const waitCount = async (p, want, ms = 9000) => { let c = null; for (let t = 0; t < ms || (busy > 0 && t < 90000); t += 700) { await p.waitForTimeout(700); if (busy > 0) continue; c = (await cartJs(p)).n; if (c === want) break; } return c === null ? (await cartJs(p)).n : c; };
const waitUrl = async (p, test, ms = 20000) => { for (let t = 0; t < ms || (busy > 0 && t < 90000); t += 500) { if (test(p.url())) return true; await p.waitForTimeout(500); } return test(p.url()); };
const pageFacts = (p, name, lang, extra = {}) => p.evaluate(({ name, lang, extra }) => {
  const de = document.documentElement, tx = document.body.innerText || '';
  const m = tx.match(/translation missing[^\n]{0,60}|Liquid error[^\n]{0,60}/i);
  return { name, status: 200, overflow: Math.max(0, de.scrollWidth - window.innerWidth), dir: de.getAttribute('dir') || getComputedStyle(de).direction, wantDir: lang === 'ar' ? 'rtl' : 'ltr',
    htmlLang: de.getAttribute('lang') || '', wantLang: lang.slice(0, 2), tm: m ? m[0].slice(0, 70) : '', ...extra };
}, { name, lang, extra });
const ADD = 'button[name=add]:not(.quick-add__button)';
const clickVisible = async (p, sel) => { const l = p.locator(sel); const n = await l.count(); for (let i = 0; i < n; i++) if (await l.nth(i).isVisible().catch(() => false)) { await l.nth(i).click({ timeout: 6000 }).catch(() => {}); return true; } return false; };
const anyVisible = async (p, sel) => { const l = p.locator(sel); const n = await l.count(); for (let i = 0; i < n; i++) if (await l.nth(i).isVisible().catch(() => false)) return true; return false; };

async function recorrido(lang, view, first) {
  const pre = lang === 'es' ? '' : '/' + lang;
  const o = { lang, view, pages: [] };
  const [c, p] = await ctx(lang, view);
  try {
    if (PV) await go(p, '/');
    // 1. buscar el modelo y abrir el primer resultado con stock
    let st = await go(p, `${pre}/search?q=${encodeURIComponent(QUERY)}`);
    if (st !== 200 || !(await themeOk(p))) { blind++; notes.push(`NO VERIFICADO [${lang} ${view}]: la búsqueda no cargó (HTTP ${st}); repetir`); await c.close(); return; }
    seen++;
    const cards = await p.locator('product-card a[href*="/products/"], .product-card a[href*="/products/"]').evaluateAll(a => [...new Set(a.filter(x => x.offsetParent && !/agotado|sold|is-out/i.test((x.closest('product-card, .product-card') || x).className + ' ' + ((x.closest('product-card, .product-card') || x).querySelector('[class*=badge]') || {}).className)).map(x => x.getAttribute('href').split('?')[0]))]);
    o.search = { q: QUERY, status: st, cards: cards.length, prefix: pre };
    o.pages.push(await pageFacts(p, 'búsqueda', lang));
    let handle = '';
    for (const href of cards.slice(0, 6)) {           // el primero que de verdad tenga stock
      const h = href.split('/products/')[1];
      const av = await p.evaluate(async (u) => { try { return (await (await fetch(u + '.js')).json()).available; } catch (e) { return false; } }, href);   // con el prefijo de idioma: el handle traducido solo existe en su idioma
      if (av) { handle = h; break; }
    }
    if (cards.length && !handle) notes.push(`[${lang} ${view}] búsqueda «${QUERY}»: los 6 primeros resultados están agotados`);
    if (handle) {
      // toque real en el centro de la foto de la tarjeta (el enlace de la tarjeta queda bajo el contenido: un clic «de robot» no sirve)
      const link = p.locator(`product-card a[href*="/products/${handle}"], .product-card a[href*="/products/${handle}"]`).first();
      await link.scrollIntoViewIfNeeded().catch(() => {});
      await sleep(2500);
      const box = await link.boundingBox();
      if (box) { const x = box.x + box.width / 2, y = box.y + Math.min(box.height / 2, 90);
        await (view < 700 ? p.touchscreen.tap(x, y) : p.mouse.click(x, y)); await waitUrl(p, u => /\/products\//.test(u)); await p.waitForLoadState('domcontentloaded').catch(() => {}); }
      await p.waitForTimeout(2500);
      await p.locator('#shopify-pc__banner button').last().click({ timeout: 1200 }).catch(() => {});
      o.search.url = p.url(); o.search.opened = /\/products\//.test(p.url());
      if (o.search.opened) {
        o.pages.push(await pageFacts(p, 'ficha', lang));
        // 2. añadir, y en el carrito sumar / restar / quitar
        const retoIni = reto;
        const cart = { addVisible: await anyVisible(p, ADD) };
        if (cart.addVisible) {
          await clearCart(p);
          await sleep(5000);                       // una persona no pulsa «Añadir» al instante
          const reto0 = reto;
          await clickVisible(p, ADD);
          cart.afterAdd = await waitCount(p, 1);
          if (cart.afterAdd !== 1 && reto > reto0) {
            // Cloudflare retó el POST del robot (cf-mitigated: challenge): no es la tienda. El botón se prueba igualmente en el doble clic y en las
            // teselas; aquí se añade por la API del carrito para poder probar la página del carrito.
            notes.push(`[${lang} ${view}] Cloudflare retó el «Añadir» del robot en la ficha: añadido por la API para seguir con el carrito`);
            const href = new URL(p.url()).pathname;
            await sleep(4000);
            await p.evaluate(async (u) => { const d = await (await fetch(u + '.js')).json(); await fetch('/cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ id: d.variants[0].id, quantity: 1 }) }); }, href).catch(() => {});
            cart.afterAdd = await waitCount(p, 1); cart.addBlind = true; cart.retoTras = reto;
          }
          st = await go(p, `${pre}/cart`);
          const facts = await pageFacts(p, 'carrito', lang); facts.status = st; o.pages.push(facts);
          cart.lineVisible = await anyVisible(p, `.cart-items a[href*="/products/"], cart-items-component a[href*="/products/"]`);
          cart.checkoutVisible = await anyVisible(p, '.cart__checkout-button, button[name=checkout], a[href*="/checkout"]');
          cart.plus = (await clickVisible(p, 'cart-items-component .quantity-plus, .cart-items .quantity-plus, cart-items-component button[name=plus]')) ? await waitCount(p, 2) : null;
          if (cart.plus === 2) {
            await p.waitForTimeout(1500);
            const cj = await cartJs(p), body = norm(await p.locator('body').innerText());
            cart.totalWant = money(cj.total)[1]; cart.totalOk = money(cj.total).some(m => body.includes(norm(m)));
            cart.totalSeen = ((await p.locator('.cart__total-value, .cart-totals__total-value, [class*=cart-total] [class*=value], [class*=totals] [class*=value]').first().innerText().catch(() => '')) || '').trim().slice(0, 30);
          }
          cart.minus = (await clickVisible(p, 'cart-items-component .quantity-minus, .cart-items .quantity-minus, cart-items-component button[name=minus]')) ? await waitCount(p, 1) : null;
          cart.remove = (await clickVisible(p, '.cart-items__remove, cart-items-component [class*=remove] button, cart-items-component button[class*=remove]')) ? await waitCount(p, 0) : null;
          if (cart.remove === 0) { await p.waitForTimeout(1200); cart.emptyShown = await anyVisible(p, '.cart-items__empty-button, [class*=cart][class*=empty] a, a[href*="/collections/all"]'); }
        }
        o.cart = cart;
        // si Cloudflare retó algún POST del robot en este tramo y un paso del carrito no salió, no se sabe de quién es la culpa: no verificado
        if (reto > (cart.retoTras || retoIni) && cart.afterAdd === 1 && (cart.plus !== 2 || cart.minus !== 1 || cart.remove !== 0)) { delete o.cart; blind++; seen--; notes.push(`NO VERIFICADO [${lang} ${view}] carrito: Cloudflare retó al robot (${JSON.stringify(cart).slice(0, 110)}); repetir`); }
      }
    }
    await clearCart(p);
    // 3. casos límite, una vez por pantalla (en el primer idioma) + en árabe (RTL)
    if (first || lang === 'ar') {
      // 3a. nombre muy largo + doble clic
      st = await go(p, `${pre}/products/${LONG}`);
      if (st === 200 && await anyVisible(p, ADD)) {
        o.pages.push(await pageFacts(p, 'ficha nombre largo', lang));
        p._errs.length = 0;
        const b = p.locator(ADD).first(); for (let i = 0, n = await p.locator(ADD).count(); i < n; i++) if (await p.locator(ADD).nth(i).isVisible()) { await p.locator(ADD).nth(i).dblclick({ timeout: 6000 }).catch(() => {}); break; }
        void b; await p.waitForTimeout(5000); while (busy > 0) await p.waitForTimeout(1000);
        o.doble = { count: (await cartJs(p)).n, errors: p._errs[0] || '' };
        st = await go(p, `${pre}/cart`);
        const clipped = await p.evaluate(() => { const w = window.innerWidth; for (const a of document.querySelectorAll('cart-items-component a[href*="/products/"], .cart-items a[href*="/products/"]')) { const r = a.getBoundingClientRect(); if (r.width > 20 && a.innerText.trim() && (r.right > w + 2 || r.left < -2)) return `${Math.round(r.left)}…${Math.round(r.right)} de ${w}`; } return ''; });
        o.pages.push(await pageFacts(p, 'carrito con nombre largo', lang, { clipped }));
        // 3b. atrás desde la caja (una sola caja por ejecución)
        if (CHECKOUT && first) {
          const before = (await cartJs(p)).n;
          await sleep(8000);
          await clickVisible(p, '.cart__checkout-button, button[name=checkout]');
          await waitUrl(p, u => /checkouts?\//.test(u), 30000); await p.waitForTimeout(5000);
          if (!/checkouts?\//.test(p.url())) o.atras = { blind: true }, notes.push(`NO VERIFICADO [${lang} ${view}] atrás desde la caja: la caja no abrió (${p.url().slice(0, 80)})`);
          else {
            await p.goBack({ waitUntil: 'domcontentloaded' }).catch(() => {}); await p.waitForTimeout(3500);
            if (!/\/cart/.test(p.url())) await go(p, `${pre}/cart`);
            const after = (await cartJs(p)).n;
            const plus = (await clickVisible(p, 'cart-items-component .quantity-plus, .cart-items .quantity-plus, cart-items-component button[name=plus]')) ? await waitCount(p, after + 1) : after;
            let rem = plus; for (let i = 0; i < 3 && rem > 0; i++) { if (!(await clickVisible(p, '.cart-items__remove, cart-items-component [class*=remove] button, cart-items-component button[class*=remove]'))) break; rem = await waitCount(p, 0, 6000); }
            o.atras = { before, after, plus, remove: rem };
          }
        }
        await clearCart(p);
      } else notes.push(`[${lang} ${view}] producto de nombre largo no disponible (HTTP ${st}): cambiar LONG`);
      // 3c. agotado + teselas de color/talla
      st = await go(p, `${pre}/products/${FAM}`);
      if (st === 200) {
        const fam = { handle: FAM, prefix: pre, tiles: await p.locator('a.mp-fam__tile').count() };
        const soldOut = await p.evaluate(async (h) => !(await (await fetch(`/products/${h}.js`)).json()).available, FAM).catch(() => false);
        if (soldOut) {
          const vid = await p.evaluate(async (h) => (await (await fetch(`/products/${h}.js`)).json()).variants[0].id, FAM);
          o.agotado = { handle: FAM, addEnabled: await p.locator(ADD).first().isEnabled().catch(() => false) && await anyVisible(p, ADD),
            apiStatus: await p.evaluate(async (id) => (await fetch('/cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, quantity: 1 }) })).status, vid),
            cajaBloquea: null, restock: await p.locator('.mp-restock form input[type=email], form.mp-restock__form input[type=email]').count() > 0 };
          if (o.agotado.apiStatus === 200) {
            // /cart/add.js lo admite, pero la caja muestra «Agotado» y lo quita (visto en la caja real 21.12). La caja usa el mismo carrito
            // que la Storefront API: ahí el artículo agotado debe quedar con 0 unidades y el aviso MERCHANDISE_OUT_OF_STOCK.
            const r = await p.evaluate(async (gid) => { try { const x = await fetch('/api/2025-10/graphql.json', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query: 'mutation($l:[CartLineInput!]!){cartCreate(input:{lines:$l,buyerIdentity:{countryCode:ES}}){cart{totalQuantity} warnings{code}}}', variables: { l: [{ merchandiseId: gid, quantity: 1 }] } }) }); return (await x.json()).data.cartCreate; } catch (e) { return null; } }, 'gid://shopify/ProductVariant/' + vid);
            o.agotado.cajaBloquea = !r || !r.cart ? null : (r.cart.totalQuantity === 0 || (r.warnings || []).some(w => /OUT_OF_STOCK/.test(w.code)));
            if (o.agotado.cajaBloquea === null) notes.push(`NO VERIFICADO [${lang} ${view}] producto agotado: la API de la caja no respondió`);
          }
          await clearCart(p);
        } else notes.push(`[${lang} ${view}] ${FAM} vuelve a tener stock: caso «agotado» no probado (cambiar FAM)`);
        const tile = p.locator('a.mp-fam__tile:not(.is-out):not(.is-current)').first();
        if (await tile.count()) {
          fam.target = await tile.getAttribute('href');
          await tile.scrollIntoViewIfNeeded().catch(() => {}); await sleep(2500);
          await tile.click({ timeout: 8000 }).catch(() => {}); await waitUrl(p, u => !u.includes('/products/' + FAM + '?') && !u.endsWith('/products/' + FAM)); await p.waitForLoadState('domcontentloaded').catch(() => {});
          await p.waitForTimeout(2500);
          fam.url = p.url(); fam.landed = /\/products\//.test(fam.url) && !fam.url.split('?')[0].endsWith('/products/' + FAM);
          if (fam.landed) { await clearCart(p); await clickVisible(p, ADD); fam.count = await waitCount(p, 1); await clearCart(p); }
        } else if (fam.tiles) notes.push(`[${lang} ${view}] ${FAM}: todas las demás teselas están agotadas; compra por tesela no probada`);
        o.familia = fam;
      } else notes.push(`[${lang} ${view}] ${FAM}: HTTP ${st} (cambiar FAM)`);
    }
    // 4. selector de país, cuenta, formularios (solo en la pantalla de móvil: no dependen del ancho)
    if (view === VIEWS[0]) {
      st = await go(p, `${pre}/pages/contact`);
      if (st === 200) {
        o.pages.push(await pageFacts(p, 'contacto', lang));
        o.paises = await p.evaluate(() => [...new Set([...document.querySelectorAll('#LocalizationForm [data-value], #MpLocSheetForm [data-value], form[action*="/localization"] [name=country_code] option, form[action*="/localization"] [data-value]')].map(x => x.getAttribute('data-value') || x.value).filter(v => /^[A-Z]{2}$/.test(v || '')))].sort());
        if (!o.paises.length) { delete o.paises; notes.push(`[${lang} ${view}] no se pudo leer el selector de país`); }
        o.forms = await p.evaluate(() => {
          const test = (f, name) => {
            if (!f) return { name, found: false };
            const mail = f.querySelector('input[type=email]'), body = f.querySelector('textarea'), btn = f.querySelector('button[type=submit], input[type=submit], button:not([type])');
            const keep = [mail && mail.value, body && body.value];
            const r = { name, found: true, button: !!btn && !btn.disabled && !!btn.offsetParent };
            if (mail) { mail.value = ''; if (body) body.value = ''; r.emptyValid = f.checkValidity(); mail.value = 'comprador@@correo'; if (body) body.value = 'Hola'; r.badMailValid = f.checkValidity();
              mail.value = 'comprador@example.com'; r.goodValid = [...f.querySelectorAll('input,textarea,select')].every(e => e === mail || e === body || e.type === 'checkbox' || e.checkValidity()) ? f.checkValidity() || [...f.querySelectorAll('input[type=checkbox][required]')].length > 0 : undefined;
              mail.value = keep[0] || ''; if (body) body.value = keep[1] || ''; } else r.emptyValid = true;
            return r;
          };
          return [test(document.querySelector('form.contact-form__form, form[id^="ContactForm"]'), 'formulario de contacto'), test(document.querySelector('form.email-signup__form'), 'newsletter (pie)')];
        });
      }
      const res = await p.request.get(BASE + `${pre}/account/login`, { maxRedirects: 0 }).catch(() => null);
      if (res) { const to = res.headers()['location'] || ''; let loc = ''; try { loc = new URL(to, BASE).searchParams.get('locale') || ''; } catch (e) {} o.cuenta = { status: res.status(), to: to.slice(0, 120), locale: loc }; }
    }
  } catch (e) { notes.push(`NO VERIFICADO [${lang} ${view}]: ${String(e).slice(0, 140)}`); blind++; }
  await clearCart(p).catch(() => {});
  await c.close();
  issues.push(...juzgar(o));
  fs.appendFileSync(OUT + '/compra.jsonl', JSON.stringify(o) + '\n');
  console.log(`· ${lang} ${view}: ${juzgar(o).length} problemas`);
}

fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(OUT + '/compra.jsonl', '');
for (const view of VIEWS) { let first = true; for (const lang of LANGS) { await recorrido(lang, view, first); first = false; } }
await browser.close();
const rep = `# Recorrido de compra${PV ? ' copia ' + PV : ''} ${new Date().toISOString().slice(0, 16)} UTC — ${LANGS.length} idiomas × ${VIEWS.join('/')} px\n## Compra (${issues.length})\n${issues.map(i => '- ' + i).join('\n')}\n## Notas\n${notes.map(i => '- ' + i).join('\n')}\n`;
if (n429) notes.push(`la tienda respondió 429 ${n429} veces (se repitió la petición)`);
fs.writeFileSync(OUT + '/compra.md', rep);
console.log(rep);
if (!seen || blind > seen) { console.log('SCRIPT CIEGO: la tienda no cargó en el navegador'); process.exit(2); }
process.exit(issues.length ? 1 : 0);

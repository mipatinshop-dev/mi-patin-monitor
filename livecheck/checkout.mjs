// Checkout real en los 20 idiomas: los nombres de los métodos de envío (técnica y recambios) deben estar traducidos.
// (Alex 18.12: «на всех языках проверять». La Storefront API devuelve siempre el nombre en español: solo el checkout real sirve.)
// Carrito = 1 bicicleta + 1 recambio (Storefront cartCreate sin token, dirección incluida) → checkoutUrl → texto de «Envío».
// Nombres españoles = deliveryOptions de la Storefront API para el mismo carrito. Reglas: es → cada nombre español aparece;
// otro idioma → ningún nombre español aparece y cada plazo («2–3», «24») aparece en una línea «… · …» (nombre traducido).
// Salida: livecheck-out/checkout.md; código 1 si hay problemas, 2 si Cloudflare/checkout no cargó en ningún idioma.
import { chromium } from 'playwright';
import fs from 'node:fs';
const SHOP = 'https://tienda.mi-patin.es', API = `${SHOP}/api/2025-10/graphql.json`;
const LANGS = (process.env.LANGS || 'es,en,de,fr,it,pt-PT,nl,pl,cs,hu,ro,bg,el,hr,sv,nb,ru,uk,tr,ar').split(',');
const ADDR = { ES: { city: 'Madrid', zip: '28001', address1: 'Calle Serrano 1', provinceCode: 'M' }, DE: { city: 'Berlin', zip: '10115', address1: 'Alexanderplatz 1' } };
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function sf(query, variables) {
  const r = await fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query, variables }) });
  return r.json();
}
async function pick(q) {
  const r = await sf(`query($q:String!){products(first:20,query:$q){nodes{title variants(first:5){nodes{id availableForSale}}}}}`, { q });
  for (const p of r.data.products.nodes) for (const v of p.variants.nodes) if (v.availableForSale) return { id: v.id, title: p.title };
  return null;
}
const out = [], probs = [];
const bike = await pick('tag:"tipo:bicicletas" available_for_sale:true');
const part = await pick('product_type:Cámaras available_for_sale:true') || await pick('-tag:"tipo:bicicletas" -tag:"tipo:patinetes" available_for_sale:true');
if (!bike || !part) { console.log('sin productos para el carrito', bike, part); process.exit(2); }
out.push(`# Checkout: nombres de envío por idioma (${new Date().toISOString()})`, `Carrito: ${bike.title} + ${part.title}`, '');
const browser = await chromium.launch();
let loaded = 0;
for (const lang of LANGS) {
  const cc = lang === 'es' ? 'ES' : 'DE';
  const L = lang.toUpperCase().replace('-', '_');
  const m = `mutation($l:[CartLineInput!]!,$b:CartBuyerIdentityInput,$d:[CartSelectableAddressInput!]) @inContext(language: ${L}, country: ${cc}){cartCreate(input:{lines:$l,buyerIdentity:$b,delivery:{addresses:$d}}){cart{checkoutUrl deliveryGroups(first:5){nodes{deliveryOptions{title}}}} userErrors{message}}}`;
  const v = { l: [bike, part].map(x => ({ merchandiseId: x.id, quantity: 1 })), b: { countryCode: cc, email: 'monitor@example.com' },
    d: [{ address: { deliveryAddress: { countryCode: cc, firstName: 'Test', lastName: 'Monitor', ...ADDR[cc] } }, selected: true, oneTimeUse: true }] };
  let url, es = [];
  try {
    url = (await sf(m, v)).data.cartCreate.cart.checkoutUrl;
    for (const x of [bike, part]) {   // a mixed cart gets one merged option «Envío» in the API: ask per item
      for (let i = 0; i < 4; i++) {
        const c = (await sf(m, { ...v, l: [{ merchandiseId: x.id, quantity: 1 }] })).data.cartCreate.cart;
        const t = c.deliveryGroups.nodes.flatMap(g => g.deliveryOptions.map(o => o.title)).filter(t => t.includes(' · '));
        if (t.length) { es.push(...t); break; }
        await sleep(3000);
      }
    }
    es = [...new Set(es)];
  } catch (e) { probs.push(`${lang}: cartCreate falló ${e}`); continue; }
  if (!es.length) { probs.push(`${lang}: la Storefront API no da métodos de envío para el carrito`); continue; }
  const page = await browser.newPage({ locale: lang });
  let names = [];
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    for (let i = 0; i < 12 && !names.length; i++) {   // shipping methods load late (≈10–20 s)
      await sleep(3000);
      const t = await page.evaluate(() => document.body.innerText).catch(() => '');
      names = [...new Set(t.split('\n').map(s => s.trim()).filter(s => / · /.test(s) && s.length < 90))];
    }
  } catch (e) { probs.push(`${lang}: el checkout no cargó (${String(e).slice(0, 80)})`); }
  await page.close();
  if (!names.length) { out.push(`- ${lang} ${cc}: ⚠ sin métodos visibles`); probs.push(`${lang}: el checkout no muestra métodos de envío`); await sleep(2000); continue; }
  loaded++;
  const text = names.join('\n'), bad = [];
  for (const n of es) {
    const plazo = n.split(' · ')[1].match(/\d+(?:–\d+)?/)[0];
    if (lang === 'es') { if (!text.includes(n)) bad.push(`falta «${n}»`); }
    else if (text.includes(n)) bad.push(`en español «${n}»`);
    else if (!names.some(x => x.includes(plazo))) bad.push(`no aparece el plazo «${plazo}» de «${n}»`);
  }
  out.push(`- ${lang} ${cc}: ${names.join(' | ')}${bad.length ? '  ← ❌ ' + bad.join('; ') : ''}`);
  if (bad.length) probs.push(`${lang}: ${bad.join('; ')}`);
  await sleep(2000);   // ≤1 req/s to the shop (Cloudflare)
}
await browser.close();
out.push('', probs.length ? `## Problemas (${probs.length})` : '## OK', ...probs.map(p => `- P ${p}`));
fs.mkdirSync('livecheck-out', { recursive: true });
fs.writeFileSync('livecheck-out/checkout.md', out.join('\n') + '\n');
console.log(out.join('\n'));
process.exit(!loaded ? 2 : probs.length ? 1 : 0);

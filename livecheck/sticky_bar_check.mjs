// 2.01.2027 (auditor + coordinator): on a phone the fixed buy bar must (1) show while the main buy button is still BELOW the screen and after it went up,
// (2) be hidden while the variant picker or the «Comprueba antes de pedir» block (.mp-chk) is on screen, (3) never overlap the bottom tab bar (.mp-tabs),
// (4) with no variant chosen lead to the picker instead of adding. Usage: node sticky_bar_check.mjs <themeId> | --selftest
import {chromium} from '/opt/node22/lib/node_modules/playwright/index.mjs';
// s = {y, stuckVisible, bar:{top,bottom}, chk:{top,bottom}|null, tabs:{top}|null, buy:{top,bottom}, vh}
export function verdict(where, s) {
  const out = [], vis = s.stuckVisible;
  const inView = b => b && b.bottom > 0 && b.top < s.vh;
  const overlap = (a, b) => a && b && a.top < b.bottom && b.top < a.bottom;
  const buyOnScreen = inView(s.buy);
  if (!buyOnScreen && !inView(s.chk) && !vis) out.push('bar hidden although the buy button is off screen');
  if (buyOnScreen && vis) out.push('bar shown together with the main buy button');
  if (vis && inView(s.chk) && overlap(s.bar, s.chk)) out.push('bar covers the «Comprueba antes de pedir» block');
  if (vis && s.tabs && overlap(s.bar, s.tabs)) out.push('bar covers the bottom tab bar');
  return out.length ? `${where} y=${s.y}: ${out.join('; ')}` : null;
}
if (process.argv[2] === '--selftest') {
  const vh = 800, base = {vh, tabs: null};
  const bad1 = verdict('t', {...base, y: 0, stuckVisible: false, bar: {top: 840, bottom: 916}, chk: null, buy: {top: 1400, bottom: 1600}});   // old behaviour: hidden while button below
  const bad2 = verdict('t', {...base, y: 900, stuckVisible: true, bar: {top: 724, bottom: 800}, chk: {top: 500, bottom: 843}, buy: {top: 500, bottom: 700}});
  const bad3 = verdict('t', {...base, tabs: {top: 743, bottom: 800}, y: 1800, stuckVisible: true, bar: {top: 724, bottom: 800}, chk: null, buy: {top: -300, bottom: -100}});
  const good = verdict('t', {...base, y: 0, stuckVisible: true, bar: {top: 724, bottom: 800}, chk: null, buy: {top: 1400, bottom: 1600}});
  const good2 = verdict('t', {...base, y: 900, stuckVisible: false, bar: {top: 840, bottom: 916}, chk: {top: 100, bottom: 443}, buy: {top: 500, bottom: 700}});
  const ok = bad1 && bad2 && bad3 && !good && !good2; if (!ok) console.log({bad1, bad2, bad3, good, good2}); console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es', Q = `?preview_theme_id=${T}`;
const handles = ['cargador-36v-3a-original-ninebot-g65'];
const cols = ['patinetes-electricos', 'frenos', 'cascos'];
for (const c of cols) { try { const j = await (await fetch(`${H}/collections/${c}/products.json?limit=5`)).json(); const p = j.products.find(x => x.variants.some(v => v.available)); if (p) handles.push(p.handle); } catch {} }
const b = await chromium.launch(); let problems = 0, n = 0;
for (const h of handles) for (const l of ['', 'de', 'ru']) {
  const c = await b.newContext({viewport: {width: 390, height: 800}, isMobile: true, hasTouch: true, locale: 'es-ES'});
  await c.addCookies([{name: 'localization', value: l === 'de' ? 'DE' : 'ES', domain: 'tienda.mi-patin.es', path: '/'}]);
  const p = await c.newPage();
  for (let i = 0; i < 2; i++) { await p.goto(`${H}/${Q}`, {waitUntil: 'domcontentloaded'}); await p.waitForTimeout(1200); }
  await p.goto(`${H}/${l ? l + '/' : ''}products/${h}${Q}`, {waitUntil: 'load'}); await p.waitForTimeout(3000);
  const has = await p.evaluate(() => ({t: String(Shopify.theme.id), bar: !!document.querySelector('.sticky-add-to-cart__bar'), sold: !!document.querySelector('sticky-add-to-cart:not([data-variant-available="true"])')}));
  if (has.t !== String(T)) { console.log(`BLIND ${h} ${l}: preview not applied`); problems++; await c.close(); continue; }
  if (!has.bar) { console.log(`BLIND ${h} ${l}: no sticky bar`); problems++; await c.close(); continue; }
  if (has.sold) { await c.close(); continue; }   // not purchasable here (e.g. ES-only scooter outside Spain): the bar is hidden by design
  const H_ = await p.evaluate(() => document.body.scrollHeight);
  for (const y of [0, 300, 700, 1100, 1500, 2000, 2600, Math.max(0, H_ - 1200)]) {
    await p.evaluate(y => scrollTo(0, y), y); await p.waitForTimeout(1100); n++;
    const s = await p.evaluate(y => {
      const R = e => { if (!e) return null; const q = e.getBoundingClientRect(); return {top: q.top, bottom: q.bottom}; };
      const bar = document.querySelector('.sticky-add-to-cart__bar');
      const vis = bar.dataset.stuck === 'true' && getComputedStyle(bar).visibility !== 'hidden' && +getComputedStyle(bar).opacity > 0.5;
      const tabs = document.querySelector('.mp-tabs'); const tv = tabs && getComputedStyle(tabs).display !== 'none' ? R(tabs) : null;
      const foot = R(document.querySelector('footer'));
      return {y, vh: innerHeight, stuckVisible: vis, bar: R(bar), chk: R(document.querySelector('.mp-chk')), tabs: tv, buy: R(document.querySelector('.buy-buttons-block')), foot};
    }, y);
    if (s.foot && s.foot.top < s.vh) continue;   // at the page bottom the footer hides the bar on purpose
    const v = verdict(`${h} ${l || 'es'}`, s); if (v) { problems++; console.log('PROBLEMA ' + v); }
  }
  await c.close();
}
// no variant chosen: the bar must lead to the picker, not add (planted picker with nothing chosen)
{ const c = await b.newContext({viewport: {width: 390, height: 800}, isMobile: true, hasTouch: true}); const p = await c.newPage();
  for (let i = 0; i < 2; i++) { await p.goto(`${H}/${Q}`, {waitUntil: "domcontentloaded"}); await p.waitForTimeout(1200); }
  await p.goto(`${H}/products/${handles[0]}${Q}`, {waitUntil: "load"}); await p.waitForTimeout(3000); let adds = 0; p.on("request", r => { if (/cart\/add/.test(r.url())) adds++; });
  await p.evaluate(() => { const v = document.createElement("variant-picker"); v.innerHTML = "<fieldset><input type=radio name=o><input type=radio name=o></fieldset>"; v.style.cssText = "display:block;height:40px"; (document.querySelector(".product-information") || document.querySelector("main")).prepend(v); });
  await p.evaluate(() => scrollTo(0, 1800)); await p.waitForTimeout(1200); await p.evaluate(() => document.querySelector(".sticky-add-to-cart__bar button")?.click()); await p.waitForTimeout(1500); n++;
  if (adds) { problems++; console.log("PROBLEMA bar adds to cart although no variant is chosen"); } await c.close(); }
await b.close(); console.log(`sticky_bar: ${problems} problemas (${n} views)`); process.exit(problems ? 1 : 0);

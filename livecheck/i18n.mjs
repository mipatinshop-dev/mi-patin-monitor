// 20 languages at 390 px (17.12): home + hub (/collections/frenos) on the COPY: screenshot (for a quick look) + scripted checks:
// «translation missing», raw keys (mpx.xxxxxxxx / mp.xxx / t:), Liquid error, Spanish interface text on other languages,
// sideways scroll, elements past the right screen edge, empty H1.
// usage: PREVIEW_THEME_ID=<id> node i18n.mjs [OUTDIR]  → OUTDIR/i18n/<lang>_<page>.jpg + i18n.md
import { chromium } from 'playwright';
import fs from 'fs';
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const PV = (process.env.PREVIEW_THEME_ID || '').trim();
const OUT = process.argv[2] || 'livecheck-out';
const LANGS = (process.env.I18N_LANGS || 'es,en,pt,fr,de,it,nl,el,hr,bg,pl,cs,hu,ro,sv,ru,uk,nb,tr,ar').split(',');
const PAGES = { home: '/', hub: '/collections/frenos' };
const ES_UI = ['Precio solo online', 'Añadir al carrito', 'Agregar al carrito', 'Envío gratis desde', 'País de envío', 'Ver todos', 'Agotado',
  'Tu carrito está vacío', 'Elige tu modelo', 'Buscar', 'Catálogo', 'Mi patinete', 'Recambios', 'Compatibles'];
// Words that are also correct Portuguese («Catálogo», «Ver todos», «Buscar»): not Spanish leftovers on /pt (21.12 false positive)
const PT_OK = new Set(['Ver todos', 'Catálogo', 'Buscar']);
const esUiFor = (l) => ES_UI.filter(w => !(l === 'pt' && PT_OK.has(w)));
if (process.argv.includes('--selftest')) {
  const ok = !esUiFor('pt').includes('Catálogo') && esUiFor('pt').includes('Agotado') && esUiFor('de').includes('Catálogo');
  console.log('I18N SELFTEST', ok ? 'OK' : 'FALLO'); process.exit(ok ? 0 : 1);
}
fs.mkdirSync(`${OUT}/i18n`, { recursive: true });
const errors = [];
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, userAgent: 'Mozilla/5.0 (compatible; mp-livecheck/1.1) Chrome' });  // 18.12: headless UA gets Cloudflare «Just a moment»
for (const l of LANGS) for (const [name, p] of Object.entries(PAGES)) {
  const page = await ctx.newPage(); const path = (l === 'es' ? '' : '/' + l) + p;
  try {
    await page.goto(BASE + path + (PV ? '?preview_theme_id=' + PV : ''), { waitUntil: 'load', timeout: 60000 });
    const rej = page.locator('button:has-text("Rechazar"), .shopify-pc__banner__btn-decline'); if (await rej.count()) await rej.first().click().catch(() => {});
    await page.evaluate(async () => { for (let y = 0; y < 5000; y += 500) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 80)); } window.scrollTo(0, 0); });
    await page.waitForTimeout(600);
    const r = await page.evaluate((ES) => {
      const out = []; const html = document.documentElement.outerHTML; const txt = document.body.innerText;
      if (/translation missing/i.test(html)) out.push('«translation missing»');
      if (/Liquid error/i.test(html)) out.push('«Liquid error»');
      const keys = txt.match(/\b(mpx\.[0-9a-f]{8}|mp\.[a-z_]{3,}\.[a-z_]{2,}|t:[a-z_]+\.[a-z_.]+)\b/g); if (keys) out.push('clave sin traducir: ' + [...new Set(keys)].slice(0, 4).join(', '));
      if (document.documentElement.lang && !document.documentElement.lang.startsWith('es')) for (const s of ES) if (txt.includes(s)) out.push(`texto en español «${s}»`);
      const W = document.documentElement.clientWidth;
      if (document.documentElement.scrollWidth > W + 1) out.push(`desplazamiento horizontal ${document.documentElement.scrollWidth}px`);
      for (const e of document.querySelectorAll('main *')) { const b = e.getBoundingClientRect(); const cs = getComputedStyle(e);
        if (b.width > 0 && b.height > 0 && cs.visibility !== 'hidden' && b.right > W + 1 && !e.closest('[class*="scroller"],[class*="slider"],slideshow-component,.mp-subtypes,[style*="overflow"]')) {
          let clipped = false; for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const o = getComputedStyle(a).overflowX; if (o === 'hidden' || o === 'auto' || o === 'scroll' || o === 'clip') { clipped = true; break; } }
          if (!clipped) { out.push(`sale de la pantalla: ${e.tagName.toLowerCase()}.${String(e.className).split(' ')[0]} «${(e.textContent || '').trim().slice(0, 30)}» ${Math.round(b.right)}px`); break; } } }
      const h1 = document.querySelector('h1'); if (!h1 || !h1.textContent.trim()) out.push('sin H1 visible');
      return out;
    }, esUiFor(l));
    const id = await page.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
    if (PV && id !== PV) r.push(`SCRIPT CIEGO: tema ${id || '(sin Shopify.theme)'} en vez de la copia ${PV}`);
    await page.addStyleTag({ content: 'html,body,.page-wrapper{height:auto!important;overflow:visible!important}#preview-bar-iframe,#PBarNextFrameWrapper,[id*="PBar"],[id*="preview-bar"],#shopify-pc__banner{display:none!important}' });
    await page.screenshot({ path: `${OUT}/i18n/${l}_${name}.jpg`, type: 'jpeg', quality: 45, fullPage: true, clip: { x: 0, y: 0, width: 390, height: 2600 } }).catch(() => {});
    for (const x of r) errors.push(`[${l}] ${path}: ${x}`);
  } catch (e) { errors.push(`[${l}] ${path}: no carga ${String(e).slice(0, 80)}`); }
  await page.close();
}
await browser.close();
const md = `## 20 idiomas 390px${PV ? ' copia ' + PV : ''} (${errors.length})\n` + errors.map(e => '- ' + e).join('\n') + `\nCapturas: i18n/<idioma>_{home,hub}.jpg\n`;
fs.writeFileSync(`${OUT}/i18n.md`, md); console.log(md);
process.exit(errors.length ? 1 : 0);

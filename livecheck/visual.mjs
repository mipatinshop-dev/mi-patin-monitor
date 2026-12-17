// Visual before/after: screenshots of key pages on the LIVE theme and on the COPY (PREVIEW_THEME_ID),
// pixel comparison (pixelmatch). Catches any unplanned change, not only known defects.
// usage: PREVIEW_THEME_ID=<id> node livecheck/visual.mjs [OUTDIR=/tmp/visual] [widths=390,1280,1920] [langs=es]
// Output: OUTDIR/<page>_<w>_{live,copy,diff}.png, OUTDIR/visual.json, OUTDIR/visual.md (changed pages + changed tiles).
// Not an error by itself: every changed tile must be an intended change (the shop thread / AI looks ONLY at those).
// Errors: page fails to load, SCRIPT CIEGO (copy not rendered by PREVIEW theme), page height jump > 25 %.
import { chromium } from 'playwright';
import fs from 'fs';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';
const BASE = process.env.STORE || 'https://tienda.mi-patin.es';
const PREVIEW = (process.env.PREVIEW_THEME_ID || '').trim();
if (!PREVIEW) { console.error('PREVIEW_THEME_ID requerido'); process.exit(2); }
const OUT = process.argv[2] || '/tmp/visual';
const WIDTHS = (process.argv[3] || '390,1280,1920').split(',').map(Number);
const LANGS = (process.argv[4] || 'es').split(',');
const PAGES = {
  home: '/', coleccion: '/collections/cargadores', modelo: '/collections/xiaomi-m365', modelo_tipo: '/collections/xiaomi-m365/tipo-ruedas',
  bicis: '/collections/bicicletas-electricas', producto: '/products/cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi',
  agotado: '/products/cargador-xiaomi-mi3-36v-1-3a-salida-41v-original', patinete: '/products/patinete-niu-kqi-100p-es-gy',
  buscar: '/search?q=casco', carrito: '/cart', blog: '/blogs/blog', articulo: '/blogs/blog/casco-luces-chaleco-patinete-electrico',
  envios: '/pages/envios', todas: '/collections',
};
const MAXH = 5000, TILE = 300, PCT = 0.3;
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch();
const CSS = `*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}
html,body,.page-wrapper{height:auto!important;overflow:visible!important}
#shopify-pc__banner,.shopify-pc__banner__dialog,#preview-bar-iframe,#PBarNextFrameWrapper{display:none!important}`;

async function shot(ctx, url, file, wantTheme) {
  const page = await ctx.newPage();
  const resp = await page.goto(url, { waitUntil: 'load', timeout: 60000 });
  if (resp && resp.status() >= 400) { await page.close(); throw new Error('HTTP ' + resp.status() + ' ' + url.replace(BASE, '')); }
  const rej = page.locator('button:has-text("Rechazar")');
  if (await rej.count()) await rej.first().click().catch(() => {});
  await page.addStyleTag({ content: CSS });
  await page.evaluate(async () => { for (let y = 0; y < 6000; y += 500) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } window.scrollTo(0, 0); });
  await page.waitForTimeout(800);
  // fixed bars (bottom tab bar, sticky add to cart, chat) would be painted in the middle of a full-page shot
  await page.evaluate(() => { for (const e of document.querySelectorAll('body *')) { const p = getComputedStyle(e).position; if (p === 'fixed') e.style.setProperty('visibility', 'hidden', 'important'); } });
  const id = await page.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
  const h = Math.min(MAXH, await page.evaluate(() => document.documentElement.scrollHeight));
  await page.screenshot({ path: file, clip: { x: 0, y: 0, width: page.viewportSize().width, height: h }, fullPage: true });
  await page.close();
  return { id, h, ok: !wantTheme || id === wantTheme };
}

const res = [], errors = [];
for (const w of WIDTHS) {
  // two contexts: live (no cookie) and copy (preview cookie set by the first ?preview_theme_id)
  const mk = () => browser.newContext({ viewport: { width: w, height: 900 }, locale: 'es-ES', deviceScaleFactor: 1,
    userAgent: 'Mozilla/5.0 (compatible; mp-livecheck/1.1) Chrome' });
  const live = await mk(), copy = await mk();
  let liveId = '';
  for (const loc of LANGS) {
    const prefix = loc === 'es' ? '' : '/' + loc;
    for (const [name, p] of Object.entries(PAGES)) {
      const key = `${name}${loc === 'es' ? '' : '-' + loc}_${w}`;
      try {
        const a = await shot(live, BASE + prefix + p, `${OUT}/${key}_live.png`, '');
        liveId ||= a.id;
        const b = await shot(copy, BASE + prefix + p + (p.includes('?') ? '&' : '?') + 'preview_theme_id=' + PREVIEW, `${OUT}/${key}_copy.png`, PREVIEW);
        if (!b.ok) { errors.push(`${key}: SCRIPT CIEGO: la copia se mostró con el tema ${b.id}, no ${PREVIEW}`); continue; }
        const A = PNG.sync.read(fs.readFileSync(`${OUT}/${key}_live.png`)), B = PNG.sync.read(fs.readFileSync(`${OUT}/${key}_copy.png`));
        const H = Math.min(A.height, B.height), W = Math.min(A.width, B.width);
        const crop = (img) => { const o = new PNG({ width: W, height: H }); PNG.bitblt(img, o, 0, 0, W, H, 0, 0); return o; };
        const a2 = crop(A), b2 = crop(B), d = new PNG({ width: W, height: H });
        const n = pixelmatch(a2.data, b2.data, d.data, W, H, { threshold: 0.1 });
        const pct = +(100 * n / (W * H)).toFixed(2);
        // changed tiles (rows of TILE px): which vertical zones changed
        const tiles = [];
        for (let y = 0; y < H; y += TILE) {
          let c = 0; const y2 = Math.min(H, y + TILE);
          for (let yy = y; yy < y2; yy++) for (let x = 0; x < W; x++) { const i = (yy * W + x) * 4; if (d.data[i] === 255 && d.data[i + 1] === 0) c++; }
          if (c / (W * (y2 - y)) > 0.005) tiles.push(`${y}-${y2}`);
        }
        if (pct > PCT) {
          // one picture to look at: live | copy | diff side by side
          const G = 10, C = new PNG({ width: W * 3 + G * 2, height: H }); C.data.fill(255);
          PNG.bitblt(a2, C, 0, 0, W, H, 0, 0); PNG.bitblt(b2, C, 0, 0, W, H, W + G, 0); PNG.bitblt(d, C, 0, 0, W, H, 2 * (W + G), 0);
          fs.writeFileSync(`${OUT}/${key}_cmp.png`, PNG.sync.write(C));
        }
        const hjump = Math.abs(A.height - B.height) / Math.max(A.height, 1);
        if (hjump > 0.25 && A.height < MAXH) errors.push(`${key}: altura de página ${A.height}px → ${B.height}px`);
        res.push({ key, url: prefix + p, pct, hLive: A.height, hCopy: B.height, tiles });
      } catch (e) { errors.push(`${key}: ${String(e).slice(0, 100)}`); }
    }
  }
  await live.close(); await copy.close();
}
await browser.close();
const changed = res.filter(r => r.pct > PCT);
const md = [`# Visual copia ${PREVIEW} vs tema publicado (${new Date().toISOString().slice(0, 16)} UTC)`,
  `Páginas: ${res.length} · cambiadas (> ${PCT} % de píxeles): ${changed.length} · errores: ${errors.length}`,
  `## Errores (${errors.length})`, ...errors.map(e => `- ${e}`),
  `## Cambios a revisar (${changed.length}): mirar SOLO estas páginas: <clave>_cmp.png = publicado | copia | diferencias en rojo`,
  ...changed.map(r => `- ${r.key} ${r.url}: ${r.pct} % · alto ${r.hLive}→${r.hCopy} · franjas ${r.tiles.slice(0, 12).join(', ')}`),
  `## Sin cambios (${res.length - changed.length})`, res.filter(r => r.pct <= PCT).map(r => r.key).join(', ')].join('\n') + '\n';
fs.writeFileSync(`${OUT}/visual.md`, md);
fs.writeFileSync(`${OUT}/visual.json`, JSON.stringify({ preview: PREVIEW, errors, res }, null, 1));
console.log(md);
process.exit(errors.length ? 1 : 0);

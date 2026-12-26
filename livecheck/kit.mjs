// kit.mjs — simula el constructor de kits (.mp-hk) en un navegador real: para cada hub y cada modelo de su lista
// elige el modelo y anota qué piezas ofrece cada fila. Escribe OUTDIR/kit.json; las reglas están en regress.py (kit_issues).
//   [PREVIEW=<id tema>] [KIT_HUBS=frenos,ruedas,cargadores,baterias-bms] [KIT_MAX=12] node kit.mjs OUTDIR
// Solo lectura: no añade nada al carrito. ~1 página por hub + 1 petición de colección por modelo.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2] || '.';
const BASE = (process.env.STORE || 'https://tienda.mi-patin.es').replace(/\/$/, '');
const PV = (process.env.PREVIEW || process.env.PREVIEW_THEME_ID || '').trim();
// 26.12: constructor de kits quitado a propósito (Alex 18.12): por defecto no hay hubs; KIT_HUBS=... solo si vuelve.
const HUBS = (process.env.KIT_HUBS || '').split(',').filter(Boolean);
if (!HUBS.length) { console.log('kit.mjs: sin constructor de kits (quitado a propósito), nada que comprobar'); process.exit(0); }
const MAX = parseInt(process.env.KIT_MAX || '12', 10);
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const res = { preview: PV || 'live', at: Math.floor(Date.now() / 1000), hubs: HUBS, sims: [], notes: [] };
let browser = null;
try {
  browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, locale: 'es-ES', userAgent: 'Mozilla/5.0 (compatible; mp-livecheck/1.1) Chrome' });  // 18.12: headless UA gets Cloudflare «Just a moment»
  // el kit recuerda el último modelo en localStorage (mpGar) y lo carga solo al abrir otro hub: se borra ANTES de cada página
  await ctx.addInitScript(() => { try { localStorage.removeItem('mpGar'); } catch (e) {} });
  const p = await ctx.newPage();
  if (PV) await p.goto(`${BASE}/?preview_theme_id=${PV}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  for (const hub of HUBS) {
    const r = await p.goto(`${BASE}/collections/${hub}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.waitForTimeout(1500);
    const tid = await p.evaluate(() => String((window.Shopify && Shopify.theme && Shopify.theme.id) || ''));
    if (!r || r.status() !== 200 || !tid || (PV && tid !== PV)) { res.error = `SCRIPT CIEGO: ${hub} HTTP ${r && r.status()} tema «${tid}»`; break; }
    const has = await p.locator('[data-mp-hk] [data-hk-model]').count();
    if (!has) { res.error = `SCRIPT CIEGO: ${hub} no tiene constructor de kit con selector de modelo`; break; }
    await p.evaluate(() => { try { localStorage.removeItem('mpGar'); } catch (e) {} });
    const cfg = await p.evaluate(() => { try { return JSON.parse(document.querySelector('[data-mp-hk] script[type="application/json"]').textContent); } catch (e) { return {}; } });
    if (!(cfg.slots || []).length) { res.error = `SCRIPT CIEGO: ${hub}: configuración del kit ilegible`; break; }
    const models = (await p.locator('[data-mp-hk] [data-hk-model] option').evaluateAll(o => o.map(x => [x.value, x.textContent.trim()]))).filter(m => m[0]).slice(0, MAX);
    for (const [value, text] of models) {
      await p.evaluate(() => { const l = document.querySelector('[data-mp-hk] [data-hk-list]'); if (l) l.innerHTML = '<i data-wait></i>'; });
      await p.locator('[data-mp-hk] [data-hk-model]').first().selectOption(value);
      let ok = false; await sleep(400);
      for (let i = 0; i < 40 && !ok; i++) { await sleep(500); ok = await p.evaluate(() => { const l = document.querySelector('[data-mp-hk] [data-hk-list]'); return !!l && !l.querySelector('[data-wait]') && l.children.length > 0; }); }
      const sim = await p.evaluate(() => {
        const box = document.querySelector('[data-mp-hk]');
        const rows = [...box.querySelectorAll('.mp-hk__row')].map(r => {
          const alt = r.querySelector('select.mp-hk__alt');
          const t = r.querySelector('.mp-hk__t');
          const opts = alt ? [...alt.options].filter(o => o.value !== '-1').map(o => o.textContent.trim()) : (t ? [t.textContent.trim()] : []);
          return { label: (r.querySelector('.mp-hk__chk span') || {}).textContent || '', checked: !!(r.querySelector('.mp-hk__chk input') || {}).checked, options: opts, sizes: [...r.querySelectorAll('.mp-hk__sz button')].map(x => x.textContent.trim()) };
        });
        return { rows, none: !!box.querySelector('.mp-hk__none'), warn: (box.querySelector('[data-hk-warn]') || {}).textContent || '' };
      });
      // lista del proveedor: cuántas piezas de cada hueco hay en la colección del modelo (el navegador ya la tiene en caché).
      // Un hueco vacío solo es fallo si aquí hay piezas; null = no se pudo leer (regress.py lo trata como script ciego).
      const ew = await p.evaluate(async ({ h, slots, cat }) => {
        const root = (window.Shopify && Shopify.routes && Shopify.routes.root) || '/';
        const all = [];
        try {
          for (let n = 1; n <= 4; n++) {
            const r = await fetch(`${root}collections/${h}/products.json?limit=250&page=${n}`);
            if (!r.ok) return null;
            const ps = (await r.json()).products || [];
            all.push(...ps);
            if (ps.length < 250) break;
          }
        } catch (e) { return null; }
        const out = {};
        for (const s of slots) {
          if (s.u) continue;
          const subs = String(s.s).split('|');
          out[String(s.l).toLowerCase()] = all.filter(q => { const tg = q.tags || []; return tg.includes('tipo:' + s.tp) && subs.some(x => tg.includes('sub:' + x)) && (cat.includes('bicicleta') || !tg.includes('catalogo:solo-ebike')); }).length;
        }
        return out;
      }, { h: value, slots: cfg.slots || [], cat: cfg.cat || '' });
      res.sims.push({ hub, model: value, modelText: text, loaded: ok, slots: (cfg.slots || []).map(s => ({ l: s.l, c: s.c, s: s.s })), ew, ...sim });
      if (!ok) res.notes.push(`${hub} ${value}: la lista no cargó en 20 s`);
      await sleep(700);
    }
  }
} catch (e) { res.error = String(e).slice(0, 200); }
if (browser) await browser.close();
if (!res.error && res.sims.some(s => !s.loaded)) res.error = `SCRIPT CIEGO: ${res.sims.filter(s => !s.loaded).length} modelos no cargaron (repetir)`;
if (!res.error && !res.sims.length) res.error = 'SCRIPT CIEGO: 0 simulaciones';
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(`${OUT}/kit.json`, JSON.stringify(res, null, 1));
console.log(`kit: ${res.sims.length} simulaciones${res.error ? ' — ' + res.error : ''}${res.notes.length ? ' — notas: ' + res.notes.join('; ') : ''}`);
process.exit(res.error ? 1 : 0);

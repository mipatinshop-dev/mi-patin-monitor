// country_sort: la lista de países (selector PC y móvil) va ordenada por el nombre en el idioma de la página
// (Shopify la ordena por el nombre inglés: ru uk pl cs bg el hr sv salían desordenados, 27.12).
// Uso: node country_sort_check.mjs THEME_ID [langs]
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T = process.argv[2], B = 'https://tienda.mi-patin.es';
if (!T) { console.log('uso: country_sort_check.mjs THEME_ID [langs]'); process.exit(2); }
const LANGS = (process.argv[3] || 'es,en,de,fr,it,pt,nl,pl,ru,uk,cs,hu,ro,bg,el,hr,sv').split(',');
const br = await chromium.launch(); const P = [];
for (const l of LANGS) {
  const ctx = await br.newContext({ userAgent: 'mp-gate/1.0', locale: 'es-ES', viewport: { width: 390, height: 800 }, isMobile: true }); const pg = await ctx.newPage();
  await pg.goto(`${B}${l === 'es' ? '' : '/' + l}/?preview_theme_id=${T}`, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(4500);
  const r = await pg.evaluate((lang) => { const col = new Intl.Collator(lang === 'pt' ? 'pt-PT' : lang);
    const strip = s => s.replace(/^[^\p{L}]+/u, '').replace(/\s*EUR.*$/, '').trim();
    const chk = a => { for (let i = 1; i < a.length; i++) if (col.compare(a[i - 1], a[i]) > 0) return `«${a[i - 1]}» antes de «${a[i]}»`; return ''; };
    const lists = new Map(); document.querySelectorAll('.localization-form__list-item .country').forEach(e => { const k = e.closest('ul') || document; if (!lists.has(k)) lists.set(k, []); lists.get(k).push(strip(e.textContent.trim())); });
    const li = [...lists.values()].flat(); const liBadAll = [...lists.values()].map(chk).find(x => x) || '';
    const sel = [...(document.querySelector('select[name=country_code]') || { options: [] }).options].map(o => strip(o.text));
    return { li: li.length, selN: sel.length, liBad: liBadAll, selBad: chk(sel) }; }, l);
  if (!r.li && !r.selN) P.push(`${l}: no se encontró lista de países`);
  if (r.liBad) P.push(`${l}: lista PC desordenada, ${r.liBad}`);
  if (r.selBad) P.push(`${l}: selector móvil desordenado, ${r.selBad}`);
  await ctx.close(); await new Promise(x => setTimeout(x, 3000));
}
await br.close();
console.log(`## Orden de países por idioma (${P.length})`); P.forEach(x => console.log('  ' + x)); process.exit(P.length ? 1 : 0);

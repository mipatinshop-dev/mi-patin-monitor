// blog_dates: fechas del blog con el mes en genitivo en ru uk pl cs hr el (F2, 27.12): «25 декабря 2026», no «25 декабрь 2026».
// Uso: node blog_dates_check.mjs THEME_ID
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T = process.argv[2], B = 'https://tienda.mi-patin.es';
if (!T) { console.log('uso: blog_dates_check.mjs THEME_ID'); process.exit(2); }
const G = {
  ru: 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря',
  uk: 'січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня',
  pl: 'stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia',
  cs: 'ledna února března dubna května června července srpna září října listopadu prosince',
  hr: 'siječnja veljače ožujka travnja svibnja lipnja srpnja kolovoza rujna listopada studenoga prosinca',
  el: 'Ιανουαρίου Φεβρουαρίου Μαρτίου Απριλίου Μαΐου Ιουνίου Ιουλίου Αυγούστου Σεπτεμβρίου Οκτωβρίου Νοεμβρίου Δεκεμβρίου',
};
const br = await chromium.launch(); const P = [];
for (const l of Object.keys(G)) {
  const ctx = await br.newContext({ userAgent: 'mp-gate/1.0', locale: 'es-ES' }); const pg = await ctx.newPage();
  await pg.goto(`${B}/${l}/blogs/blog?preview_theme_id=${T}`, { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(3500);
  const ts = await pg.evaluate(() => [...document.querySelectorAll('time')].map(t => t.textContent.trim()).filter(Boolean).slice(0, 6));
  if (!ts.length) P.push(`${l}: no se encontraron fechas en el blog`);
  const set = G[l].split(' ');
  for (const t of ts) if (!set.some(m => t.toLowerCase().includes(m.toLowerCase()))) P.push(`${l}: fecha sin mes en genitivo: «${t}»`);
  await ctx.close(); await new Promise(x => setTimeout(x, 3000));
}
await br.close();
console.log(`## Fechas del blog (${P.length})`); P.forEach(x => console.log('  ' + x)); process.exit(P.length ? 1 : 0);

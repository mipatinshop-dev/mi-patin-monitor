// 23.12 gate: landing on ?page=N must keep URL ?page=N and show page N products first (the theme's infinite scroll used to
// prepend page N-1 and rewrite the URL to ?page=N-1). usage: node pagination_check.mjs [preview_theme_id]. Exit 1 on problems.
// Selftest: on a theme with the old paginated-list.js it FAILS, on the fixed one it passes (23.12: live av FAIL 8/8, aw PASS).
import { chromium } from 'playwright';
const id = process.argv[2]; const q = id ? `&preview_theme_id=${id}` : '';
const CASES = [['/collections/cascos-chalecos', 3], ['/collections/cascos-chalecos', 5], ['/collections/all', 3], ['/en/collections/cascos-chalecos', 4]];
const probs = []; const br = await chromium.launch();
for (const w of [390, 1280]) for (const [path, n] of CASES) {
  const ctx = await br.newContext({ viewport: { width: w, height: 800 }, userAgent: 'Mozilla/5.0 (X11; Linux x86_64) Chrome/120 Safari/537.36', locale: 'es-ES' });
  try {
    const p = await ctx.newPage();
    await p.goto(`https://tienda.mi-patin.es${path}?page=${n}${q}`, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await p.waitForTimeout(6000);
    const r = await p.evaluate(() => { const cards = [...document.querySelectorAll('product-card')];
      const vis = cards.find(e => { const b = e.getBoundingClientRect(); return b.bottom > 0 && b.top < innerHeight; });
      const g = vis && vis.closest('[data-page]'); return { url: location.search, page: g ? g.dataset.page : null, count: cards.length }; });
    if (!r.count) probs.push(`pagination: SCRIPT CIEGO ${w}px ${path}?page=${n}: no product cards`);
    else if (!(r.url.includes('page=' + n) && String(r.page) === String(n))) probs.push(`pagination: ${w}px ${path}?page=${n} ends at ${r.url} showing page ${r.page} first`);
  } catch (e) { probs.push(`pagination: SCRIPT CIEGO ${w}px ${path}?page=${n}: ${String(e).slice(0, 60)}`); }
  await ctx.close();
}
await br.close(); console.log(probs.length ? probs.join('\n') : 'pagination: 0 problems'); process.exit(probs.length ? 1 : 0);

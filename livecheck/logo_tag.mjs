// 19.12 gate step: native «online shop» pill beside the logo. Usage: node logo_tag.mjs <themeId|live>
// Rules: every language except es shows .mp-lg-tag (non-empty), es shows none; at 1280 and 390 px the pill is inside the viewport,
// does not overlap the nav/icons/lang button, and the page has no sideways scroll caused by the header.
import { chromium } from 'playwright';
const id = process.argv[2] || 'live';
const langs = ['es','en','de','fr','it','pt','nl','pl','cs','hu','ro','sv','nb','el','hr','bg','ru','uk','tr','ar'];
const q = id === 'live' ? '' : `?preview_theme_id=${id}`;
const b = await chromium.launch(); const out = [];
for (const l of langs) for (const [w, tag] of [[1280, 'pc'], [390, 'tel']]) {
  const p = await b.newPage({ viewport: { width: w, height: 800 } });
  try {
    await p.goto(`https://tienda.mi-patin.es/${l === 'es' ? '' : l}${q}`, { waitUntil: 'domcontentloaded', timeout: 60000 }); await p.waitForTimeout(3500);
    const r = await p.evaluate(() => {
      const t = document.querySelector('header .mp-lg-tag'); if (!t) return { none: true, sw: document.documentElement.scrollWidth };
      const a = t.getBoundingClientRect(); const hit = [...document.querySelectorAll('header a, header button, header summary')].filter(e => !e.closest('.header-logo') && e.offsetParent !== null).filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.left < a.right && r.right > a.left && r.top < a.bottom && r.bottom > a.top; }).map(e => (e.textContent || e.getAttribute('aria-label') || e.tagName).trim().slice(0, 20));
      return { text: t.textContent.trim(), l: a.left, r: a.right, hit, sw: document.documentElement.scrollWidth, vw: innerWidth };
    });
    if (l === 'es') { if (!r.none) out.push(`${l} ${tag}: ES must not show the pill`); }
    else if (r.none) out.push(`${l} ${tag}: pill missing`);
    else { if (!r.text) out.push(`${l} ${tag}: empty pill`); if (r.r > r.vw || r.l < 0) out.push(`${l} ${tag}: pill outside viewport (${Math.round(r.l)}-${Math.round(r.r)})`); if (r.hit.length) out.push(`${l} ${tag}: pill overlaps ${r.hit.join(', ')}`); if (r.sw > r.vw + 1) out.push(`${l} ${tag}: sideways scroll ${r.sw}>${r.vw}`); }
  } catch (e) { out.push(`${l} ${tag}: load error ${e.message.slice(0, 60)}`); }
  await p.close();
}
await b.close(); console.log(out.length ? out.join('\n') : 'logo_tag: 0 problems'); process.exit(out.length ? 1 : 0);

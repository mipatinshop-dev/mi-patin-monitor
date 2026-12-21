// 21.12 gate (audit ak): no element wider than the 390 px screen outside scroll containers, home + 3 pages, 20 langs
import { chromium } from 'playwright';
const id = process.argv[2]; const q = id ? `?preview_theme_id=${id}` : '';
const L = ['', 'en','de','fr','it','pt','nl','pl','cs','hu','ro','sv','nb','el','bg','hr','tr','ru','uk','ar']; const P = ['', '/collections/cargadores', '/products/patinete-niu-kqi2-pro-es-gy'];
const probs = []; const br = await chromium.launch();
for (const l of L) { const ctx = await br.newContext({ viewport:{width:390,height:800}, isMobile:true, locale: l ? l + '-' + l.toUpperCase() : 'es-ES', userAgent:'mp-livecheck/1.1' }); const p = await ctx.newPage();
  for (const path of P) { try { await p.goto(`https://tienda.mi-patin.es${l ? '/' + l : ''}${path}${q}`, { waitUntil:'domcontentloaded', timeout:60000 }); await p.waitForTimeout(3500);
    const r = await p.evaluate(() => { const W = document.documentElement.clientWidth, out = []; for (const e of document.querySelectorAll('body *')) { const b = e.getBoundingClientRect(); if (b.width && b.right > W + 0.5 && getComputedStyle(e).position !== 'fixed' && !/visually-hidden|sr-only/.test(e.className.toString())) { let a = e.parentElement, hid = false; while (a && a !== document.body) { const cs = getComputedStyle(a); if (cs.overflowX !== 'visible' || cs.position === 'fixed') { hid = true; break; } a = a.parentElement; } if (!hid) out.push(e.tagName + '.' + e.className.toString().slice(0, 30) + ' ' + Math.round(b.right)); } } return { sw: document.documentElement.scrollWidth - W, out: out.slice(0, 3) }; });
    if (r.out.length || r.sw > 0) probs.push(`wide: ${l || 'es'}${path || '/'}: ${r.out.join(' | ') || 'scroll lateral ' + r.sw}`);
  } catch (e) { probs.push(`wide: SCRIPT CIEGO ${l}${path}: ${String(e).slice(0, 60)}`); } }
  await ctx.close(); }
await br.close(); console.log(probs.length ? probs.join('\n') : 'wide: 0 problems'); process.exit(probs.length ? 1 : 0);

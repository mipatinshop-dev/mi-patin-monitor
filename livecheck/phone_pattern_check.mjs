// 23.12 gate: contact form phone field must reject letters ("abc") and accept real numbers (+34 644 04 08 88, (+34) 644-040888).
// Pattern was a v-flag-unsafe regex that let "abc" through. usage: node phone_pattern_check.mjs [preview_theme_id]. Exit 1 on problems.
// Selftest: live av (old pattern) FAILS on "abc", aw (fixed) passes.
import { chromium } from 'playwright';
const id = process.argv[2]; const q = id ? `?preview_theme_id=${id}` : '';
const probs = []; const br = await chromium.launch();
for (const [w, path] of [[390, '/pages/contact'], [1280, '/pages/contact'], [390, '/en/pages/contact'], [1280, '/de/pages/contact']]) {
  const ctx = await br.newContext({ viewport: { width: w, height: 800 }, userAgent: 'Mozilla/5.0 (X11; Linux x86_64) Chrome/120 Safari/537.36', locale: 'es-ES' });
  try {
    const p = await ctx.newPage();
    await p.goto(`https://tienda.mi-patin.es${path}${q}`, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await p.waitForTimeout(4000);
    const r = await p.evaluate(() => { const i = document.querySelector('input[name="contact[phone]"]'); if (!i) return null;
      const t = v => { i.value = v; return i.checkValidity(); }; return { bad: t('abc'), ok1: t('+34 644 04 08 88'), ok2: t('(+34) 644-040888'), pat: i.pattern }; });
    if (!r) probs.push(`phone_pattern: SCRIPT CIEGO ${w}px ${path}: no phone input`);
    else if (r.bad || !r.ok1 || !r.ok2) probs.push(`phone_pattern: ${w}px ${path}: abc valid=${r.bad} +34..valid=${r.ok1} (+34)..valid=${r.ok2} pattern=${r.pat}`);
  } catch (e) { probs.push(`phone_pattern: SCRIPT CIEGO ${w}px ${path}: ${String(e).slice(0, 60)}`); }
  await ctx.close();
}
await br.close(); console.log(probs.length ? probs.join('\n') : 'phone_pattern: 0 problems'); process.exit(probs.length ? 1 : 0);

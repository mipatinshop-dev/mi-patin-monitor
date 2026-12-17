// Checks that every counter on mi-patin.es fires (GA4, Google Ads + 3 conversions, Meta pixel), before and after cookie consent.
// Tracking scripts load, but every beacon (hit) is aborted in the browser: no data reaches any account.
import { chromium } from 'playwright';
import fs from 'fs';
const BASE = 'https://mi-patin.es';
const PAGES = ['/', '/ru'];
const BEACON = /google-analytics\.com\/(g\/)?collect|analytics\.google\.com\/g\/collect|googleadservices\.com\/pagead\/conversion|google\.com\/pagead\/1p-|google\.[a-z.]+\/ccm\/|doubleclick\.net\/pagead|facebook\.com\/tr|facebook\.com\/privacy_sandbox|www\.facebook\.com/;
const kind = u => /collect/.test(u) && /tid=G-|G-RLPQ/.test(u) ? 'GA4' : /facebook\.com\/tr/.test(u) ? 'Meta:' + (u.match(/[?&]ev=([^&]+)/) || [])[1] : /conversion|1p-conv|ccm|pagead/.test(u) ? 'Ads:' + ((u.match(/label=([^&]+)/) || [])[1] || (u.match(/\/conversion\/(\d+)/)||[])[1] || 'pv') : 'other';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const browser = await chromium.launch({ channel: 'chrome' });
const out = [];
for (const [i, path] of PAGES.entries()) {
  if (i) await sleep(6000);
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'es-ES', timezoneId: 'Europe/Madrid' });
  const page = await ctx.newPage();
  let phase = 'before-consent'; const hits = []; const errors = [];
  const fb = []; page.on('request', q => { const u = q.url(); if (/facebook|fbcdn/.test(u)) fb.push(phase + ' ' + q.method() + ' ' + u.slice(0, 160)); });
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 150)));
  await page.route('**/*', r => { const u = r.request().url(); if (BEACON.test(u)) { hits.push(phase + ' ' + kind(u)); return r.abort('blockedbyclient'); } return r.continue(); });
  const res = { path };
  try {
    await page.goto(BASE + path, { waitUntil: 'load', timeout: 60000 }); await sleep(5000);
    phase = 'after-accept';
    const btn = await page.$('.t972__accept-btn'); res.banner = !!btn;
    if (btn) { await btn.click({ force: true }).catch(e => res.clickErr = String(e).slice(0, 80)); }
    await sleep(7000);
    // simulate clicks without leaving the page
    await page.evaluate(() => document.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); }));
    for (const [name, sel] of [['tel', 'a[href^="tel:"]'], ['wa', 'a[href*="wa.me"]']]) {
      phase = 'click-' + name;
      const ok = await page.evaluate(s => { const a = document.querySelector(s); if (!a) return false; a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); return true; }, sel);
      res[name + 'Link'] = ok; await sleep(3000);
    }
    phase = 'form-success';
    res.form = await page.evaluate(() => !!document.querySelector('form.t-form'));
    await page.evaluate(() => document.dispatchEvent(new Event('tildaform:aftersuccess'))); await sleep(3000);
    // reload: consent remembered?
    phase = 'reload'; await page.reload({ waitUntil: 'load' }); await sleep(6000);
    res.cookies = (await ctx.cookies()).map(c => c.name).filter(n => /tilda|_ga|_fbp|_gcl|cookie/i.test(n));
  } catch (e) { res.error = String(e.message).slice(0, 200); }
  res.hits = [...new Set(hits)]; res.fb = fb; res.fbq = await page.evaluate(() => typeof window.fbq + ' ' + (window.fbq && window.fbq.getState ? JSON.stringify(window.fbq.getState().pixels.map(p=>p.id)) : '')).catch(()=>''); res.errors = errors;
  out.push(res); console.log(JSON.stringify(res));
  await ctx.close();
}
await browser.close();
fs.mkdirSync('../tags-check-out', { recursive: true });
fs.writeFileSync('../tags-check-out/tags.json', JSON.stringify(out, null, 1));

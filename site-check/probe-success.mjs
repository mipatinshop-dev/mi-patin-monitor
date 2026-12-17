// Shows the Tilda "thank you" window WITHOUT sending anything: every POST is answered locally with a fake success,
// so no lead can ever leave the browser. Base page vs page with a CSS snippet (copy, nothing published).
import { chromium } from 'playwright';
import fs from 'fs';
const BASE = 'https://mi-patin.es', OUT = (process.env.OUT || '../site-check-out') + '/probe';
const PAGES = (process.env.PROBE_PAGES || '/ua,/,/fr/contact').split(',');
const SNIP = process.env.PROBE_CSS ? fs.readFileSync(process.env.PROBE_CSS, 'utf8') : fs.readFileSync('lab/c-success-popup.html', 'utf8');
const HIDE_BANNER = '<style>.t972{display:none!important}</style>';
const BLOCK = /googletagmanager\.com|google-analytics\.com|analytics\.google\.com|googleadservices\.com|doubleclick\.net|google\.com\/(pagead|ccm)|googlesyndication\.com|connect\.facebook\.net|facebook\.com\/tr/;
const sleep = ms => new Promise(r => setTimeout(r, ms));
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: process.env.CHANNEL === 'none' ? undefined : (process.env.CHANNEL || 'chrome') });
const log = [];
let n = 0;
for (const vp of [{ width: 390, height: 844, tag: 'm' }, { width: 1280, height: 800, tag: 'd' }])
  for (const path of PAGES) for (const variant of ['base', 'site']) {
    if (vp.tag === 'd' && path !== '/') continue;
    if (n++) await sleep(7000);
    const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, timezoneId: 'Europe/Madrid' });
    const page = await ctx.newPage();
    const posts = [];
    await page.route('**/*', async route => {
      const q = route.request(), u = q.url();
      if (q.method() === 'POST') { posts.push(u.slice(0, 80)); return route.fulfill({ status: 200, contentType: 'application/json', body: '{"message":"OK","results":["6088935:0:0"]}' }); }
      if (BLOCK.test(u)) return route.abort('blockedbyclient');
      if (q.resourceType() === 'document' && u.startsWith(BASE)) {
        const resp = await route.fetch(); let html = await resp.text();
        html = html.replace('</head>', HIDE_BANNER + (variant === 'site' ? SNIP : '') + '</head>');
        return route.fulfill({ response: resp, body: html });
      }
      return route.continue();
    });
    const r = { path, variant, vp: vp.tag };
    try {
      await page.goto(BASE + path, { waitUntil: 'load', timeout: 60000 });
      await sleep(3000);
      r.api = await page.evaluate(() => window.tildaForm ? Object.keys(window.tildaForm).join(',') : 'no tildaForm');

      // Show Tilda's own thank-you window directly (no submit, no network): tildaForm.showSuccessPopupNew(form, text)
      r.how = await page.evaluate(() => {
        const f = document.querySelector('form.t-form'); if (!f) return 'no form';
        const msg = f.getAttribute('data-success-message') || '';
        try { window.tildaForm.showSuccessPopupNew(f, msg); return 'showSuccessPopupNew(msg=' + msg.slice(0, 40) + ')'; } catch (e) { return 'failed: ' + e.message; }
      });
      await sleep(2500);
      r.posts = posts; r.popupVisible = await page.evaluate(() => { const w = document.querySelector('.t-form-success-popup__wrapper'); return !!w && w.getBoundingClientRect().height > 50 && getComputedStyle(document.querySelector('.t-form-success-popup')).display !== 'none'; });
      r.html = await page.evaluate(() => { const p = document.querySelector('.t-form-success-popup'); return p ? p.outerHTML.replace(/\s+/g, ' ').slice(0, 2500) : 'NO POPUP'; });
      r.styles = await page.evaluate(() => [...document.querySelectorAll('.t-form-success-popup *')].slice(0, 14).map(e => { const c = getComputedStyle(e); return `${e.tagName}.${String(e.className).slice(0, 50)} color=${c.color} bg=${c.backgroundColor} font=${c.fontFamily.slice(0, 20)} ${c.fontSize}/${c.fontWeight} radius=${c.borderRadius} h=${Math.round(e.getBoundingClientRect().height)}`; }));
      await page.screenshot({ path: `${OUT}/${vp.tag}-${path.replace(/[^a-z0-9]+/gi, '_')}-${variant}.jpg`, quality: 60, type: 'jpeg' });
    } catch (e) { r.error = String(e.message || e).slice(0, 200); }
    log.push(r); console.log(JSON.stringify({ path, variant, vp: vp.tag, how: r.how, posts: r.posts, error: r.error }));
    await ctx.close();
  }
// Tilda's own CSS rules for the window (to know what we override)
try { const t = await (await fetch('https://static.tildacdn.net/css/tilda-forms-1.0.min.css')).text(); fs.writeFileSync(OUT + '/tilda-success-css.txt', (t.match(/[^}]*success-popup[^}]*\}/g) || []).join('\n')); } catch (e) {}
await browser.close();
fs.writeFileSync(OUT + '/probe.json', JSON.stringify(log, null, 1));

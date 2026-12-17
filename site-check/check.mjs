// Real-browser check of the live workshop site (mi-patin.es) as a visitor sees it.
// Gentle: one page load every GAP ms (Tilda blocks IPs that crawl fast).
// Optional "copy" test: SITEHEAD_FILE=<file> replaces our shared site-HEAD scripts in the
// downloaded HTML before the browser renders it (nothing is published) - see README.md.
import { chromium } from 'playwright';
import fs from 'fs';

const BASE = process.env.BASE || 'https://mi-patin.es';
const OUT = process.env.OUT || '../site-check-out';
const GAP = +(process.env.GAP || 7000);
const PAGES = (process.env.PAGES || (fs.existsSync('pages.txt') ? fs.readFileSync('pages.txt', 'utf8').trim().split(/\s+/).join(',') : '') ||
  '/,/en,/ru,/ua,/fr,/contacto,/fr/contact,/ua/kontakty,/taller-azorin,/en/scooter-repair-torrevieja,' +
  '/reparacion-patinetes-xiaomi,/blog,/ru/blog/elektrosamokat-ne-zaryazhaetsya,/fr/questions-frequentes,' +
  '/politica-de-privacidad,/no-existe-' + Date.now()).split(',');

const LANG = {
  es: { html: 'es', banner: 'Usamos cookies', chip: /Abierto|Cerrado|festivo/, cc: 'ES', code: '+34', accept: /Aceptar/i },
  en: { html: 'en', banner: 'We use cookies', chip: /Open|Closed|holiday/, cc: 'GB', code: '+44', accept: /Accept/i },
  ru: { html: 'ru', banner: 'Мы используем cookies', chip: /Открыто|Закрыто|праздник/, cc: 'RU', code: '+7', accept: /Принять/i },
  ua: { html: 'uk', banner: 'Ми використовуємо cookies', chip: /Відчинено|Зачинено|свято/, cc: 'UA', code: '+380', accept: /Прийняти/i },
  fr: { html: 'fr', banner: 'Nous utilisons des cookies', chip: /Ouvert|Fermé|férié/, cc: 'FR', code: '+33', accept: /Accepter/i },
};
const langOf = p => (p.match(/^\/(en|ru|ua|fr)(\/|$)/) || [, 'es'])[1];
// Tracking hosts are aborted so the test never sends a hit or a conversion to Google/Meta.
const BLOCK = /googletagmanager\.com|google-analytics\.com|analytics\.google\.com|googleadservices\.com|doubleclick\.net|google\.com\/(pagead|ccm)|googlesyndication\.com|connect\.facebook\.net|facebook\.com\/tr/;
const CM_DENIED = /gtag\('consent',\s*'default',\s*\{(?=[^}]*'ad_storage':\s*'denied')(?=[^}]*'ad_user_data':\s*'denied')(?=[^}]*'ad_personalization':\s*'denied')(?=[^}]*'analytics_storage':\s*'denied')/;
const CONV = { tel: 'AW-332467108/Z_ctCJSmo80dEKSXxJ4B', wa: 'AW-332467108/HWTqCP7fnscdEKSXxJ4B' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
// After the Tienda opening publication create site-check/tienda-open.txt: then every page must link to the shop.
const TIENDA_OPEN = process.env.TIENDA_OPEN === '1' || fs.existsSync('tienda-open.txt');

let headSwap = null;
if (process.env.SITEHEAD_FILE) headSwap = fs.readFileSync(process.env.SITEHEAD_FILE, 'utf8');

fs.mkdirSync(OUT + '/shots', { recursive: true });
const browser = await chromium.launch({ channel: process.env.CHANNEL === 'none' ? undefined : (process.env.CHANNEL || 'chrome') });
const results = [];

for (const [i, path] of PAGES.entries()) {
  if (i) await sleep(GAP);
  const l = langOf(path), L = LANG[l];
  const is404 = path.startsWith('/no-existe-');
  const r = { path, lang: l, problems: [], notes: [] };
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: L.html === 'uk' ? 'uk-UA' : L.html, timezoneId: 'Europe/Madrid' });
  const page = await ctx.newPage();
  const tracking = [];
  await page.route('**/*', async route => {
    const u = route.request().url();
    if (BLOCK.test(u)) { tracking.push(u.slice(0, 90)); return route.abort('blockedbyclient'); }
    if (headSwap && route.request().resourceType() === 'document' && u.startsWith(BASE)) {
      const resp = await route.fetch();
      let html = await resp.text();
      const a = html.indexOf('<!--MP-SHARED-BEGIN-->'), b = html.indexOf('<!--MP-SHARED-END-->');
      if (a < 0 || b < 0) r.problems.push('copy test: shared-code markers not found in live HTML');
      else html = html.slice(0, a) + headSwap + html.slice(b + '<!--MP-SHARED-END-->'.length);
      return route.fulfill({ response: resp, body: html });
    }
    return route.continue();
  });
  page.on('console', m => { const t = m.text(); if (m.type() === 'error' && !/BLOCKED_BY_CLIENT/.test(t) && !(is404 && /status of 404/.test(t))) r.problems.push('console: ' + t.slice(0, 200)); });
  page.on('pageerror', e => r.problems.push('js error: ' + String(e.message || e).slice(0, 200)));
  page.on('response', resp => { const s = resp.status(); if (s >= 400 && !(is404 && resp.request().resourceType() === 'document')) r.problems.push(`HTTP ${s}: ${resp.url().slice(0, 120)}`); });
  page.on('requestfailed', q => { const f = q.failure() && q.failure().errorText; if (f && !/BLOCKED_BY_CLIENT|blockedbyclient|ERR_ABORTED/i.test(f)) r.problems.push(`failed: ${q.url().slice(0, 120)} (${f})`); });
  await page.addInitScript(() => { window.__ls = []; try { new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) window.__ls.push({ v: +e.value.toFixed(4), t: Math.round(e.startTime), src: (e.sources || []).map(s => s.node ? (s.node.nodeType === 1 ? s.node.tagName + '.' + String(s.node.className).slice(0, 50) : '#text:' + String(s.node.textContent).trim().slice(0, 30)) + ' ' + Math.round(s.previousRect.y) + '>' + Math.round(s.currentRect.y) : '?') }); })).observe({ type: 'layout-shift', buffered: true }); } catch (e) {} });
  try {
    const resp = await page.goto(BASE + path, { waitUntil: 'load', timeout: 60000 });
    r.status = resp ? resp.status() : 0;
    if (is404 ? r.status !== 404 : r.status !== 200) r.problems.push('status ' + r.status);
    await sleep(2500);
    const ls = await page.evaluate(() => window.__ls || []);
    r.cls = +ls.reduce((a, e) => a + e.v, 0).toFixed(3); r.shifts = ls.sort((a, b) => b.v - a.v).slice(0, 4);
    if (r.cls > 0.1) r.notes.push('layout shift while loading ' + r.cls + ': ' + r.shifts.map(e => e.v + ' ' + e.src.join(' + ')).join(' || ').slice(0, 300));
    // scroll through the page so lazy images load, then back to top
    await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 150)); } scrollTo(0, 0); });
    await sleep(1500);
    const d = await page.evaluate(() => {
      const vis = el => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
      const q = s => document.querySelector(s);
      const imgs = [...document.images].filter(im => im.currentSrc && !im.currentSrc.startsWith('data:') && im.complete && im.naturalWidth === 0).map(im => im.currentSrc.slice(0, 110));
      const banner = [...document.querySelectorAll('.t972')].find(vis);
      const mpx = q('.mpx'); const chip = q('.mpx .wk-st') && mpx ? [mpx.innerText.split('\n').filter(t => /·/.test(t) && /\d:\d\d|festiv|holiday|праздник|свято|férié/i.test(t)).slice(0, 2).join(' / ') || '(no status line)'] : [];
      const tel = q('input[type=tel]');
      const wide = [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 && vis(e)).slice(0, 3).map(e => e.tagName + '.' + String(e.className).slice(0, 40));
      return {
        title: document.title, desc: (q('meta[name=description]') || {}).content || '', canonical: (q('link[rel=canonical]') || {}).href || '',
        hreflang: document.querySelectorAll('link[rel=alternate][hreflang]').length, ogimg: !!q('meta[property="og:image"]'),
        htmlLang: document.documentElement.lang, imgs, bannerText: banner ? banner.innerText.slice(0, 160) : null,
        chip, tel: tel ? { cc: tel.getAttribute('data-phonemask-maskcountry'), around: (tel.closest('.t-input-block') || tel.parentNode).innerText + ' ' + tel.value + ' ' + tel.placeholder } : null,
        overflow: document.documentElement.scrollWidth - innerWidth, wide,
        shopLink: !!q('a[href*="tienda.mi-patin.es"]'), h1: [...document.querySelectorAll('h1')].length,
      };
    });
    Object.assign(r, { title: d.title, hreflang: d.hreflang, chip: d.chip, tel: d.tel, banner: d.bannerText });
    if (!is404) {
      if (!d.title) r.problems.push('no <title>');
      if (!d.desc) r.problems.push('no meta description');
      if (!d.canonical) r.problems.push('no canonical');
      if (d.hreflang < 5 && !path.startsWith('/politica')) r.problems.push('hreflang links: ' + d.hreflang);
      if (!d.ogimg) r.problems.push('no og:image');
      if (d.h1 !== 1 && !path.startsWith('/politica')) r.notes.push('h1 count ' + d.h1);
    }
    if (d.htmlLang !== L.html && !path.startsWith('/politica') && !is404) r.problems.push(`html lang "${d.htmlLang}" (expected ${L.html})`);
    d.imgs.forEach(u => r.problems.push('broken image: ' + u));
    if (!d.bannerText) r.problems.push('cookie banner not visible');
    else if (!d.bannerText.includes(L.banner) && !is404 && !path.startsWith('/politica')) r.problems.push('cookie banner language: ' + d.bannerText.slice(0, 60));
    if (d.chip.length) d.chip.forEach(t => { if (!L.chip.test(t)) r.problems.push('status text: ' + t.slice(0, 60)); });
    if (d.tel && !d.tel.around.includes(L.code)) r.problems.push('phone field does not start with ' + L.code + ': ' + d.tel.around.replace(/\s+/g, ' ').slice(0, 60));
    if (d.overflow > 1) r.problems.push(`mobile: page ${d.overflow}px wider than screen (${d.wide.join(', ')})`);
    if (TIENDA_OPEN ? !d.shopLink : d.shopLink) r.problems.push(TIENDA_OPEN ? 'no link to the shop (it is open: site-check/tienda-open.txt)' : 'active link to the shop (must be "Próximamente" only)');
    if (tracking.length) {
      // Since fix8 (16.12, approved by Alex) the site uses Google Consent Mode v2: gtag.js loads before consent with every
      // signal denied (cookieless pings). That is expected; any other tracker before consent is still a problem.
      const cm = CM_DENIED.test(await page.content());
      const other = tracking.filter(u => !(cm && /googletagmanager\.com\/gtag\/js/.test(u)));
      if (other.length) r.problems.push('tracking before consent: ' + other[0]);
      else r.notes.push('Google tag before consent with Consent Mode v2 all denied (expected)');
    }
    const n = String(i).padStart(2, '0') + path.replace(/[^a-z0-9]+/gi, '_').slice(0, 50);
    await page.screenshot({ path: `${OUT}/shots/${n}-m.jpg`, fullPage: true, quality: 45, type: 'jpeg' });
    await page.setViewportSize({ width: 1280, height: 800 });
    await sleep(800);
    const ov = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (ov > 1) r.problems.push(`desktop: page ${ov}px wider than screen`);
    await page.screenshot({ path: `${OUT}/shots/${n}-d.jpg`, quality: 45, type: 'jpeg' });
    // Consent + conversions (no hit leaves the browser: tracking hosts are aborted).
    if (path === '/' || path === '/fr') {
      const btn = page.locator('.t972 button, .t972 a, .t972 [role=button]').filter({ hasText: L.accept }).first();
      if (await btn.count() && await btn.isVisible()) {
        await btn.click({ timeout: 5000 }); await sleep(1500);
        r.afterConsent = tracking.length ? 'tags requested (blocked in test): ' + tracking.length : 'no tag requested';
        await page.evaluate(() => { addEventListener('click', e => e.preventDefault(), true); });
        for (const [k, sel] of [['tel', 'a[href^="tel:"]'], ['wa', 'a[href*="wa.me"]']]) {
          await page.evaluate(s => { const a = document.querySelector(s); if (a) a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); }, sel);
        }
        const dl = await page.evaluate(() => JSON.stringify((window.dataLayer || []).map(x => { try { return Array.from(x); } catch (e) { return x; } })));
        for (const [k, label] of Object.entries(CONV)) if (!dl.includes(label)) r.problems.push(`conversion "${k}" not sent after consent`); else r.notes.push(`conversion "${k}" OK`);
      } else r.problems.push('accept button not visible in cookie banner');
    }
  } catch (e) { r.problems.push('load failed: ' + String(e.message || e).slice(0, 160)); }
  results.push(r);
  console.log((r.problems.length ? 'BAD ' : 'OK  ') + path + (r.problems.length ? '  ' + r.problems.join(' | ') : '') + (r.notes.length ? '  [' + r.notes.join('; ') + ']' : ''));
  await ctx.close();
}
await browser.close();
fs.writeFileSync(OUT + '/report.json', JSON.stringify(results, null, 1));
const bad = results.filter(r => r.problems.length);
fs.writeFileSync(OUT + '/summary.md', `# site-check ${new Date().toISOString()}${headSwap ? ' (COPY TEST: ' + process.env.SITEHEAD_FILE + ')' : ''}\n\n` +
  results.map(r => `- ${r.problems.length ? '**BAD**' : 'OK'} ${r.path}${r.problems.length ? ': ' + r.problems.join(' | ') : ''}${r.notes.length ? ' _(' + r.notes.join('; ') + ')_' : ''}`).join('\n') + '\n');
console.log(`\n${results.length - bad.length}/${results.length} pages without problems`);
process.exitCode = bad.length ? 1 : 0;

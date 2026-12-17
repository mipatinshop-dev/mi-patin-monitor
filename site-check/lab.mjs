// Lab test of a site-HEAD change on a COPY of live pages (nothing is published):
// each page is loaded as it is now ("base") and with the snippet inserted before </head>,
// on a throttled mobile (like Lighthouse: 150 ms RTT, 1.6 Mbps, CPU x4). Measures layout shift (CLS),
// LCP, JS/console errors and whether the cookie banner is still shown.
import { chromium } from 'playwright';
import fs from 'fs';
const BASE = 'https://mi-patin.es', OUT = process.env.OUT || '../site-check-out', GAP = 7000;
const PAGES = (process.env.LAB_PAGES || '/,/taller-azorin,/ru/blog/elektrosamokat-ne-zaryazhaetsya').split(',');
const VAR = [['base', ''], ...(process.env.LAB_VARIANTS || 'lab/a-banner-font.html,lab/b-plus-hero.html').split(',').map(f => [f.replace(/^.*\//, '').replace(/\.html$/, ''), fs.readFileSync(f, 'utf8')])];
const BLOCK = /googletagmanager\.com|google-analytics\.com|analytics\.google\.com|googleadservices\.com|doubleclick\.net|google\.com\/(pagead|ccm)|googlesyndication\.com|connect\.facebook\.net|facebook\.com\/tr/;
const sleep = ms => new Promise(r => setTimeout(r, ms));
fs.mkdirSync(OUT + '/shots', { recursive: true });
const browser = await chromium.launch({ channel: process.env.CHANNEL === 'none' ? undefined : (process.env.CHANNEL || 'chrome') });
const rows = [];
let n = 0;
for (const path of PAGES) for (const [name, add] of VAR) {
  if (n++) await sleep(GAP);
  const ctx = await browser.newContext({ viewport: { width: 412, height: 823 }, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true, locale: 'es-ES', timezoneId: 'Europe/Madrid' });
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8 });
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  const errs = [];
  page.on('console', m => { const t = m.text(); if (m.type() === 'error' && !/BLOCKED_BY_CLIENT/.test(t)) errs.push(t.slice(0, 140)); });
  page.on('pageerror', e => errs.push('js: ' + String(e.message || e).slice(0, 140)));
  await page.route('**/*', async route => {
    const u = route.request().url();
    if (BLOCK.test(u)) return route.abort('blockedbyclient');
    if (route.request().resourceType() === 'document' && u.startsWith(BASE)) {
      const resp = await route.fetch(); let html = await resp.text();
      if (add) html = html.replace('</head>', add + '</head>');
      return route.fulfill({ response: resp, body: html });
    }
    return route.continue();
  });
  await page.addInitScript(() => {
    window.__ls = []; window.__lcp = null;
    const d = n => !n ? '?' : n.nodeType === 1 ? n.tagName + '.' + String(n.className).slice(0, 40) : '#text';
    new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) window.__ls.push({ v: e.value, t: Math.round(e.startTime), src: (e.sources || []).map(s => d(s.node)).join('+').slice(0, 90) }); })).observe({ type: 'layout-shift', buffered: true });
    new PerformanceObserver(l => { const e = l.getEntries().pop(); window.__lcp = { t: Math.round(e.startTime), el: d(e.element), url: (e.url || '').slice(-40) }; }).observe({ type: 'largest-contentful-paint', buffered: true });
  });
  const r = { path, variant: name };
  try {
    await page.goto(BASE + path, { waitUntil: 'load', timeout: 90000 });
    await sleep(7000);
    const m = await page.evaluate(() => {
      const b = document.querySelector('#allrecords .t972'); const cs = b && getComputedStyle(b);
      const vis = !!b && cs.visibility === 'visible' && [...b.querySelectorAll('*')].some(e => e.getBoundingClientRect().height > 20 && getComputedStyle(e).visibility === 'visible');
      return { cls: window.__ls.reduce((a, e) => a + e.v, 0), shifts: window.__ls.sort((a, b) => b.v - a.v).slice(0, 2), lcp: window.__lcp, banner: vis,
        heroPreloadUsed: performance.getEntriesByType('resource').filter(e => /2024-08-23_153302/.test(e.name)).map(e => Math.round(e.startTime)) };
    });
    Object.assign(r, { cls: +m.cls.toFixed(3), lcp: m.lcp, shifts: m.shifts, banner: m.banner, hero: m.heroPreloadUsed, errs: [...new Set(errs)].slice(0, 3) });
    if (name !== 'base') await page.screenshot({ path: `${OUT}/shots/lab-${path.replace(/[^a-z0-9]+/gi, '_')}-${name}.jpg`, quality: 50, type: 'jpeg' });
  } catch (e) { r.error = String(e.message || e).slice(0, 160); }
  rows.push(r);
  console.log(JSON.stringify(r));
  await ctx.close();
}
await browser.close();
fs.writeFileSync(OUT + '/lab.json', JSON.stringify(rows, null, 1));
fs.writeFileSync(OUT + '/lab.md', '# Lab: site-HEAD change tested on a copy (throttled mobile)\n\n| page | variant | CLS | LCP ms (element) | hero image requested at ms | banner shown | errors |\n|---|---|---|---|---|---|---|\n' +
  rows.map(r => r.error ? `| ${r.path} | ${r.variant} | ERROR ${r.error} ||||` : `| ${r.path} | ${r.variant} | ${r.cls} | ${r.lcp ? r.lcp.t + ' (' + r.lcp.el + ' ' + r.lcp.url + ')' : '-'} | ${r.hero.join(', ') || '-'} | ${r.banner ? 'yes' : 'NO'} | ${r.errs.join(' / ') || '-'} |`).join('\n') + '\n');

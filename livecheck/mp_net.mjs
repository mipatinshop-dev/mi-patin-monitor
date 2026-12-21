// mp_net.mjs — network layer for EVERY browser script of the gate (21.12.2026, weekly optimisation).
//
// Why: from the project containers headless Chromium asking the shop directly gets Cloudflare's «Just a moment» challenge or
// HTTP 429 after a few page loads; the scripts then looked at a challenge page and reported «SCRIPT CIEGO», «HTTP 429»,
// «sin Shopify.theme», empty search results, missing forms… Since 18.12 about half of the 200+ «problems» of every gate
// were this, the verdict was never «GATE OK» and real findings drowned.
//
// What it does (no script has to change): loaded with  NODE_OPTIONS="--import <this file>"  it patches playwright so that
// in every browser context the documents and XHR/fetch calls to the shop are fetched by Node (route.fetch: not Chromium's
// network stack, so no challenge), one at a time and paced for ALL browser processes of this container, and a 429 / 5xx /
// challenge answer is retried with a growing wait instead of being shown to the script. Static files (/cdn/, images, fonts),
// the checkout and other hosts are left to the browser.
//
//   MP_NET=0            switch off (old behaviour)
//   MP_NET_PACE_MS=700  minimum gap between two shop requests of all browser processes
//   MP_NET_TRIES=5      attempts per request (waits 10, 20, 40, 60 s)
//   MP_NET_LOG=<file>   one line per retry / failure (gate.sh sets it: <out>/mp_net.log)
//   node mp_net.mjs --selftest   offline test with a local server: challenge and 429 are retried, a real 404 is passed on
import fs from 'fs';
import http from 'http';
import { chromium, firefox, webkit } from 'playwright';

const HOSTS = new Set((process.env.MP_NET_HOSTS || 'tienda.mi-patin.es,mi-patin-tienda.myshopify.com').split(','));
const PACE = Number(process.env.MP_NET_PACE_MS || 700);
const TRIES = Number(process.env.MP_NET_TRIES || 5);
const WAITS = (process.env.MP_NET_WAITS || '10,20,40,60').split(',').map(Number);   // seconds
const LOG = process.env.MP_NET_LOG || '';
const STAMP = process.env.MP_NET_STAMP || '/tmp/mp-net.stamp';
const STATIC = /\.(css|js|mjs|map|png|jpe?g|webp|avif|gif|svg|ico|woff2?|ttf|otf|mp4|webm)$/i;
const SKIP = /^\/(cdn|cdn-cgi|checkouts|cart\/c|wpm|web-pixels|\.well-known)(\/|$)/;

const sleep = ms => new Promise(r => setTimeout(r, ms));
const log = s => { if (LOG) try { fs.appendFileSync(LOG, `${new Date().toISOString().slice(11, 19)} ${s}\n`); } catch {} };

// one shop request at a time for all browser processes of the container: a directory is the mutex, a file keeps the time of
// the last request. A lock older than 90 s belongs to a dead process and is removed.
async function pace() {
  const lock = STAMP + '.lock';
  for (let i = 0; i < 600; i++) {
    try { fs.mkdirSync(lock); break; } catch {
      try { if (Date.now() - fs.statSync(lock).mtimeMs > 90000) fs.rmdirSync(lock); } catch {}
      await sleep(50 + Math.random() * 100);
    }
  }
  try {
    let last = 0; try { last = Number(fs.readFileSync(STAMP, 'utf8')) || 0; } catch {}
    const w = last + PACE - Date.now();
    if (w > 0) await sleep(Math.min(w, PACE));
    fs.writeFileSync(STAMP, String(Date.now()));
  } finally { try { fs.rmdirSync(lock); } catch {} }
}

export function isChallenge(status, headers, bodyStart) {
  if (status === 429 || status === 502 || status === 503 || status === 520 || status === 525) return true;
  if (headers && headers['cf-mitigated']) return true;
  return !!bodyStart && /<title>\s*Just a moment|challenges\.cloudflare\.com\/|cf-browser-verification|id="challenge-/i.test(bodyStart);
}

export function shouldRoute(url, resourceType) {
  let u; try { u = new URL(url); } catch { return false; }
  if (!HOSTS.has(u.hostname)) return false;
  if (SKIP.test(u.pathname) || STATIC.test(u.pathname)) return false;
  return ['document', 'xhr', 'fetch', 'other'].includes(resourceType);
}

async function handler(route) {
  const req = route.request();
  if (!shouldRoute(req.url(), req.resourceType())) return route.fallback();
  const path = (() => { const u = new URL(req.url()); return u.pathname + u.search; })();
  for (let i = 0; i < TRIES; i++) {
    await pace();
    let resp, err = '';
    try { resp = await route.fetch({ maxRedirects: 0, timeout: 45000 }); } catch (e) { err = String(e.message || e).split('\n')[0]; }
    if (resp) {
      let start = '';
      const ct = resp.headers()['content-type'] || '';
      if (resp.status() === 403 || /html/.test(ct)) { try { start = (await resp.text()).slice(0, 3000); } catch {} }
      const bad = isChallenge(resp.status(), resp.headers(), resp.status() === 200 && !/Just a moment/i.test(start) ? '' : start);
      if (!bad) { try { return await route.fulfill({ response: resp }); } catch { return; } }
      err = `HTTP ${resp.status()}${/Just a moment/i.test(start) ? ' challenge' : ''}`;
    }
    if (/Target (page|closed)|has been closed|context disposed|Route is already handled/i.test(err)) return;   // page went away meanwhile
    if (i === TRIES - 1) {
      log(`FALLO ${req.method()} ${path}: ${err} tras ${TRIES} intentos`);
      if (resp) { try { return await route.fulfill({ response: resp }); } catch { return; } }
      try { return await route.abort('failed'); } catch { return; }
    }
    const w = WAITS[Math.min(i, WAITS.length - 1)];
    log(`reintento ${i + 1} ${req.method()} ${path}: ${err}, espera ${w} s`);
    await sleep(w * 1000);
  }
}

async function patchContext(ctx) {
  if (ctx.__mpNet) return ctx;
  ctx.__mpNet = true;
  await ctx.route(u => HOSTS.has(u.hostname), handler);
  return ctx;
}

function patchBrowser(b) {
  if (!b || b.__mpNet) return b;
  b.__mpNet = true;
  const nc = b.newContext.bind(b);
  b.newContext = async (...a) => patchContext(await nc(...a));
  b.newPage = async (...a) => (await b.newContext(...a)).newPage();
  return b;
}

export function install() {
  for (const t of [chromium, firefox, webkit]) {
    if (!t || t.__mpNet) continue;
    t.__mpNet = true;
    const launch = t.launch.bind(t);
    t.launch = async (...a) => patchBrowser(await launch(...a));
    const lpc = t.launchPersistentContext.bind(t);
    t.launchPersistentContext = async (...a) => patchContext(await lpc(...a));
  }
}

async function selftest() {
  // local «shop»: /ok fine, /flaky answers the challenge twice and then the page, /limit 429 once, /gone a real 404,
  // /dead always 429 (must come through as 429 after the attempts), /cdn/x.js must NOT be routed (counted separately)
  const hits = {};
  const srv = http.createServer((q, s) => {
    const p = q.url.split('?')[0]; hits[p] = (hits[p] || 0) + 1;
    const html = (c, b) => { s.writeHead(c, { 'content-type': 'text/html' }); s.end(b); };
    if (p === '/ok') return html(200, '<title>tienda</title><h1>ok</h1>');
    if (p === '/flaky') return hits[p] < 3 ? html(403, '<title>Just a moment...</title>') : html(200, '<h1>flaky ok</h1>');
    if (p === '/limit') return hits[p] < 2 ? html(429, 'Too many') : html(200, '<h1>limit ok</h1>');
    if (p === '/dead') return html(429, 'Too many');
    if (p === '/redir') { s.writeHead(302, { location: '/ok' }); return s.end(); }
    return html(404, '<h1>no existe</h1>');
  });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const base = `http://127.0.0.1:${srv.address().port}`;
  HOSTS.add('127.0.0.1');
  install();
  const b = await chromium.launch(); const ctx = await b.newContext(); const p = await ctx.newPage();
  const res = []; const t = (name, ok) => { res.push(ok); console.log((ok ? 'ok   ' : 'FAIL ') + name); };
  let r = await p.goto(base + '/ok'); t('good: normal page', r.status() === 200 && (await p.textContent('h1')) === 'ok');
  r = await p.goto(base + '/flaky'); t('bad -> retried: challenge twice, then the page', r.status() === 200 && (await p.textContent('h1')) === 'flaky ok' && hits['/flaky'] === 3);
  r = await p.goto(base + '/limit'); t('bad -> retried: 429 once, then the page', r.status() === 200 && hits['/limit'] === 2);
  r = await p.goto(base + '/gone'); t('good: a real 404 is passed on at once', r.status() === 404 && hits['/gone'] === 1);
  r = await p.goto(base + '/redir'); t('good: redirect followed by the browser', p.url().endsWith('/ok') && r.status() === 200);
  r = await p.goto(base + '/dead'); t('bad: always 429 reaches the script as 429 after all attempts', r.status() === 429 && hits['/dead'] === TRIES);
  t('unit: static and checkout are not routed', !shouldRoute('https://tienda.mi-patin.es/cdn/shop/t/1/assets/a.js', 'script') && !shouldRoute('https://tienda.mi-patin.es/checkouts/cn/x', 'document') && shouldRoute('https://tienda.mi-patin.es/collections/frenos', 'document') && !shouldRoute('https://www.googletagmanager.com/gtm.js', 'script'));
  t('unit: challenge detection', isChallenge(429) && isChallenge(403, {}, '<title>Just a moment...</title>') && !isChallenge(200, {}, '') && !isChallenge(404, {}, '<h1>no</h1>'));
  await b.close(); srv.close();
  const ok = res.every(Boolean); console.log(ok ? 'selftest ok' : 'selftest FAILED'); process.exit(ok ? 0 : 1);
}

if (process.argv[2] === '--selftest' && process.argv[1] && process.argv[1].endsWith('mp_net.mjs')) await selftest();
else if (process.env.MP_NET !== '0') install();

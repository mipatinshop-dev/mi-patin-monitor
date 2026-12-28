// Browser «Back» after filters (tester 100, 28.12): on /collections/frenos choose a type, then a second filter, press Back twice:
// the URL has no filters, so the list must be the unfiltered one (same counter) and no filter may stay ticked.
// Found: theme assets/facets.js does history.pushState on every filter change but nothing listens to popstate -> URL changes, grid and ticks stay.
// usage: node back_filters_check.mjs --selftest                       (bad demo page fails, good one passes)
//        W=1280|390 LG=es PAGES=/collections/frenos,/search?q=disco node back_filters_check.mjs   (live; pages fetched through curl like livecheck/pw.mjs, 1 req/s)
// exit 0 ok, 1 problem, 2 blind
import { chromium } from 'playwright';
import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const SEL = 'input[type=checkbox][name^="filter."]';
/** pure judge: s0 = state before filters, s2 = state after two Back presses */
export function judge(name, s0, s2) {
  const P = [];
  if (/[?&]filter\./.test(s2.url)) P.push(`${name}: after Back ×2 the URL still has filters (${s2.url})`);
  if (s2.ticked) P.push(`${name}: after Back ×2 ${s2.ticked} filter(s) are still ticked although the URL has none`);
  if (s2.count !== s0.count) P.push(`${name}: after Back ×2 the counter says «${s2.count}», the unfiltered page said «${s0.count}»`);
  return P;
}
const snap = (pg) => pg.evaluate((sel) => ({ url: location.pathname + location.search,
  count: ((document.querySelector('[data-testid=products-count]') || document.querySelector('#count') || {}).innerText || '').replace(/\s+/g, ' ').trim(),
  ticked: [...document.querySelectorAll(sel)].filter((i) => i.checked).length }), SEL);
async function scenario(pg, name, url) {
  await pg.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 }); await sleep(2500);
  const s0 = await snap(pg);
  const boxes = pg.locator(SEL);
  const n = await boxes.count(); if (n < 2) return { blind: `${name}: fewer than 2 filter checkboxes` };
  const groups = await boxes.evaluateAll((l) => l.map((i) => i.name));
  const second = groups.findIndex((g, i) => i > 0 && g !== groups[0]);
  await boxes.nth(0).evaluate((e) => e.click()); await sleep(2500);
  await boxes.nth(second > 0 ? second : 1).evaluate((e) => e.click()); await sleep(2500);
  await pg.goBack(); await sleep(1200); await pg.goBack(); await sleep(2500);
  return { problems: judge(name, s0, await snap(pg)) };
}
const DEMO = (listen) => `<!doctype html><div data-testid="products-count">3 items</div><label><input type=checkbox name="filter.p.a" value=1></label><label><input type=checkbox name="filter.p.b" value=1></label>
<script>const c=document.querySelector('[data-testid=products-count]');
function render(){const q=new URLSearchParams(location.search);c.textContent=q.size?'1 items':'3 items';document.querySelectorAll('input').forEach(i=>i.checked=q.has(i.name))}
document.querySelectorAll('input').forEach(i=>i.addEventListener('change',()=>{const q=new URLSearchParams(location.search);i.checked?q.set(i.name,1):q.delete(i.name);history.pushState({}, '', '?'+q);c.textContent=q.size?'1 items':'3 items'}));
${listen ? "addEventListener('popstate',render)" : ''}</script>`;
const br = await chromium.launch();
async function selftest() {
  let bad = 0;
  for (const [listen, want] of [[false, true], [true, false]]) {
    const ctx = await br.newContext(); const pg = await ctx.newPage();
    await ctx.route('https://demo.test/**', (r) => r.fulfill({ contentType: 'text/html', body: DEMO(listen) }));
    const r = await scenario(pg, listen ? 'good demo' : 'bad demo', 'https://demo.test/x');
    const got = !!(r.problems && r.problems.length); if (got !== want) { bad++; console.log('FALLO', listen ? 'good demo reported problems' : 'bad demo passed', r); }
    await ctx.close();
  }
  console.log(bad ? `selftest FAILED ${bad}` : 'selftest OK (bad fails, good passes)'); await br.close(); process.exit(bad ? 1 : 0);
}
if (process.argv.includes('--selftest')) await selftest();
const W = parseInt(process.env.W || '1280'), LG = process.env.LG || '', B = 'https://tienda.mi-patin.es';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36', JAR = '/tmp/jar_back_' + process.pid;
const ctx = await br.newContext({ viewport: { width: W, height: W < 500 ? 844 : 900 }, locale: 'es-ES', isMobile: W < 500, hasTouch: W < 500 });
let last = 0;
await ctx.route((u) => u.hostname === 'tienda.mi-patin.es', async (route) => {
  const rq = route.request(); const cdn = /\/cdn\//.test(rq.url());
  if (!cdn) { const d = Date.now() - last; if (d < 1050) await sleep(1050 - d); last = Date.now(); }
  let body; try { body = execFileSync('curl', ['-s', '-D', '/tmp/h_back', '-o', '-', '-A', UA, '-b', JAR, '-c', JAR, '-X', rq.method(), ...(rq.postData() ? ['--data-binary', rq.postData()] : []), rq.url()], { maxBuffer: 64e6 }); } catch { return route.abort(); }
  const H = fs.readFileSync('/tmp/h_back', 'utf8'); const st = parseInt((H.match(/^HTTP\/\S+ (\d+)/m) || [0, '200'])[1]);
  return route.fulfill({ status: st, headers: { 'content-type': (H.match(/^content-type: (.*)$/mi) || [0, 'text/html'])[1].trim() }, body });
});
const pg = await ctx.newPage(); let probs = [], blind = 0;
for (const p of (process.env.PAGES || '/collections/frenos,/search?q=disco').split(',')) {
  const r = await scenario(pg, `${W}px ${p}`, B + (LG ? '/' + LG : '') + p);
  if (r.blind) { blind++; console.log('CIEGO', r.blind); continue; }
  console.log(r.problems.length ? 'BAD ' : 'OK  ', p); probs.push(...r.problems);
}
console.log(probs.join('\n') || 'sin problemas'); await br.close(); process.exit(blind ? 2 : probs.length ? 1 : 0);

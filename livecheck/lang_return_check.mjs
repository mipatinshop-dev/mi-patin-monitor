// Language auto-redirect, SECOND visit (Alex 28.12 thread «categorías, filtros, búsqueda»).
// The inline script of the theme (localStorage 'mp_lang') sends a foreign browser from «/» to /ru, /de, ... only on the first visit ever.
// This harness runs the REAL inline script (taken from the live home HTML, or from --html FILE) in Chromium with every request
// answered by a stub page (no load on the shop), and plays the buyer's visits:
//   A  ru browser, visit 1 «/»                     -> must end on /ru
//   B  same profile, visit 2 «/» (new tab, later)  -> must end on /ru   (today: stays on Spanish = FAIL)
//   C  ru browser picks English by hand (button), later «/» -> must end on /en
//   D  ru browser picks Español by hand, later «/» -> must stay on «/»  (explicit choice wins)
//   E  Googlebot / bing / lighthouse UA «/» twice  -> never redirected (SEO)
//   F  deep link /products/x (es) second visit      -> never redirected after the first visit (shared links keep their language)
// usage: node lang_return_check.mjs [--html file] [--proposal]   (--proposal tests lang_return_fix.js instead of the live script)
// exit 0 all as expected, 1 problems.
import { chromium } from 'playwright';
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const a = process.argv.slice(2), opt = (k) => (a.includes(k) ? a[a.indexOf(k) + 1] : null);
let script;
if (a.includes('--proposal')) script = fs.readFileSync(path.join(HERE, 'lang_return_fix.js'), 'utf8');
else {
  const html = opt('--html') ? fs.readFileSync(opt('--html'), 'utf8') : execFileSync('curl', ['-s', '-A', 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36', 'https://tienda.mi-patin.es/'], { maxBuffer: 1 << 28 }).toString();
  const m = html.match(/<script>\s*\(function\(\)\{try\{\s*if\(localStorage\.getItem\('mp_lang'\)[\s\S]*?<\/script>/);
  if (!m) { console.log('SCRIPT CIEGO: language script not found in the home page'); process.exit(2); }
  script = m[0].replace(/^<script>|<\/script>$/g, '');
}
const UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36';
// the page language is rendered into the script (var cur="es"); the stub gives the same script the right cur
const stub = (lang, withBtn) => `<!doctype html><html lang="${lang}"><body><script>${script.replace(/var cur="es"/, `var cur="${lang}"`)}</script>` +
  (withBtn ? `<form onsubmit="return false"><button type="submit" name="language_code" value="${withBtn}" class="mp-lang-btn" id="lb">x</button></form>` : '') + '</body></html>';
const PREFIX = { es: '', en: 'en', 'pt-PT': 'pt', fr: 'fr', de: 'de', it: 'it', nl: 'nl', el: 'el', hr: 'hr', bg: 'bg', pl: 'pl', cs: 'cs', hu: 'hu', ro: 'ro', sv: 'sv', ru: 'ru', uk: 'uk' };
const langOf = (p) => { const s = p.split('/')[1]; return Object.entries(PREFIX).find(([, v]) => v && v === s)?.[0] || 'es'; };
async function visit(ctx, url, click) {
  const pg = await ctx.newPage();
  await pg.route('**/*', (r) => { const u = new URL(r.request().url()); const l = langOf(u.pathname);
    r.fulfill({ status: 200, contentType: 'text/html', body: stub(l, click) }); });
  await pg.goto(url, { waitUntil: 'load' }); await pg.waitForTimeout(300);
  if (click) { await pg.evaluate(() => document.getElementById('lb').dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }))); await pg.waitForTimeout(100); }
  const end = new URL(pg.url()).pathname; await pg.close(); return end;
}
const browser = await chromium.launch(); let bad = 0;
const expect = (name, got, want) => { const ok = got === want; if (!ok) bad++; console.log(`${ok ? 'OK ' : 'FALLO'} ${name}: ${got} (esperado ${want})`); };
const mk = (loc, ua = UA) => browser.newContext({ locale: loc, userAgent: ua });
const H = 'https://tienda.mi-patin.es';
{ const c = await mk('ru-RU'); expect('A visita 1 «/» navegador ru', await visit(c, H + '/'), '/ru'); expect('B visita 2 «/» navegador ru', await visit(c, H + '/'), '/ru'); await c.close(); }
{ const c = await mk('ru-RU'); await visit(c, H + '/'); await visit(c, H + '/ru', 'en'); expect('C elige English a mano, luego «/»', await visit(c, H + '/'), '/en'); await c.close(); }
{ const c = await mk('ru-RU'); await visit(c, H + '/'); await visit(c, H + '/ru', 'es'); expect('D elige Español a mano, luego «/»', await visit(c, H + '/'), '/'); await c.close(); }
for (const bot of ['Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)', 'Mozilla/5.0 (compatible; bingbot/2.0)', 'Mozilla/5.0 Chrome-Lighthouse']) {
  const c = await mk('ru-RU', bot); expect('E bot «/» ×2 ' + bot.slice(25, 40), (await visit(c, H + '/')) + (await visit(c, H + '/')), '//'); await c.close(); }
{ const c = await mk('ru-RU'); await visit(c, H + '/'); expect('F enlace profundo en visita 2', await visit(c, H + '/products/x'), '/products/x'); await c.close(); }
await browser.close(); console.log(bad ? `PROBLEMAS ${bad}` : 'TODO OK'); process.exit(bad ? 1 : 0);

// 2.01.2027 general audit finding 5: product JSON-LD description must not carry HTML entities (\u0026amp; = «&amp;» shown as text).
// Usage: node jsonld_entities_check.mjs <themeId> | --selftest
export function verdict(where, jsonldText) { return /\\u0026(amp|quot|lt|gt|#\d+);|&amp;|&quot;/.test(jsonldText) ? `${where}: HTML entity inside JSON-LD (${(jsonldText.match(/.{0,30}(\\u0026(amp|quot|lt|gt|#\d+);|&amp;|&quot;).{0,20}/) || [''])[0]})` : null; }
if (process.argv[2] === '--selftest') {
  const bad = verdict('x', '"description":"... CT008-C \\u0026amp; 1x Caja"'), good = verdict('x', '"description":"... CT008-C \\u0026 1x Caja"');
  const ok = bad && !good; console.log(ok ? 'SELFTEST OK' : 'SELFTEST FAIL'); process.exit(ok ? 0 : 1);
}
const T = process.argv[2], H = 'https://tienda.mi-patin.es', Q = `?preview_theme_id=${T}`;
const sleep = ms => new Promise(r => setTimeout(r, ms));
import {request} from '/opt/node22/lib/node_modules/playwright/index.mjs';
const rq = await request.newContext({extraHTTPHeaders: {'User-Agent': 'Mozilla/5.0 mp-livecheck'}});
const get = async u => (await rq.get(H + u)).text();
await get('/' + Q); await sleep(2000); const h0 = await get('/' + Q);
if (!h0.includes(String(T))) { console.log('BLIND: preview not applied'); process.exit(2); }
let problems = 0, n = 0;
const cols = ['frenos', 'cargadores', 'cascos', 'ruedas'];
for (const c of cols) {
  const j = await (await fetch(`${H}/collections/${c}/products.json?limit=8`)).json();
  for (const p of j.products) for (const l of ['', 'de']) {
    const html = await get(`/${l ? l + '/' : ''}products/${p.handle}${Q}`); await sleep(1500); n++;
    if (!html.includes(String(T))) { console.log(`BLIND ${p.handle}: preview lost`); problems++; continue; }
    const ld = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map(m => m[1]).filter(t => /"@type":\s*"Product"/.test(t)).join('\n');
    if (!ld) { console.log(`BLIND ${p.handle}: no Product JSON-LD`); problems++; continue; }
    const v = verdict(`${l || 'es'} ${p.handle}`, ld); if (v) { problems++; console.log('PROBLEMA ' + v); }
  }
}
console.log(`jsonld_entities: ${problems} problemas (${n} pages)`); process.exit(problems ? 1 : 0);

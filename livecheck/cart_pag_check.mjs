// ES-13: out-of-range ?page redirects to last page with products. ES-19: no «€ EUR» text in cart page. Usage: node cart_pag_check.mjs <base> <themeId> | --selftest
import { chromium } from 'playwright';
const judge=(url,items,text,html)=>{const p=[];
  if(/&amp;(#\d+|quot|amp|lt|gt);/.test(html||''))p.push('cart html has double-escaped entity (e.g. &amp;#39;) in a label');
  if(/page=7(\D|$)/.test(url))p.push(`out-of-range page not redirected: ${url}`);
  if(items<1)p.push(`last page has no products: ${url}`);
  if(/€\s*EUR/.test(text))p.push('cart shows «€ EUR» (currency code next to symbol)');return p;};
if(process.argv[2]==='--selftest'){
  const bad=judge('/c?page=7',0,'Total 11,95 € EUR','aria-label="x roz&amp;#39;em"'), good=judge('/c?page=6',4,'Total 11,95 €','aria-label="x roz&#39;em"');
  const ok=bad.length===4&&good.length===0;console.log(ok?'selftest OK (bad fails, good passes)':'selftest FAILED');process.exit(ok?0:1);}
const [base,tid]=process.argv.slice(2);const T=tid?'preview_theme_id='+tid:'';const probs=[];
const br=await chromium.launch();const ctx=await br.newContext({viewport:{width:390,height:844},locale:'es-ES',userAgent:'mp-gate/1.0'});const pg=await ctx.newPage();
const blind=async()=>{for(let t=0;t<6&&/Just a moment|Un momento/i.test(await pg.title());t++)await pg.waitForTimeout(5000);return /Just a moment|Un momento/i.test(await pg.title());};
await pg.goto(`${base}/collections/cascos-chalecos?page=7&${T}`,{waitUntil:'load'});
if(await blind())probs.push('  BLIND (Cloudflare challenge) on collection');else{await pg.waitForTimeout(3500);
  const items=await pg.$$eval('a[href*="/products/"]',e=>e.length);judge(pg.url(),items,'').forEach(x=>probs.push('  '+x));
  const r=await(await ctx.request.get(`${base}/collections/cargadores/products.json?limit=1`)).json();
  await ctx.request.post(`${base}/cart/add.js`,{form:{id:String(r.products[0].variants[0].id),quantity:'1'}});
  await pg.goto(`${base}/cart?${T}`,{waitUntil:'load'});if(await blind())probs.push('  BLIND (Cloudflare challenge) on cart');else{await pg.waitForTimeout(2500);
  judge('/c?page=6',1,await pg.evaluate(()=>document.body.innerText)).forEach(x=>probs.push('  '+x));}}
{ // double escaping in cart labels (uk apostrophe)
  const ctx2=await br.newContext({locale:'uk-UA',userAgent:'mp-gate/1.0'});
  await ctx2.request.get(`${base}/?${T}`);
  const add=await ctx2.request.post(`${base}/cart/add.js`,{form:{id:'61123071344985',quantity:'1'}});
  if(add.status()!==200)probs.push(`  BLIND/uk: add.js ${add.status()}`);
  else{const h=await (await ctx2.request.get(`${base}/uk/cart?${T}`)).text(); if(!/aria-label="[^"]*GX16/.test(h))probs.push('  uk cart: no item label found (cannot test escaping)'); judge('/c?page=6',1,'',h).forEach(x=>probs.push('  '+x));
    await ctx2.request.post(`${base}/cart/clear.js`);}
  await ctx2.close(); }
await br.close();console.log(`cart_pag: ${probs.length} problems`);probs.forEach(x=>console.log(x));process.exit(probs.length?1:0);

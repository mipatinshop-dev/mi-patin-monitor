// GX16 kit (collection cargadores): no Liquid error, valid JSON, every kit product exists on the storefront (not draft/404),
// tiles rendered, button adds exactly the chosen charger+adapter (es phone+PC; other langs: render only). usage: node gx_kit_check.mjs <base> [themeId] | --selftest
import { chromium } from 'playwright';
const LOCS=(process.env.LOCS?process.env.LOCS.split(','):['es','en','de','fr','it','pt','nl','pl','ru','uk','cs','hu','ro','bg','el','hr','sv','nb','tr','ar']);
export function judge(html){const p=[]; if(/Liquid error/.test(html)) p.push('Liquid error in HTML');
 const i=html.indexOf('{"c":[{"k"'); if(i<0){p.push('kit JSON missing');return p;}
 let d; try{ d=new (class{})(); d=JSON.parse(html.slice(i).match(/^[\s\S]*?\}\]\}(?=<\/script>)/)[0]); }catch(e){p.push('kit JSON invalid');return p;}
 for(const x of [...d.c,...d.a]){ if(!x.u||!x.t||!x.i||!(x.p>0)||!x.id) p.push('empty kit tile '+x.k); }
 if(d.c.length<2) p.push('fewer than 2 chargers'); if(d.a.length<3) p.push('fewer than 3 adapters'); return p;}
if(process.argv[2]==='--selftest'){
 const good='<script type="application/json">{"c":[{"k":"36","id":1,"t":"a","u":"/p","p":5,"i":"x"},{"k":"48","id":2,"t":"a","u":"/p","p":5,"i":"x"}],"a":[{"k":"a","id":3,"t":"a","u":"/p","p":5,"i":"x"},{"k":"b","id":4,"t":"a","u":"/p","p":5,"i":"x"},{"k":"c","id":5,"t":"a","u":"/p","p":5,"i":"x"}]}</script>';
 const bad1=good.replace('"id":2,"t":"a","u":"/p"','"id":,"t":"","u":""'); const bad2=good+'Liquid error (x)';
 const ok=judge(good).length===0&&judge(bad1).length>0&&judge(bad2).length>0; console.log(ok?'selftest OK (bad fails, good passes)':'selftest FAIL'); process.exit(ok?0:1);}
const base=process.argv[2], th=process.argv[3]; const tp=th?'preview_theme_id='+th:''; const probs=[];
const b=await chromium.launch();
for(const w of [390,1280]){
 const ctx=await b.newContext({viewport:{width:w,height:900}}); const pg=await ctx.newPage();
 if(th){await pg.goto(base+'/?'+tp,{waitUntil:'domcontentloaded'}); try{await pg.getByRole('button',{name:/Rechaz|Reject/i}).click({timeout:3000});}catch(e){}}
 for(const l of LOCS){
  const url=`${base}${l==='es'?'':'/'+(l==='pt'?'pt':l)}/collections/cargadores${tp?'?'+tp:''}`;
  await pg.goto(url,{waitUntil:'load',timeout:60000}).catch(()=>{}); for(let t=0;t<6&&/Just a moment|Un momento/i.test(await pg.title());t++) await pg.waitForTimeout(5000);
  if(/Just a moment|Un momento/i.test(await pg.title())){ console.log(l,w,'BLIND (Cloudflare challenge)'); probs.push(`${l} ${w}px: BLIND, Cloudflare challenge, not 0 problems`); continue; }
  await pg.waitForTimeout(1200);
  const html=await pg.content(); const pr=judge(await pg.evaluate(()=>document.documentElement.outerHTML));
  const tiles=await pg.$$eval('.mp-gx__c button',a=>a.length); if(tiles<5) pr.push('tiles rendered: '+tiles);
  let data=null; try{data=await pg.evaluate(()=>JSON.parse(document.querySelector('[data-mp-gx] script[type="application/json"]').textContent));}catch(e){pr.push('kit JSON not parseable in browser: kit does not work');}
  if(data){
  for(const x of [...data.c,...data.a]){ const r=await pg.evaluate(async u=>{const r=await fetch(u);return r.status},x.u); if(r!==200) pr.push(`kit product ${x.u} -> ${r}`); }
  }
  if(l==='es'&&w===390&&data){
    await pg.evaluate(()=>fetch('/cart/clear.js',{method:'POST'}));
    await pg.locator('[data-g="c"] button').first().click({timeout:8000}); await pg.locator('[data-g="a"] button').first().click({timeout:8000}); await pg.waitForTimeout(500); const btn=pg.locator('.mp-gx__btn'); await btn.scrollIntoViewIfNeeded(); const ids=(await btn.getAttribute('data-ids')||'').split(',').map(Number);
    const addResp=pg.waitForResponse(r=>/\/cart\/add/.test(r.url()),{timeout:15000}).catch(()=>null); await btn.click({force:true}); const ar=await addResp; if(!ar)pr.push('no /cart/add request after clicking the kit button'); else if(ar.status()!==200){ let bd=''; try{bd=(await ar.text()).slice(0,160)}catch(e){} pr.push(`/cart/add.js returned ${ar.status()}: ${bd}`); } await pg.waitForTimeout(2500);
    await pg.waitForLoadState('load').catch(()=>{}); let cart; for(let t=0;t<8&&(!cart||!cart.items||!cart.items.length);t++){ if(t)await pg.waitForTimeout(1500); try{ const rr=await pg.context().request.get(base+'/cart.js',{headers:{'User-Agent':'mp-gate/1.0'}}); cart=await rr.json(); }catch(e){ await pg.waitForTimeout(4000); } } if(!cart){ pr.push('cart.js unreadable (blocked?)'); cart={items:[]}; } const got=cart.items.map(i=>i.variant_id).sort().join();
    if(got!==ids.slice().sort().join()) pr.push(`cart has ${got}, expected ${ids}`);
    await pg.evaluate(()=>fetch('/cart/clear.js',{method:'POST'})).catch(()=>{});
    // failure path: add-to-cart answers 429 -> buyer must see an error message, not silence
    await pg.goto(pg.url().includes('/collections/')?pg.url():base+'/collections/cargadores?'+tp,{waitUntil:'load'}).catch(()=>{});
    await pg.route(/\/cart\/add/,r=>r.fulfill({status:429,body:'{"status":429}'}));
    try{ await pg.locator('[data-g="c"] button').first().click({timeout:8000}); await pg.locator('[data-g="a"] button').first().click({timeout:8000});
      await pg.locator('.mp-gx__btn').click({force:true,timeout:8000}); await pg.waitForSelector('.mp-gx__err',{timeout:12000});
      const em=(await pg.textContent('.mp-gx__err')||'').trim(); if(em.length<10) pr.push('kit error message empty when add-to-cart fails');
    }catch(e){ pr.push('kit shows no error message when add-to-cart fails (429)'); }
    await pg.unroute(/\/cart\/add/).catch(()=>{});
  }
  console.log(l,w,pr.length?'FAIL '+pr.join(';'):'OK'); pr.forEach(x=>probs.push(`${l} ${w}px: ${x}`));
 }
 await ctx.close();
}
await b.close(); console.log('gx_kit:',probs.length,'problems'); probs.forEach(x=>console.log('  '+x)); process.exit(probs.length?1:0);

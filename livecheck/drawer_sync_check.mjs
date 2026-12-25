// After a custom «Añadir» (model picker on /collections/cargadores) the side cart must show the same count and total as /cart.js.
// Usage: node drawer_sync_check.mjs <base> <themeId> | --selftest
import { chromium } from 'playwright';
const fmt=c=>(c/100).toFixed(2).replace('.',',');
const judge=(cart,bubble,drawerText)=>{const p=[];
  if(String(cart.item_count)!==String(bubble))p.push(`cart icon shows ${bubble}, cart.js has ${cart.item_count}`);
  if(!drawerText.includes(fmt(cart.total_price)))p.push(`side cart does not show total ${fmt(cart.total_price)} (cart.js)`);return p;};
if(process.argv[2]==='--selftest'){
  const c={item_count:2,total_price:4690};
  const bad=judge(c,'1','Carrito 1 28,95 €'), good=judge(c,'2','Carrito 2 46,90 € Te faltan');
  const ok=bad.length===2&&good.length===0;console.log(ok?'selftest OK (bad fails, good passes)':'selftest FAILED');process.exit(ok?0:1);}
const [base,tid]=process.argv.slice(2);const T=tid?'preview_theme_id='+tid:'';const probs=[];
const br=await chromium.launch();const ctx=await br.newContext({viewport:{width:1280,height:900},locale:'es-ES',userAgent:'mp-gate/1.0'});const pg=await ctx.newPage();
const blind=async()=>{for(let t=0;t<6&&/Just a moment|Un momento/i.test(await pg.title());t++)await pg.waitForTimeout(5000);return /Just a moment|Un momento/i.test(await pg.title());};
await pg.goto(`${base}/collections/cargadores?${T}`,{waitUntil:'load'});
if(await blind())probs.push('  BLIND (Cloudflare challenge)');
else{ await pg.waitForTimeout(2500);
  await ctx.request.post(`${base}/cart/clear.js`).catch(()=>{});
  try{
    await pg.locator('[data-top] [data-m="Xiaomi 1S"]').first().click({timeout:8000});
    await pg.locator('[data-add]').first().waitFor({timeout:12000});
    for(const n of [1,2]){
      await pg.locator('[data-add]:not([disabled])').nth(n-1).click({timeout:8000}); await pg.waitForTimeout(3000);
      // 25.12: the side cart is refreshed asynchronously; poll up to 15 s so a slow machine is not a false alarm (a real sync bug never converges)
      let res=[];
      for(let t=0;t<8;t++){
        const cart=await pg.evaluate(()=>fetch('/cart.js').then(r=>r.json()));
        const bubble=await pg.evaluate(()=>{const e=document.querySelector('.cart-bubble__text-count,[data-cart-count]');return e?e.textContent.trim():'?'});
        const txt=await pg.evaluate(()=>{const d=document.querySelector('cart-drawer-component, .cart-drawer, dialog.cart-drawer__dialog');return (d?d.innerText:'')+' '+document.body.innerText});
        res=judge(cart,bubble,txt); if(!res.length)break; await pg.waitForTimeout(2000);
      }
      res.forEach(x=>probs.push(`  after add ${n}: ${x}`));
    }
  }catch(e){probs.push('  could not drive the model picker / «Añadir» button: '+String(e).slice(0,100));}
  await ctx.request.post(`${base}/cart/clear.js`).catch(()=>{});
}
await br.close();console.log(`drawer_sync: ${probs.length} problems`);probs.forEach(x=>console.log(x));process.exit(probs.length?1:0);

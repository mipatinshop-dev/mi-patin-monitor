// «Añadir todo» / kit button must add only what is not in the cart yet (26.12): a charger already in the cart must not be added a second time.
// usage: node kit_dup_check.mjs <base> [themeId] | --selftest
import { chromium } from 'playwright';
export function judge(before, after){const p=[]; for(const id of Object.keys(before)){ if((after[id]||0)!==before[id]) p.push(`variant ${id}: quantity ${before[id]} -> ${after[id]||0} (already in cart, must stay)`);} return p;}
if(process.argv[2]==='--selftest'){
 const bad=judge({11:1},{11:2,22:1}), good=judge({11:1},{11:1,22:1}); const ok=bad.length===1&&good.length===0;
 console.log(ok?'selftest OK (bad fails, good passes)':'selftest FAIL'); process.exit(ok?0:1);}
const base=process.argv[2], th=process.argv[3]; const tp=th?'preview_theme_id='+th:''; const probs=[];
const b=await chromium.launch(); const ctx=await b.newContext({viewport:{width:390,height:900}}); const pg=await ctx.newPage();
const blind=async()=>{for(let t=0;t<6&&/Just a moment|Un momento/i.test(await pg.title());t++)await pg.waitForTimeout(5000);return /Just a moment|Un momento/i.test(await pg.title());};
const cart=async()=>{const c=await pg.evaluate(()=>fetch('/cart.js').then(r=>r.json())); const m={}; for(const i of c.items) m[i.variant_id]=i.quantity; return m;};
try{
 if(th){await pg.goto(base+'/?'+tp,{waitUntil:'domcontentloaded'}); try{await pg.getByRole('button',{name:/Rechaz|Reject/i}).click({timeout:3000});}catch(e){}}
 const url=`${base}/collections/cargadores${tp?'?'+tp:''}`;
 await pg.goto(url,{waitUntil:'load',timeout:60000}); if(await blind()) throw new Error('BLIND (Cloudflare challenge)');
 await pg.waitForTimeout(1500); await pg.evaluate(()=>fetch('/cart/clear.js',{method:'POST'}));
 const pick=async(ai)=>{await pg.locator('[data-g="c"] button').first().click({timeout:8000}); await pg.locator('[data-g="a"] button').nth(ai).click({timeout:8000}); await pg.waitForTimeout(500);
   const btn=pg.locator('.mp-gx__btn'); await btn.scrollIntoViewIfNeeded(); const ids=(await btn.getAttribute('data-ids')||'').split(',').map(Number);
   await Promise.all([pg.waitForURL(/\/cart/,{timeout:20000}).catch(()=>{}), btn.click({force:true})]); await pg.waitForTimeout(2500); return ids;};
 const ids1=await pick(0); const before=await cart();
 if(!Object.keys(before).length) probs.push('first kit add did not reach the cart');
 await pg.goto(url,{waitUntil:'load',timeout:60000}); await pg.waitForTimeout(1500);
 await pick(1); const after=await cart();
 for(const x of judge(before,after)) probs.push(x);
 await pg.evaluate(()=>fetch('/cart/clear.js',{method:'POST'})).catch(()=>{});
}catch(e){probs.push('could not drive the kit: '+String(e).slice(0,120));}
await b.close(); console.log(`kit_dup: ${probs.length} problems`); probs.forEach(x=>console.log('  '+x)); process.exit(probs.length?1:0);

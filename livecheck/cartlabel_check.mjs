// Usage: node cartlabel_check.mjs <base> [themeId] [--selftest]
// /cart and side cart must show a VISIBLE text label next to the remove icon, in all 20 languages, phone + PC.
import {chromium} from 'playwright';
const LANGS=['','en','de','fr','it','pt-pt','nl','pl','ru','uk','cs','hu','ro','bg','el','hr','sv','nb','tr','ar'];
export const judgeBtn=(b)=>{const e=[];if(!b)return['no remove button found'];if(!b.t||b.t.length<2)e.push('remove button has no visible text');if(b.w<44||b.h<44)e.push(`remove button too small ${b.w}x${b.h}`);if(b.vis!=='visible'||b.op==='0')e.push('remove button hidden');return e;};
if(process.argv.includes('--selftest')){const ok=judgeBtn({t:'',w:44,h:44,vis:'visible',op:'1'}).length===1&&judgeBtn({t:'Eliminar',w:75,h:44,vis:'visible',op:'1'}).length===0&&judgeBtn(null).length===1;console.log(ok?'selftest ok':'selftest FAILED');process.exit(ok?0:1);}
const [base,tid]=process.argv.slice(2).filter(a=>!a.startsWith('--'));const T=tid?'preview_theme_id='+tid:'';const probs=[];
const br=await chromium.launch();
for(const w of [390,1280]){
 const ctx=await br.newContext({viewport:{width:w,height:900},userAgent:'mp-gate/1.0',locale:'es-ES'});const pg=await ctx.newPage();
 await pg.goto(`${base}/cart?${T}`,{waitUntil:'load'});
 if(/Just a moment|Un momento/i.test(await pg.title())){probs.push(`  ${w}: BLIND (Cloudflare challenge)`);await ctx.close();continue;}
 const r=await ctx.request.post(`${base}/cart/add.js`,{data:{id:61123071344985,quantity:1}});
 if(r.status()!==200){probs.push(`  ${w}: BLIND (cart/add ${r.status()})`);await ctx.close();continue;}
 for(const l of LANGS){
  const p=`${base}/${l?l+'/':''}cart?${T}`;
  await pg.goto(p,{waitUntil:'load'});await pg.waitForTimeout(1200);
  const b=await pg.evaluate(()=>{const e=document.querySelector('.cart-items__remove');if(!e)return null;const bb=e.getBoundingClientRect(),cs=getComputedStyle(e),s=e.querySelector('.mp-rm-txt'),sb=s&&s.getBoundingClientRect();return {t:s&&sb.width>0&&getComputedStyle(s).visibility!=='hidden'?(s.innerText||'').trim():'',w:Math.round(bb.width),h:Math.round(bb.height),vis:cs.visibility,op:cs.opacity,right:Math.round(bb.right),vw:innerWidth}});
  judgeBtn(b).forEach(x=>probs.push(`  ${w} ${l||'es'}: ${x}`));
  if(b&&b.right>b.vw)probs.push(`  ${w} ${l||'es'}: remove button cut off at the right edge`);
 }
 await ctx.request.post(`${base}/cart/clear.js`).catch(()=>{});await ctx.close();
}
await br.close();console.log(`cartlabel: ${probs.length} problems`);probs.forEach(x=>console.log(x));process.exit(probs.length?1:0);

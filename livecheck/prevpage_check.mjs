// Usage: node prevpage_check.mjs <base> [themeId] | --selftest
// 25.12 (finding 77): landing on ?page=N (N>=2) on PC and phone: after scrolling down and back up the previous page must load (data-page N-1 appears).
import {chromium} from 'playwright';
export const judge=(name,path,before,after)=>{const e=[];if(!before.includes(String(after.target)))e.push(`${name} ${path}: landing page ${after.target} missing`);if(!after.pages.includes(String(after.target-1)))e.push(`${name} ${path}: previous page ${after.target-1} not loaded after scrolling down and up (pages: ${after.pages.join(',')})`);return e;};
if(process.argv.includes('--selftest')){const ok=judge('pc','/x',['3'],{target:3,pages:['3']}).length===1&&judge('pc','/x',['3'],{target:3,pages:['2','3']}).length===0;console.log(ok?'selftest ok':'selftest FAILED');process.exit(ok?0:1);}
const [base,tid]=process.argv.slice(2).filter(a=>!a.startsWith('--'));
const PATHS=['/collections/ruedas?page=3','/collections/cascos-chalecos?page=2','/collections/cargadores?page=2'];
const probs=[];const br=await chromium.launch();
for(const [name,w,h,mob] of [['pc',1280,900,false],['mob',390,844,true]]){
 for(const p of PATHS){
  const ctx=await br.newContext({viewport:{width:w,height:h},userAgent:'mp-gate/1.0',locale:'es-ES',isMobile:mob,hasTouch:mob});const pg=await ctx.newPage();
  const url=base+p+(tid?'&preview_theme_id='+tid:'');
  try{
   await pg.goto(url,{waitUntil:'load'});
   if(/Just a moment|Un momento/i.test(await pg.title())){probs.push(`  ${name} ${p}: BLIND (Cloudflare challenge)`);await ctx.close();continue;}
   await pg.waitForTimeout(2500);
   const target=+new URL(p,'https://x').searchParams.get('page');
   const pages=()=>pg.evaluate(()=>[...new Set([...document.querySelectorAll('[data-page]')].map(e=>e.dataset.page))]);
   const before=await pages();
   const scroll=async(d)=>{if(mob)await pg.evaluate(v=>window.scrollBy(0,v),d);else await pg.mouse.wheel(0,d);await pg.waitForTimeout(900);};
   for(let i=0;i<3;i++)await scroll(700);
   for(let i=0;i<6;i++)await scroll(-700);
   await pg.waitForTimeout(3500);
   judge(name,p,before,{target,pages:await pages()}).forEach(x=>probs.push('  '+x));
  }catch(e){probs.push(`  ${name} ${p}: could not run: ${String(e).slice(0,80)}`);}
  await ctx.close();
 }}
await br.close();console.log(`prevpage: ${probs.length} problems`);probs.forEach(x=>console.log(x));process.exit(probs.length?1:0);

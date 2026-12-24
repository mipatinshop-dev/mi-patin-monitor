// MP-03: home charger rail «Ver todos» keeps the chosen voltage filter. Usage: node home_volt_check.mjs <base> <themeId> | --selftest
import { chromium } from 'playwright';
const judge=(off,on,back)=>{const p=[];
  if(!/voltaje=48(%20| )V/.test(on||''))p.push(`link after choosing 48 V has no voltage filter: ${on}`);
  if(/voltaje=/.test(off||''))p.push(`link without choice has a filter: ${off}`);
  if(back!==off)p.push(`link not restored after unselecting: ${back}`);return p;};
if(process.argv[2]==='--selftest'){
  const bad=judge('/collections/cargadores','/collections/cargadores','/collections/cargadores');
  const good=judge('/collections/cargadores','/collections/cargadores?filter.p.m.mp_spec.voltaje=48%20V','/collections/cargadores');
  console.log(bad.length>0&&good.length===0?'selftest OK (bad fails, good passes)':'selftest FAILED');process.exit(bad.length>0&&good.length===0?0:1);}
const [base,tid]=process.argv.slice(2);const probs=[];
const br=await chromium.launch();
for(const w of [390,1280]){
  const ctx=await br.newContext({viewport:{width:w,height:900},locale:'es-ES',userAgent:'mp-gate/1.0'});const pg=await ctx.newPage();
  await pg.goto(`${base}/?preview_theme_id=${tid}`,{waitUntil:'domcontentloaded'});
  for(let t=0;t<6&&/Just a moment|Un momento/i.test(await pg.title());t++)await pg.waitForTimeout(5000);
  if(/Just a moment|Un momento/i.test(await pg.title())){probs.push(`  ${w}px: BLIND (Cloudflare challenge)`);await ctx.close();continue;}
  await pg.waitForTimeout(1500);
  const rb=await pg.$('[data-mp-v="48"]');
  if(!rb){probs.push(`  ${w}px: no 48 V chip on home`);await ctx.close();continue;}
  const sel='.mp-h2-more a[href*="cargadores"]';
  const get=()=>pg.$eval(sel,a=>a.getAttribute('href'));
  const off=await get();await rb.click();await pg.waitForTimeout(300);const on=await get();await rb.click();await pg.waitForTimeout(300);const back=await get();
  judge(off,on,back).forEach(x=>probs.push(`  ${w}px: ${x}`));
  await ctx.close();}
await br.close();
console.log(`home_volt: ${probs.length} problems`);probs.forEach(x=>console.log(x));process.exit(probs.length?1:0);

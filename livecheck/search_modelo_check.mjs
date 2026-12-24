// search_modelo_check.mjs  (24.12, audit MP-01): «<part word> <model>» search must return ONLY products compatible with the model.
// usage: node search_modelo_check.mjs <base> [preview_theme_id]   |   node search_modelo_check.mjs --selftest
// For each language: query = part word + model of the Compatibles menu; the first 24 results must all carry the tag modelo:<model>.
// A raw fallback (0 filtered results) or a not-redirected search counts as a problem.
import { chromium } from 'playwright';
const WORDS = {es:'rueda',en:'wheel',de:'Rad',fr:'roue',it:'ruota','pt-PT':'roda',nl:'wiel',pl:'koło',ru:'колесо',uk:'колесо',cs:'kolo',hu:'kerék',ro:'roată',bg:'колело',el:'τροχός',hr:'kotač',sv:'hjul',nb:'hjul',tr:'tekerlek',ar:'عجلة'};
const MODELS = ['Xiaomi Pro 2','Ninebot MAX G30'];
export function judge(tagsPerProduct, model){ // pure: [[tags]] -> list of problems
  const want='modelo:'+model; const bad=tagsPerProduct.filter(t=>!t.includes(want)).length;
  return tagsPerProduct.length===0 ? ['0 results'] : bad? [`${bad}/${tagsPerProduct.length} results without tag ${want}`] : [];
}
async function run(base, theme, raw){
  const b=await chromium.launch(); const ctx=await b.newContext({viewport:{width:390,height:800}}); const pg=await ctx.newPage(); const probs=[];
  const tp=theme?`preview_theme_id=${theme}`:'';
  if(theme){ await pg.goto(`${base}/?${tp}`,{waitUntil:'domcontentloaded'}); try{await pg.getByRole('button',{name:/Rechaz|Reject|Ablehn|Refus|Rifiut/i}).click({timeout:3000});}catch(e){} }
  for(const [loc,w] of Object.entries(WORDS)){
    for(const m of MODELS){
      const pre=loc==='es'?'':'/'+loc; const q=`${w} ${m}`;
      let url=`${base}${pre}/search?q=${encodeURIComponent(q)}&type=product${raw?'&mp_raw=1':''}${tp?'&'+tp:''}`;
      await pg.goto(url,{waitUntil:'networkidle'}).catch(()=>{}); if(!raw){await pg.waitForURL(/tag(%3A|:)/,{timeout:15000}).catch(()=>{});await pg.waitForLoadState('networkidle').catch(()=>{});} await pg.waitForTimeout(1200);
      const hs=await pg.$$eval('.product-grid a[href*="/products/"]',a=>[...new Set(a.map(x=>x.getAttribute('href').split('?')[0]))].slice(0,24));
      const tags=[]; for(const h of hs){ const j=await pg.evaluate(async(u)=>{try{for(let i=0;i<3;i++){const r=await fetch(u+'.js');if(r.ok)return (await r.json()).tags;await new Promise(z=>setTimeout(z,1500));}return null}catch(e){return null}},h); tags.push(j||['__fetchfail']); }
      const pr=judge(tags,m); console.log(loc,q,pr.length?'FAIL '+pr.join(';'):'OK',flush);
      pr.forEach(x=>probs.push(`${loc} «${q}»: ${x}`));
    }
  }
  await b.close(); return probs;
}
const flush=undefined;
if(process.argv[2]==='--selftest'){
  const good=judge([['modelo:Xiaomi Pro 2','x'],['modelo:Xiaomi Pro 2']],'Xiaomi Pro 2'); const bad=judge([['modelo:Xiaomi Pro 2'],['modelo:Xiaomi Pro','modelo:Xiaomi Mi5 Pro']],'Xiaomi Pro 2');
  const ok=good.length===0&&bad.length===1&&judge([],'x').length===1; console.log('selftest',ok?'OK (bad fails, good passes)':'FAILED'); process.exit(ok?0:1);
} else if(process.argv[1].endsWith('search_modelo_check.mjs')){
  const probs=await run(process.argv[2]||'https://tienda.mi-patin.es',process.argv[3],process.argv[4]==='raw'); console.log('search_modelo:',probs.length,'problems'); probs.forEach(p=>console.log(' ',p)); process.exit(probs.length?1:0);
}

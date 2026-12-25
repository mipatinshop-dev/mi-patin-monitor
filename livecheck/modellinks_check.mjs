// Usage: node modellinks_check.mjs <base> [themeId] [--selftest]
// Internal links "<tipo> para <modelo>" (/collections/<modelo>/tipo-<tipo>): PDP 1-3 links (only models of the product), category hubs 8-12,
// link prefix = visitor language, anchor = page title (no placeholders), targets answer 200 and are indexable (>=3 products in stock => no noindex).
import {chromium} from 'playwright';
const LANGS=['','en','de','fr','it','pt','nl','pl','ru','uk','cs','hu','ro','bg','el','hr','sv','nb','tr','ar'];
const TIPOS=['accesorios','baterias-bms','cargadores','consumibles-herramientas','electronica','frenos','iluminacion','mecanica','motor','ruedas','suspension'];
export const judgeLinks=(kind,tipo,lang,d)=>{const e=[];
 if(!d||!d.links){ if(kind==='none')return e; return ['links block missing'];}
 if(kind==='none')return ['links shown where there must be none'];
 const n=d.links.length;
 if(kind==='pdp'&&(n<1||n>3))e.push(`PDP has ${n} links (expected 1-3)`);
 if(kind==='cat'&&(n<8||n>12))e.push(`category has ${n} links (expected 8-12)`);
 const seen=new Set();
 for(const l of d.links){
  const m=l.href.match(/^(\/[a-z-]+)?\/collections\/([a-z0-9-]+)\/tipo-([a-z-]+)$/);
  if(!m){e.push(`bad href ${l.href}`);continue;}
  if((m[1]||'')!==(lang?'/'+lang:''))e.push(`wrong language prefix in ${l.href}`);
  if(m[3]!==tipo)e.push(`wrong type in ${l.href}`);
  if(seen.has(l.href))e.push(`duplicate ${l.href}`);seen.add(l.href);
  if(!l.text||l.text.length<8||/[{}]/.test(l.text))e.push(`bad anchor "${l.text}"`);
 }
 return e;};
export const judgeTarget=(st,robots)=>{const e=[];if(st!==200)e.push(`status ${st}`);if(/noindex/i.test(robots||''))e.push('target is noindex');return e;};
if(process.argv.includes('--selftest')){
 const L=(h,t)=>({href:h,text:t});const g=Array.from({length:12},(_,i)=>L(`/ru/collections/m${i}/tipo-ruedas`,`Колёса для M${i} Pro`));
 const ok=judgeLinks('cat','ruedas','ru',{links:g}).length===0
  &&judgeLinks('cat','ruedas','ru',{links:g.slice(0,9)}).length===0&&judgeLinks('cat','ruedas','ru',{links:g.slice(0,7)}).length===1
  &&judgeLinks('cat','ruedas','',{links:g}).length===12
  &&judgeLinks('pdp','frenos','',{links:[L('/collections/a/tipo-frenos','Frenos para A Pro')]}).length===0
  &&judgeLinks('pdp','frenos','',{links:[L('/collections/a/tipo-ruedas','Frenos para A Pro')]}).length===1
  &&judgeLinks('pdp','frenos','',{links:[L('/collections/a/tipo-frenos','{t} para {m}')]}).length===1
  &&judgeLinks('pdp','frenos','',{links:[]}).length===1
  &&judgeLinks('none','',' ',{links:null}).length===0&&judgeLinks('none','','',{links:[L('/collections/a/tipo-frenos','Frenos para A')]}).length===1
  &&judgeTarget(200,'index,follow').length===0&&judgeTarget(200,'noindex').length===1&&judgeTarget(404,'').length===1;
 console.log(ok?'selftest ok':'selftest FAILED');process.exit(ok?0:1);}
const [base,tid]=process.argv.slice(2).filter(a=>!a.startsWith('--'));const T=tid?'preview_theme_id='+tid:'';const probs=[];const targets=new Set();
const grab=()=>{const n=document.querySelector('.mp-ml');if(!n)return {links:null};return {links:[...n.querySelectorAll('a')].map(a=>({href:a.getAttribute('href'),text:a.innerText.trim()}))};};
const br=await chromium.launch();const ctx=await br.newContext({viewport:{width:390,height:900},userAgent:'mp-gate/1.0',locale:'es-ES'});const pg=await ctx.newPage();
const visit=async(path,kind,tipo,lang)=>{try{await pg.goto(`${base}${path}?${T}`,{waitUntil:'load'});}catch(x){probs.push(`  ${path}: BLIND (${x.message.slice(0,40)})`);return;}
 if(/Just a moment|Un momento/i.test(await pg.title())){probs.push(`  ${path}: BLIND (Cloudflare challenge)`);return;}
 const d=await pg.evaluate(grab);judgeLinks(kind,tipo,lang,d).forEach(x=>probs.push(`  ${path}: ${x}`));
 if(!lang&&d.links)d.links.forEach(l=>targets.add(l.href));};
const P=[['cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi','cargadores',true],['cs001-r-pastilla-resina-20mm-para-xiaomi-2-juegos','frenos',false]];
for(const [h,t,all] of P)for(const l of (all?LANGS:['','ru','ar']))await visit(`/${l?l+'/':''}products/${h}`,'pdp',t,l);
for(const t of TIPOS)for(const l of ((t==='cargadores'||t==='ruedas')?LANGS:['','ru']))await visit(`/${l?l+'/':''}collections/${t}`,'cat',t,l);
for(const [h,l] of [['neumatico-9x2-3yuanxing',''],['casco-csl001-negro-l',''],['patinete-niu-kqi-air-x-eu-gd','']])await visit(`/products/${h}`,'none','',l);
for(const href of targets){let r=null;
 for(let k=0;k<3;k++){r=await ctx.request.get(`${base}${href}`,{headers:{'user-agent':'mp-gate/1.0'}}).catch(()=>null);if(r&&r.status()===429){await new Promise(z=>setTimeout(z,20000));continue;}break;}
 await new Promise(z=>setTimeout(z,900));
 if(!r||r.status()===429){probs.push(`  ${href}: BLIND (${r?'429':'no response'})`);continue;}const html=await r.text();const rb=(html.match(/<meta name="robots" content="([^"]*)"/)||[])[1];
 judgeTarget(r.status(),rb).forEach(x=>probs.push(`  ${href}: ${x}`));}
await br.close();console.log(`modellinks: ${probs.length} problems`);probs.forEach(x=>console.log(x));process.exit(probs.length?1:0);

// Usage: node precheck_check.mjs <base> [themeId] [--selftest]
// PDP "check before ordering" block (.mp-chk--pre): present (above the buy button) on chargers, batteries, tyres, other parts;
// absent on scooters, helmets, accessories, lights. Charger: battery nominal V and charger output V are SEPARATE chips and the
// text never compares the output with the battery nominal. One warning only. Tyre: one size chip like 9x2,3. 20 languages, phone + PC.
import {chromium} from 'playwright';
const LANGS=['','en','de','fr','it','pt-pt','nl','pl','ru','uk','cs','hu','ro','bg','el','hr','sv','nb','tr','ar'];
const SAMPLES=[
 {h:'cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi',k:'charger',gx:true,all:true},
 {h:'cargador-premium-48v-salida-54-6v-2a-conector-gx16-mi-patin-tienda',k:'charger',gx:false,all:false},
 {h:'neumatico-9x2-3yuanxing',k:'tyre',all:true},
 {h:'bateria-36v-7-8-a-h-para-xiaomi-m365-1s-essential-mi3',k:'battery',all:false},
 {h:'cs001-r-pastilla-resina-20mm-para-xiaomi-2-juegos',k:'part',all:false},
 {h:'casco-csl001-negro-l',k:'none',all:false},
 {h:'patinete-niu-kqi-air-x-eu-gd',k:'none',all:false},
 {h:'gancho-de-abrazadera-negro-32-35mm-para-kugoo-s1',k:'none',all:false},
 {h:'luz-trasera-guardabarros-5-12v-para-max-g30',k:'none',all:false}];
// d = {has, aboveBuy, chips:[{l,v}], body (text outside chips and title), gxLink, warnVisible (old yellow .mp-pd-warn visible), red}
export const judge=(s,d)=>{const e=[];
 if(s.k==='none'){if(d.has)e.push('block shown on a type that must not have it');return e;}
 if(!d.has)return['block missing'];
 if(!d.aboveBuy)e.push('block is not above the buy button');
 if(d.warnVisible)e.push('second (yellow) warning visible together with the block');
 if(s.k==='charger'){
  const num=x=>(String(x).match(/\d+([.,]\d+)?/)||[''])[0];
  if(d.chips.length<2)e.push('charger needs separate battery-voltage and output chips');
  else{const a=num(d.chips[0].v),b=num(d.chips[1].v);if(!a||!b)e.push('charger chips without numbers');else{
   if(a===b&&!/^(48|52|60|36)$/.test(a))e.push('battery and output chips equal');
   // output must never be compared with the battery nominal: body text may not contain the output number or both numbers
   if(new RegExp('(^|\\D)'+b.replace('.','[.,]')+'(\\D|$)').test(d.body))e.push('body text mentions the charger output value (compares output with battery)');
   if(d.chips[0].v===d.chips[1].v&&a!==b)e.push('same chip twice');}}
  if(s.gx&&!d.gxLink)e.push('GX16 adapter hint missing where it fits');
  if(!s.gx&&d.gxLink)e.push('GX16 adapter hint shown where it does not fit');
  if(!d.red)e.push('voltage warning missing');
 }
 if(s.k==='battery'&&!d.red)e.push('voltage warning missing');
 if(s.k==='tyre'){if(d.chips.length!==1||!/^\d+([.,]\d+)?\s*[×x]\s*\d+([.,]\d+)?$/.test(d.chips[0].v.trim()))e.push('tyre needs one size chip like 9×2,3');}
 if(s.k==='part'&&d.chips.length===0&&!d.body)e.push('empty block');
 return e;};
if(process.argv.includes('--selftest')){
 const ch={k:'charger',gx:true};
 const good={has:true,aboveBuy:true,chips:[{l:'Para',v:'36 V'},{l:'Salida',v:'42 V'}],body:'Compara con la etiqueta de tu batería (tensión nominal) y OUTPUT.',gxLink:true,warnVisible:false,red:true};
 const bad1={...good,body:'La salida de 42 V debe coincidir con la tensión de tu batería.'};
 const bad2={...good,chips:[{l:'Voltaje',v:'36 V'}]};
 const bad3={...good,warnVisible:true};
 const bad4={...good,aboveBuy:false};
 const ty={k:'tyre'};const tg={has:true,aboveBuy:true,chips:[{l:'Medida',v:'9×2,3'}],body:'tip',red:false};
 const ok=judge(ch,good).length===0&&judge(ch,bad1).length===1&&judge(ch,bad2).length>=1&&judge(ch,bad3).length===1&&judge(ch,bad4).length===1
  &&judge(ty,tg).length===0&&judge(ty,{...tg,chips:[{l:'a',v:'9 in'},{l:'b',v:'2,3 pulgadas'}]}).length===1
  &&judge({k:'none'},{has:true}).length===1&&judge({k:'none'},{has:false}).length===0&&judge({k:'part'},{has:false}).length===1
  &&judge({k:'charger',gx:false},{...good}).length===1;
 console.log(ok?'selftest ok':'selftest FAILED');process.exit(ok?0:1);}
const [base,tid]=process.argv.slice(2).filter(a=>!a.startsWith('--'));const T=tid?'preview_theme_id='+tid:'';const probs=[];
const grab=()=>{const c=document.querySelector('.mp-chk--pre');if(!c)return {has:false};
 const btn=[...document.querySelectorAll('form[action*="/cart/add"] button[type=submit],button[name=add]')].find(b=>b.offsetParent);
 const top=e=>e.getBoundingClientRect().top+scrollY;
 const chips=[...c.querySelectorAll('.mp-chk__rows li')].map(li=>({l:(li.querySelector('span')?.innerText||'').trim(),v:(li.querySelector('b')?.innerText||'').trim()}));
 const body=[...c.querySelectorAll('.mp-chk__b>p')].filter(p=>!p.classList.contains('mp-chk__t')&&!p.classList.contains('mp-chk__w')).map(p=>p.innerText).join(' ');
 const w=document.querySelector('.mp-pd-warn');
 return {has:true,aboveBuy:btn?top(c)<top(btn):true,chips,body,gxLink:!!c.querySelector('.mp-chk__a'),warnVisible:!!(w&&w.offsetParent),red:!!c.querySelector('.mp-chk__w')};};
const br=await chromium.launch();
for(const w of [390,1280]){
 const ctx=await br.newContext({viewport:{width:w,height:900},userAgent:'mp-gate/1.0',locale:'es-ES'});const pg=await ctx.newPage();
 for(const s of SAMPLES){
  const ls=s.all?LANGS:['','ru','ar'];
  for(const l of ls){
   const u=`${base}/${l?l+'/':''}products/${s.h}?${T}`;
   try{await pg.goto(u,{waitUntil:'load'});}catch(x){probs.push(`  ${w} ${l||'es'} ${s.h}: BLIND (${x.message.slice(0,40)})`);continue;}
   if(/Just a moment|Un momento/i.test(await pg.title())){probs.push(`  ${w} ${l||'es'} ${s.h}: BLIND (Cloudflare challenge)`);continue;}
   await pg.waitForTimeout(700);
   const d=await pg.evaluate(grab);
   judge(s,d).forEach(x=>probs.push(`  ${w} ${l||'es'} ${s.h}: ${x}`));
  }
 }
 await ctx.close();
}
await br.close();console.log(`precheck: ${probs.length} problems`);probs.forEach(x=>console.log(x));process.exit(probs.length?1:0);

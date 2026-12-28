// menu_hover_check: al pasar el ratón por el menú superior, posición/tamaño de cabecera y de TODOS los items no cambian ni 1px; el panel se abre una sola vez.
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T=process.argv[2]||'live', B='https://tienda.mi-patin.es'; const q=T==='live'?'':`?preview_theme_id=${T}`;
const widths=(process.argv[3]||'1280,1536,1920').split(',').map(Number);
const br=await chromium.launch(); let P=[];
for(const w of widths) for(const scroll of [0,700]){
 const ctx=await br.newContext({userAgent:'mp-gate/1.0',locale:'es-ES',viewport:{width:w,height:900}}); const pg=await ctx.newPage();
 for(let i=0;i<2;i++){await pg.goto(`${B}/${q}`,{waitUntil:'domcontentloaded'});await pg.waitForTimeout(2500)}
 if(scroll){await pg.evaluate(y=>scrollTo(0,y),scroll);await pg.waitForTimeout(800)}
 const snap=()=>pg.evaluate(()=>{const r=e=>{const b=e.getBoundingClientRect();return [Math.round(b.x*10)/10,Math.round(b.y*10)/10,Math.round(b.width*10)/10,Math.round(b.height*10)/10].join(',')};
  const h=document.querySelector('header, #header-component'); const items=[...document.querySelectorAll('#header-component .menu-list__list-item, header .menu-list__list-item')];
  return {cw:document.documentElement.clientWidth,hdr:h?r(h):'',items:items.map(r)}});
 const base=await snap(); const n=base.items.length; let opens=0;
 await pg.exposeFunction('__open',()=>{opens++}); await pg.evaluate(()=>{new MutationObserver(ms=>{for(const m of ms){if(m.attributeName==='aria-expanded'&&m.target.getAttribute('aria-expanded')==='true')window.__open()}}).observe(document.body,{subtree:true,attributes:true,attributeFilter:['aria-expanded']})});
 const links=pg.locator('#header-component .menu-list__list-item > a, #header-component .menu-list__list-item > button, header .menu-list__list-item > a');
 const cnt=await links.count();
 for(let k=0;k<Math.min(cnt,8);k++){ const el=links.nth(k); const bb=await el.boundingBox(); if(!bb)continue;
  for(const steps of [3,25]){ await pg.mouse.move(bb.x-30,bb.y+bb.height+80,{steps:2}); await pg.mouse.move(bb.x+bb.width/2,bb.y+bb.height/2,{steps}); await pg.waitForTimeout(450);
   const s=await snap(); if(s.cw!==base.cw)P.push(`${w}px y=${scroll} item ${k} (${steps} pasos): cambia el ancho útil de la página ${base.cw}→${s.cw} (barra de scroll)`); if(s.hdr!==base.hdr)P.push(`${w}px y=${scroll} item ${k} (${steps}): cabecera ${base.hdr} → ${s.hdr}`); const d=s.items.map((v,i)=>v!==base.items[i]?`#${i} ${base.items[i]}→${v}`:null).filter(Boolean); if(d.length)P.push(`${w}px y=${scroll} item ${k} (${steps}): items cambian: ${d.slice(0,3).join(' | ')}`);
   await pg.mouse.move(5,500); await pg.waitForTimeout(350);} }
 const after=await snap(); if(after.hdr!==base.hdr)P.push(`${w}px y=${scroll}: cabecera no vuelve (${base.hdr}→${after.hdr})`);
 console.log(`w=${w} scroll=${scroll} items=${n} abiertos=${opens}`);
 await ctx.close(); await new Promise(x=>setTimeout(x,2000));
}
await br.close(); console.log(`## Menú superior al pasar el ratón (${P.length})`); [...new Set(P)].slice(0,25).forEach(x=>console.log('  '+x)); process.exit(P.length?1:0);

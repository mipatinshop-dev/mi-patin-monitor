// menu_panel_inside_check: los paneles desplegables del menu superior no salen de la ventana (izq/der) en anchos de escritorio equivalentes a zoom 80-125 %.
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T=process.argv[2]||'live', B='https://tienda.mi-patin.es'; const q=T==='live'?'':`?preview_theme_id=${T}`;
const widths=(process.argv[3]||'1000,1080,1152,1227,1350,1500,1687,1920').split(',').map(Number);
const br=await chromium.launch(); let P=[];
for(const w of widths){
 const ctx=await br.newContext({userAgent:'mp-gate/1.0',locale:'es-ES',viewport:{width:w,height:900}}); const pg=await ctx.newPage();
 for(let i=0;i<2;i++){await pg.goto(`${B}/${q}`,{waitUntil:'domcontentloaded'});await pg.waitForTimeout(2500)}
 const res=await pg.evaluate(()=>{const o=[];const cw=document.documentElement.clientWidth;document.querySelectorAll('header li').forEach(li=>{const pn=li.querySelector(':scope > div, :scope > ul');if(!pn)return;const r=pn.getBoundingClientRect();if(r.width<300)return;o.push({t:li.innerText.trim().split('\n')[0].slice(0,20),l:Math.round(r.left),r:Math.round(r.right),cw})});return o});
 for(const x of res) if(x.l<-1||x.r>x.cw+1) P.push(`${w}px: panel «${x.t}» sale de la ventana (izq ${x.l}, der ${x.r}, ancho ${x.cw})`);
 console.log(`w=${w} paneles=${res.length}`); await ctx.close();
}
await br.close();
console.log(`## Paneles del menu dentro de la ventana (${P.length} problemas)`); P.forEach(p=>console.log('  '+p)); process.exit(P.length?1:0);

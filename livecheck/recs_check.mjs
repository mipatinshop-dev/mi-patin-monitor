// recs_check (28.12, Alex): en «También te puede interesar» nunca aparecen consumibles de taller (fundas de cable, juntas aislantes, termorretráctil, cinta, níquel, silicona, conectores sueltos). 30 productos de todos los tipos. Uso: node recs_check.mjs THEME|live [handles...]
// recs_check: «También te puede interesar» (PDP) nunca ofrece consumibles de taller. uso: node recs.mjs THEME|live handle...
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T=process.argv[2], B='https://tienda.mi-patin.es'; const DEF=['soporte-movil-mi-patin-tienda-g81-rojo', 'gancho-de-abrazadera-negro-32-35mm-para-kugoo-s1', 'bolsa-de-material-eva-3l', 'asiento-para-xiaomi-pro-pro2-negro', 'alarma-36-72v', 'bolsa-impermeable-4l-con-soporte-wild-man', 'punos-de-silicona-grises-para-ninebot-es1-es2-es4-2-uds', 'pasador-8-m6x50mm-negro-para-mastil-xiaomi-m365', 'soporte-guardabarros-metalico-10-pulgadas-para-mi3', 'tapa-bateria-xiaomi-m365-1s-essential-mi3', 'neumatico-10x2-6-1-wanda', 'camara-10x2-vr', 'rueda-maciza-ultraligera-10x2-5-6-1-b44-puntos-rojos-nedong', 'maneta-de-freno-con-hall-sin-tensor-l-para-niu', 'freno-de-tambor-ninebot-max-g30', 'cs001-r-pastilla-resina-20mm-para-xiaomi-2-juegos', 'botonera-bsk321-con-intermitentes-luz-y-claxon-con-conector-sm-1-5m', 'acelerador-ninebot-y-xiaomi-rojo-conector-jst-zh', 'display-jp-6-pin-acelerador-de-indicej-p', 'cable-del-cargador-interno-ninebot-max-g30', 'cargador-premium-36v-salida-42v-2a-para-xiaomi-conector-dc-8mm', 'cargador-premium-60v-salida-66-4v-2a-conector-gx16', 'luz-trasera-guardabarros-5-12v-para-max-g30', 'tira-led-rgb-12v', 'chaleco-reflectante-con-bolsillos-ewrv001', 'banda-elastica-reflectante', 'pulsera-reflectante', 'conector-t-dean-amass-con-protector-5m-5f', 'luz-led-recargable-1200-lumen-ewl013', 'manillar-secundario']; const hs=process.argv.length>3?process.argv.slice(3):DEF;
const q=T==='live'?'':`?preview_theme_id=${T}`;
const br=await chromium.launch(); const ctx=await br.newContext({userAgent:'mp-gate/1.0',locale:'es-ES',viewport:{width:1280,height:900}}); const pg=await ctx.newPage();
const BAD=/funda de tela|cubre ?cable|junta (aislante|de fibra)|termorr|cinta adhesiva|n[ií]quel|silicona t|flux nc|fijador|plancha fibra|rollo de esponja|conector con cable|velcro|pegamento|sombrero|gorra|urho|calcetin|banner|bandera|pegatina/i;
let bad=0;
for(const h of hs){ let t='';
 for(let i=0;i<2;i++){await pg.goto(`${B}/products/${h}${q}`,{waitUntil:'domcontentloaded'}); await pg.waitForTimeout(2200);}
 await pg.evaluate(()=>window.scrollTo(0,document.body.scrollHeight)); await pg.waitForTimeout(2500);
 t=await pg.evaluate(()=>{const s=document.body.innerText,i=s.indexOf('También te puede interesar'); if(i<0)return null; return s.slice(i+26,i+26+1500)});
 if(t===null){console.log(h,'NO BLOCK');continue}
 const items=t.split('\n').map(x=>x.trim()).filter(x=>x&&!/^(Añadir|En stock|Precio solo online|[\d.,]+ €)$/.test(x)); const rec=[]; for(const x of items){ if(/^(Ayuda|Envíos)$/.test(x))break; rec.push(x)}
 const b=rec.filter(x=>BAD.test(x)); const kk=rec.map(x=>x.toLowerCase().slice(0,22)); const dp=kk.length-new Set(kk).size; if(dp){b.push('mismo modelo repetido (color/talla)')} bad+=b.length; console.log(h,rec.length+' recs:',rec.join(' | ').slice(0,260), b.length?'  <<BAD':'');
}
await br.close(); console.log('BAD total',bad); process.exit(bad?1:0);

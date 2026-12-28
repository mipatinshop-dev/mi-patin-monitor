// home_rows_check: bloque «Estilo y accesorios» de la home: cada fila 5 productos distintos (sin huecos), enlace «Ver todo» que responde 200, cifra real en la frase de arriba, sin texto sin traducir (ES) en otros idiomas. PC 1280 y móvil 390.
import { createRequire } from 'module';
let chromium; try { ({ chromium } = await import('playwright')); } catch (e) { ({ chromium } = createRequire('/home/user/')('playwright')); }
const T=process.argv[2]||'live', B='https://tienda.mi-patin.es'; const q=T==='live'?'':`?preview_theme_id=${T}`;
const LANGS=(process.argv[3]||'es,en,pt,fr,de,it,nl,el,hr,bg,pl,cs,hu,ro,sv,ru,uk').split(',');
const ES=['Soportes de móvil','Bolsas para tu patinete','Candados y alarmas','Luces para tu patinete','Manillar y potencia','Solo una parte del catálogo'];
const br=await chromium.launch(); const P=[]; let n=0;
for(const lang of LANGS) for(const w of [1280,390]){
 const ctx=await br.newContext({userAgent:'mp-gate/1.0',locale:'es-ES',viewport:{width:w,height:900}}); const pg=await ctx.newPage(); const pre=lang==='es'?'':'/'+lang;
 for(let i=0;i<2;i++){await pg.goto(`${B}${pre}/${q}`,{waitUntil:'domcontentloaded'});await pg.waitForTimeout(2200)}
 const r=await pg.evaluate(()=>{const s=document.querySelector('section.mp-hs--rows'); if(!s)return null; const rows=[...s.querySelectorAll('.mp-hs__hd')].map(h=>{const ul=h.nextElementSibling; const lis=[...ul.querySelectorAll('li')]; const vis=lis.filter(l=>getComputedStyle(l).display!=='none'); const titles=vis.map(l=>(l.querySelector('a[href*="/products/"]')?.textContent||'').trim().replace(/\s+/g,' ')); const links=vis.filter(l=>l.querySelector('a[href*="/products/"]')).length; return {h:h.querySelector('h3').textContent.trim(),all:h.querySelector('a.mp-hs__all')?.getAttribute('href'),n:vis.length,links,dup:titles.length-new Set(titles.map(t=>t.toLowerCase().slice(0,22))).size}}); return {sub:s.querySelector('.mp-h2-sub')?.textContent.trim(),rows,txt:s.innerText}});
 n++; if(!r){P.push(`${lang} ${w}: no hay bloque Estilo y accesorios`);await ctx.close();continue}
 if(r.rows.length<5)P.push(`${lang} ${w}: solo ${r.rows.length} filas`);
 if(!/\d{2,4}/.test(r.sub||'')||/__N__/.test(r.sub||''))P.push(`${lang} ${w}: frase de arriba sin cifra: «${r.sub}»`);
 for(const x of r.rows){ if(x.n<5)P.push(`${lang} ${w}: fila «${x.h}» solo ${x.n} productos (hueco)`); if(x.links<x.n)P.push(`${lang} ${w}: fila «${x.h}» producto sin enlace`); if(x.dup&&lang==='es')P.push(`${lang} ${w}: fila «${x.h}» repite el mismo modelo (solo cambia el color/talla)`); if(!x.all)P.push(`${lang} ${w}: fila «${x.h}» sin enlace «Ver todo»`);
  if(lang!=='es'&&ES.some(e=>x.h.includes(e)))P.push(`${lang} ${w}: título de fila sin traducir «${x.h}»`);}
 if(lang!=='es'&&/Solo una parte del catálogo/.test(r.sub||''))P.push(`${lang} ${w}: frase sin traducir`);
 if(w===1280&&lang==='es'||w===1280&&lang==='ru'){for(const x of r.rows){ if(x.all){const res=await ctx.request.get(new URL(x.all,B).href,{maxRedirects:0}); if(res.status()!==200)P.push(`${lang}: «Ver todo» de «${x.h}» → ${x.all} responde ${res.status()}`)}}}
 await ctx.close(); await new Promise(x=>setTimeout(x,1200));
}
await br.close(); console.log(`## Bloque «Estilo y accesorios» (${P.length} problemas, ${n} páginas)`); P.forEach(x=>console.log('  '+x)); process.exit(P.length?1:0);

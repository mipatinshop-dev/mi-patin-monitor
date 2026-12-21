import {createRequire} from 'module';const require=createRequire('/home/user/');
const {chromium}=require('playwright');
const id=process.argv[2];const langs=['es','en','ru','uk','tr','de','fr','it','pt','pl','nl','el','bg','ro','hu','cs','sv','hr','nb','ar'];
const b=await chromium.launch();let bad=0;
for(const l of langs){
 const c=await b.newContext({viewport:{width:390,height:800},userAgent:'mp-livecheck/1.1',locale:'es-ES'});
 const p=await c.newPage();
 await p.route(/tienda\.mi-patin\.es\/(?!cdn\/)/,async r=>{try{await r.fulfill({response:await r.fetch({maxRedirects:0})})}catch(e){r.continue()}}).catch(()=>{});
 try{
  if(id!=='live') await p.goto('https://tienda.mi-patin.es/?preview_theme_id='+id,{waitUntil:'domcontentloaded'});
  await p.goto('https://tienda.mi-patin.es/'+(l==='es'?'':l+'/'),{waitUntil:'domcontentloaded'});
  await p.waitForTimeout(1500);
  const w=await p.evaluate(()=>{const e=[...document.querySelectorAll('.mp-lgw .mp-logo, svg.mp-logo')].find(x=>x.getBoundingClientRect().width>0);return e?e.getBoundingClientRect().width:-1});
  const ok=w>=70;if(!ok)bad++;console.log(l,Math.round(w),ok?'':'BAD');
 }catch(e){console.log(l,'ERR',e.message.slice(0,60));}
 await c.close();await new Promise(r=>setTimeout(r,2500));
}
{const c=await b.newContext({viewport:{width:390,height:844},userAgent:'mp-livecheck/1.1',locale:'es-ES'});const p=await c.newPage();
 await p.route(/tienda\.mi-patin\.es\/(?!cdn\/)/,async r=>{try{await r.fulfill({response:await r.fetch({maxRedirects:0})})}catch(e){r.continue()}}).catch(()=>{});
 try{if(id!=='live') await p.goto('https://tienda.mi-patin.es/?preview_theme_id='+id,{waitUntil:'domcontentloaded'});await p.goto('https://tienda.mi-patin.es/',{waitUntil:'domcontentloaded'});await p.waitForTimeout(4000);
 const pct=await p.evaluate(()=>{const e=document.querySelector('.shopify-pc__banner__dialog');return e&&getComputedStyle(e).display!=='none'?Math.round(e.getBoundingClientRect().height/innerHeight*100):-1});
 console.log('cookie banner phone %',pct,pct>30?'BAD':'');if(pct>30)bad++;}catch(e){console.log('cookie banner ERR')}await c.close();}
await b.close();console.log('problems',bad);

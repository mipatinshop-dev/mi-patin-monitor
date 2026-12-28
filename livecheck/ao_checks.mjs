// 21.12 ao: audit-3 regression checks. usage: node ao_checks.mjs <themeId|live>
import {createRequire} from 'module';const require=createRequire('/home/user/');
const {chromium}=require('playwright');
const id=process.argv[2];let bad=0;const say=(m)=>{console.log(m);if(/BAD/.test(m))bad++};
const b=await chromium.launch();
async function page(w,h){const c=await b.newContext({viewport:{width:w,height:h},userAgent:'mp-livecheck/1.1',locale:'es-ES'});const p=await c.newPage();
 await p.route(/tienda\.mi-patin\.es\/(?!cdn\/)/,async r=>{try{await r.fulfill({response:await r.fetch({maxRedirects:0})})}catch(e){r.continue()}}).catch(()=>{});
 if(id!=='live')await p.goto('https://tienda.mi-patin.es/?preview_theme_id='+id,{waitUntil:'domcontentloaded'});return p}
const nap=()=>new Promise(r=>setTimeout(r,2500));
let p=await page(1280,800);
await p.goto('https://tienda.mi-patin.es/collections/cargadores',{waitUntil:'domcontentloaded'});await p.waitForTimeout(2500);
say('favicon link: '+await p.evaluate(()=>{const l=document.querySelector('link[rel~=icon]');return l?l.href.slice(-40):'BAD none'}).then(x=>x.startsWith('BAD')?x:x));
say('grid photo fit: '+await p.evaluate(()=>{const i=document.querySelector('li.product-grid__item .product-media__image');if(!i)return 'BAD no image';const f=getComputedStyle(i).objectFit;return f==='contain'?f:'BAD '+f}));
await nap();
await p.goto('https://tienda.mi-patin.es/',{waitUntil:'domcontentloaded'});await p.waitForTimeout(2500);
say('sold-out badge: '+await p.evaluate(()=>{const e=document.querySelector('.mp-h3-sc .is-out .mp-h2-pc__b');if(!e)return 'n/a (no sold-out in row)';const c=getComputedStyle(e).backgroundColor;return c==='rgb(0, 122, 61)'||c==='rgb(10, 122, 61)'?'BAD green '+c:c}));
for(const [u,n] of [["/search?q=cargador","search"],["/cart","cart"]]){await nap();await p.goto("https://tienda.mi-patin.es"+u,{waitUntil:"domcontentloaded"});await p.waitForTimeout(1500);const k=await p.evaluate(()=>document.querySelectorAll("h1").length);say("h1 "+n+": "+k+(k===1?"":" BAD"))}
await nap();await p.goto("https://tienda.mi-patin.es/ar/",{waitUntil:"domcontentloaded"});await p.waitForTimeout(3000);
say("ar units outside ltr: "+await p.evaluate(()=>{const re=/\d+(?:[.,]\d+)?\s?(?:Ah|V|A|W|km)\b/;const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n,c=0;while((n=w.nextNode())){const p=n.parentNode;if(/^(SCRIPT|STYLE|NOSCRIPT)$/.test(p.nodeName))continue;if(re.test(n.nodeValue)&&!p.closest("bdi,[dir=ltr]"))c++}return c===0?"0":"BAD "+c}));
{const c=await b.newContext({viewport:{width:390,height:844},userAgent:"mp-livecheck/1.1",locale:"es-ES"});const q=await c.newPage();
 await q.route(/tienda\.mi-patin\.es\/(?!cdn\/)/,async r=>{try{await r.fulfill({response:await r.fetch({maxRedirects:0})})}catch(e){r.continue()}}).catch(()=>{});
 if(id!=="live")await q.goto("https://tienda.mi-patin.es/?preview_theme_id="+id,{waitUntil:"domcontentloaded"});
 for(const l of ["","de/","el/","ru/"]){await nap();await q.goto("https://tienda.mi-patin.es/"+l,{waitUntil:"domcontentloaded"});await q.waitForTimeout(2000);
  const r=await q.evaluate(()=>{const s=document.querySelector(".mp-sb__row .mp-sb__b span");return s?[s.scrollWidth,s.clientWidth]:null});
  say("search field text "+(l||"es/")+": "+(r?(r[1]>=150?"ok":"BAD cut "+r.join("/")):"n/a"))}await c.close()}
{const c=await b.newContext({viewport:{width:390,height:844},userAgent:"mp-livecheck/1.1",locale:"es-ES"});const q=await c.newPage();
 await q.route(/tienda\.mi-patin\.es\/(?!cdn\/)/,async r=>{try{await r.fulfill({response:await r.fetch({maxRedirects:0})})}catch(e){r.continue()}}).catch(()=>{});
 if(id!=="live")await q.goto("https://tienda.mi-patin.es/?preview_theme_id="+id,{waitUntil:"domcontentloaded"});await nap();
 await q.goto("https://tienda.mi-patin.es/",{waitUntil:"domcontentloaded"});await q.waitForTimeout(2000);
 const g=await q.evaluate(async()=>{for(let i=0;i<8;i++){window.scrollTo(0,document.documentElement.scrollHeight);await new Promise(r=>setTimeout(r,600))}const f=document.querySelector("footer").getBoundingClientRect();return Math.round(document.documentElement.scrollHeight-(f.bottom+scrollY))});
 say("phone strip under footer px: "+g+(g>4?" BAD":""));
 await nap();await q.goto("https://tienda.mi-patin.es/pages/contact",{waitUntil:"domcontentloaded"});await q.waitForTimeout(1500);
 const rq=await q.evaluate(()=>["contact[email]","contact[body]"].map(n=>{const e=document.querySelector("[name=\""+n+"\"]");return e&&e.required}));
 say("contact form required: "+(rq.every(Boolean)?"ok":"BAD "+rq.join(",")));await c.close()}
await nap();await p.goto("https://tienda.mi-patin.es/",{waitUntil:"domcontentloaded"});
for(const h of ["cargador-36v-salida-42v-2a-conector-dc-8mm-para-xiaomi","cargador-60v-salida-66-4v-6-5a-conector-gx16"]){await nap();const r=await p.evaluate(async h=>{const t=await (await fetch("/products/"+h)).text();const d=(t.match(/name="description"\s+content="([^"]*)/)||[])[1]||"";const pr=(t.match(/og:price:amount"\s+content="([^"]*)/)||[])[1]||"";return {dl:d.length,pr}},h);
say("product meta "+h.slice(0,20)+": desc "+r.dl+" price "+r.pr+((r.dl>200||r.dl<20||!/^\d+\.\d{2}$/.test(r.pr))?" BAD":""))}
await nap();const fq=await p.evaluate(async()=>{const t=await (await fetch("/pages/preguntas-frecuentes")).text();return [...t.matchAll(/application\/ld\+json">(.*?)<\/script>/gs)].some(m=>{try{return JSON.parse(m[1])["@type"]==="FAQPage"}catch(e){return false}})});say("FAQPage on faq page: "+(fq?"ok":"BAD missing"));
await b.close();console.log('problems',bad);

(function(){try{
  // Proposal 28.12 (replaces the inline script in layout/theme.liquid; same render of var cur and the map as today).
  // 1) a language button click is remembered as an explicit choice «c:<code>»;
  // 2) no choice yet: browser language, as today (first visit ANY page, later visits only the home «/»);
  // 3) explicit choice wins on the home «/»; deep links (shared product/collection URLs) keep their language after the first visit;
  // 4) bots, previews and the theme editor are never redirected (same list as today) -> Google keeps seeing Spanish at «/» + hreflang.
  if(/preview_theme_id|oseid|_fd=/.test(location.search)||window.Shopify&&Shopify.designMode)return;
  var BOT=/bot|crawl|spider|slurp|lighthouse|google|bing|yandex|baidu|duckduck|facebookexternal|preview|headless|playwright|puppeteer|chrome-lighthouse/i;
  if(BOT.test(navigator.userAgent))return;
  document.addEventListener('click',function(e){var b=e.target&&e.target.closest&&e.target.closest('.mp-lang-btn');
    if(b&&b.value){try{localStorage.setItem('mp_lang','c:'+b.value)}catch(x){}}},true);
  var cur="es";
  if(cur!=='es')return;
  var st=localStorage.getItem('mp_lang'),first=!st,choice=st&&st.indexOf('c:')===0?st.slice(2):null;
  if(first)localStorage.setItem('mp_lang','auto');
  if(!first&&location.pathname!=='/')return;
  var map={};"es|\/,en|\/en,pt-pt|\/pt,fr|\/fr,de|\/de,it|\/it,nl|\/nl,el|\/el,hr|\/hr,bg|\/bg,pl|\/pl,cs|\/cs,hu|\/hu,ro|\/ro,sv|\/sv,ru|\/ru,uk|\/uk,".split(',').forEach(function(x){if(x){var p=x.split('|');map[p[0]]=p[1];}});
  var target=null;
  if(choice){var c=choice.toLowerCase();if(map[c])target=c;}
  else{
    var langs=navigator.languages&&navigator.languages.length?navigator.languages:[navigator.language||''];
    for(var i=0;i<langs.length&&!target;i++){
      var l=(langs[i]||'').toLowerCase(),b=l.split('-')[0];if(b==='no'||b==='nn')b='nb';
      if(map[l])target=l;else if(map[b])target=b;else for(var k in map){if(k.split('-')[0]===b){target=k;break;}}
    }
  }
  if(!target||target==='es')return;
  var root=map[target];if(!root||root==='/')return;
  location.replace(root+(location.pathname==='/'?'':location.pathname)+location.search+location.hash);
}catch(e){}})();

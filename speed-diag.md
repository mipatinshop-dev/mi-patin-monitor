# speed-diag 2026-12-18T12:26:01Z

| página | score | FCP | LCP | TBT | CLS | peso | DOM | LCP real sin simular |
|---|---|---|---|---|---|---|---|---|
| / · mobile · vivo | 38 | 3.2 | 8.2 | 1469 | 0.010 | 2503 KB | 5943 | 2.30 |
| / · mobile · copia 214214148441 | 76 | 2.8 | 4.7 | 107 | 0.000 | 2230 KB | 5276 | 1.11 |
| /collections/cargadores · mobile · vivo | 68 | 2.9 | 5.5 | 238 | 0.000 | 2548 KB | 5514 | 0.73 |
| /collections/cargadores · mobile · copia 214214148441 | 60 | 3.6 | 5.7 | 421 | 0.000 | 2278 KB | 4790 | 1.05 |
| /products/cargador-36v-3a-original-ninebot-g65 · mobile · vivo | 65 | 3.3 | 7.4 | 189 | 0.004 | 3088 KB | 3391 | 0.69 |
| /products/cargador-36v-3a-original-ninebot-g65 · mobile · copia 214214148441 | 59 | 3.7 | 8.2 | 271 | 0.004 | 2885 KB | 2832 | 1.12 |

## / · mobile · vivo
final URL: https://tienda.mi-patin.es/
score **38** · FCP 3.2 s · LCP **8.2 s** · TBT 1469 ms · CLS 0.010 · SI 6.2 s · TTFB 175 ms · 2503 KB · DOM 5943
sin simular (red rápida del servidor de pruebas): FCP 1.52 s · LCP 2.30 s · DOMContentLoaded 0.02 s · load 3.32 s
- LCP element: `<h1 class="mp-h2-hero__h">` (section.mp-h2-hero > div.mp-wrap > div.mp-va-txt > h1.mp-h2-hero__h)
  - TTFB: 456 ms (6%)
  - Load Delay: 0 ms (0%)
  - Load Time: 0 ms (0%)
  - Render Delay: 7734 ms (94%)
### Bloquean el primer pintado (6)
- /cdn/shop/t/38/assets/mp-mega.css · 3 KB · 478 ms
- /cdn/shop/t/38/assets/mp-ui.css · 9 KB · 792 ms
- /cdn/shop/t/38/assets/mp-h2.css · 6 KB · 635 ms
- /cdn/shop/t/38/assets/base.css · 7 KB · 635 ms
- /cdn/shop/t/38/compiled_assets/styles.css · 22 KB · 1107 ms
- n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css · 3 KB · 478 ms
### Red: 417 peticiones, 2503 KB
- Other: 192 · 1153 KB
- Script: 147 · 730 KB
- Image: 21 · 188 KB
- Font: 4 · 181 KB
- Document: 4 · 136 KB
- Stylesheet: 10 · 66 KB
- Fetch: 26 · 42 KB
- Ping: 5 · 5 KB
- ?: 1 · 1 KB
- XHR: 1 · 0 KB
- Preflight: 6 · 0 KB
hosts: tienda.mi-patin.es 305/2024 KB, cdn.shopify.com 51/200 KB, www.googletagmanager.com 1/161 KB, shopify-assets.shopifycdn.com 33/93 KB, shop.app 4/24 KB, www.merchant-center-analytics.goog 1/1 KB, otlp-http-production.shopifysvc.com 15/1 KB, monorail-edge.shopifysvc.com 5/0 KB, error-analytics-sessions-production.shopifysvc.com 2/0 KB
### 15 más pesadas
- Other 392 KB · VeryLow · inicio 3463 ms · /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.CP9enDle.js
- Script 161 KB · Low · inicio 1847 ms · https://www.googletagmanager.com/gtag/js
- Document 110 KB · VeryHigh · inicio 0 ms · /
- Script 89 KB · Low · inicio 989 ms · /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js
- Font 63 KB · VeryHigh · inicio 2699 ms · s://cdn.shopify.com/shop-assets/static_uploads/shoplift/GTStandard-MMedium.woff2
- Other 48 KB · VeryLow · inicio 3696 ms · /cdn/shopifycloud/checkout-web/assets/c1/55ee7703.0P5zzi9M.js
- Other 42 KB · VeryLow · inicio 4996 ms · /cdn/shopifycloud/checkout-web/assets/c1/9b9642cb.7FlYFS-A.js
- Font 40 KB · VeryHigh · inicio 1468 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · inicio 1817 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
- Font 39 KB · VeryHigh · inicio 1468 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Other 37 KB · VeryLow · inicio 3363 ms · /cdn/shopifycloud/checkout-web/assets/c1/630ba094.D1lvtIZ0.js
- Script 35 KB · Low · inicio 987 ms · /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js
- Script 35 KB · High · inicio 2372 ms · /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js
- Other 35 KB · VeryLow · inicio 4080 ms · /cdn/shopifycloud/checkout-web/assets/c1/37a7e47a.D6rJZRxq.js
- Other 34 KB · VeryLow · inicio 3546 ms · /cdn/shopifycloud/checkout-web/assets/c1/c639b2b4.ChVndHKC.js
### Alta prioridad antes del LCP (144, 732 KB)
- Document 110 KB · VeryHigh · 0→878 ms · /
- Stylesheet 1 KB · VeryHigh · 490→507 ms · /cdn/shop/t/38/assets/overflow-list.css
- Stylesheet 7 KB · VeryHigh · 490→536 ms · /cdn/shop/t/38/assets/base.css
- Stylesheet 9 KB · VeryHigh · 490→577 ms · /cdn/shop/t/38/assets/mp-ui.css
- Stylesheet 6 KB · VeryHigh · 491→572 ms · /cdn/shop/t/38/assets/mp-h2.css
- Script 1 KB · High · 496→534 ms · /cdn/shop/t/38/assets/standard-actions-override.js
- Script 1 KB · High · 497→578 ms · /cdn/shop/t/38/assets/page-view-event.js
- Script 3 KB · High · 624→642 ms · https://cdn.shopify.com/storefront/standard-events.js
- Script 1 KB · High · 861→899 ms · /cdn/shop/t/38/assets/scroll-container.js
- Script 1 KB · High · 893→906 ms · shopify.com/shopifycloud/shop-js/modules/v2/loader.init-shop-cart-sync.es.esm.js
- Stylesheet 3 KB · VeryHigh · 902→912 ms · n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css
- Stylesheet 22 KB · VeryHigh · 902→919 ms · /cdn/shop/t/38/compiled_assets/styles.css
- Stylesheet 3 KB · VeryHigh · 915→991 ms · /cdn/shop/t/38/assets/mp-mega.css
- Script 2 KB · High · 916→994 ms · /cdn/shop/t/38/assets/header.js
- Image 13 KB · High · 916→967 ms · /cdn/shop/files/NIU100P_1.jpg
- Script 4 KB · High · 917→951 ms · https://cdn.shopify.com/storefront/standard-actions.js
- Script 1 KB · High · 943→976 ms · om/shopifycloud/shop-js/modules/v2/client.init-shop-cart-sync_DlWAp0z4.es.esm.js
- Script 0 KB · High · 944→969 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.document_DMcRsBXN.esm.js
- Script 1 KB · High · 944→964 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.window_CAbVMZox.esm.js
- Script 0 KB · High · 944→961 ms · tps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.init_Ca607lfZ.esm.js
- Script 16 KB · High · 944→968 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js
- Script 0 KB · High · 944→973 ms · y.com/shopifycloud/shop-js/modules/v2/chunk.networkErrorMessages_Du380vAr.esm.js
- Script 4 KB · High · 944→976 ms · ify.com/shopifycloud/shop-js/modules/v2/client.shop-cart-sync_l1uass6Z.es.esm.js
- Script 0 KB · High · 944→971 ms · ify.com/shopifycloud/shop-js/modules/v2/chunk.defineInitFunction_DyjeAYT_.esm.js
- Script 5 KB · High · 945→974 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.casing_U_9x-Om3.esm.js
- Script 1 KB · High · 945→976 ms · https://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.v4_C3N_0s0v.esm.js
- Script 3 KB · High · 945→975 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.utils_DutSSBUO.esm.js
- Script 0 KB · High · 945→975 ms · m/shopifycloud/shop-js/modules/v2/chunk.useUserRecognitionSignal_DuqHBBBf.esm.js
- Script 0 KB · High · 945→975 ms · ://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.storage_n5jjEbMM.esm.js
- Script 0 KB · High · 946→974 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.hooks_llwQApgX.esm.js
- Script 0 KB · High · 946→975 ms · /cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.authorize_DF9pVX5v.esm.js
- Script 1 KB · High · 946→976 ms · opify.com/shopifycloud/shop-js/modules/v2/chunk.useEventListener_CuzH5KV0.esm.js
- Script 1 KB · High · 947→976 ms · cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.validators_BbO3UEjF.esm.js
- Font 40 KB · VeryHigh · 1468→1480 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · 1468→1482 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Script 1 KB · High · 1496→1530 ms · /cdn/shop/t/38/assets/view-event-elements.js
- Script 1 KB · High · 1497→1529 ms · /cdn/shop/t/38/assets/performance.js
- Script 1 KB · High · 1497→1535 ms · /cdn/shop/t/38/assets/variant-resolution.js
- Preflight 0 KB · High · 1628→1723 ms · https://otlp-http-production.shopifysvc.com/v1/metrics
- Preflight 0 KB · High · 1673→1746 ms · https://otlp-http-production.shopifysvc.com/v1/metrics
documento HTML: 110 KB transferido, 687 KB descomprimido
### Hilo principal
- Script Evaluation: 3774 ms
- Other: 3315 ms
- Style & Layout: 2237 ms
- Parse HTML & CSS: 407 ms
- Rendering: 186 ms
- Script Parsing & Compilation: 122 ms
- Garbage Collection: 24 ms
### JS por archivo (CPU)
- /: total 4057 ms, script 742 ms
- Unattributable: total 2237 ms, script 178 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js: total 1303 ms, script 1133 ms
- //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js: total 408 ms, script 225 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js: total 351 ms, script 292 ms
- https://cdn.shopify.com/storefront/web-components/account.js: total 327 ms, script 140 ms
- /cdn/shopifycloud/storefront/assets/shopify_pay/storefront-ca187c03.js: total 324 ms, script 319 ms
- https://www.googletagmanager.com/gtag/js: total 129 ms, script 108 ms
- /checkouts/internal/preloads.js: total 124 ms, script 123 ms
### Terceros
- Shopify: 293 KB, bloqueo 215 ms
- Google Tag Manager: 161 KB, bloqueo 70 ms
- shop.app: 24 KB, bloqueo 0 ms
- merchant-center-analytics.goog: 1 KB, bloqueo 0 ms
### Saltos de maquetación
- 0.007 · `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 314 150" class="mp-logo" role="img" aria-label="Mi Patín Tienda">`
- 0.003 · `<search-button class="search-action search-action--hidden-on-menu">`
### JS sin usar (3) Est savings of 130 KiB
- https://www.googletagmanager.com/gtag/js · 73 KB
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 36 KB
- /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js · 21 KB
### CSS sin usar (1) Est savings of 19 KiB
- /cdn/shop/t/38/compiled_assets/styles.css · 19 KB
### Tareas largas (20) 20 long tasks found
- / · 0 KB · 671 ms
- Unattributable · 0 KB · 482 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 430 ms
- / · 0 KB · 355 ms
- /cdn/shopifycloud/storefront/assets/shopify_pay/storefront-ca187c03.js · 0 KB · 324 ms
- Unattributable · 0 KB · 264 ms
- / · 0 KB · 193 ms
- //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js · 0 KB · 181 ms

## / · mobile · copia 214214148441
final URL: https://tienda.mi-patin.es/?pb=0
score **76** · FCP 2.8 s · LCP **4.7 s** · TBT 107 ms · CLS 0.000 · SI 4.2 s · TTFB 139 ms · 2230 KB · DOM 5276
sin simular (red rápida del servidor de pruebas): FCP 1.05 s · LCP 1.11 s · DOMContentLoaded 0.00 s · load 1.77 s
warnings: The page may not be loading as expected because your test URL (https://tienda.mi-patin.es/?preview_theme_id=214214148441&pb=0) was redirected to https://tienda.
- LCP element: `<h1 class="mp-h2-hero__h">` (section.mp-h2-hero > div.mp-wrap > div.mp-va-txt > h1.mp-h2-hero__h)
  - TTFB: 457 ms (10%)
  - Load Delay: 0 ms (0%)
  - Load Time: 0 ms (0%)
  - Render Delay: 4273 ms (90%)
### Bloquean el primer pintado (6)
- /cdn/shop/t/39/compiled_assets/styles.css · 22 KB · 630 ms
- /cdn/shop/t/39/assets/mp-h2.css · 6 KB · 786 ms
- /cdn/shop/t/39/assets/mp-mega.css · 3 KB · 630 ms
- /cdn/shop/t/39/assets/mp-ui.css · 9 KB · 942 ms
- /cdn/shop/t/39/assets/base.css · 7 KB · 786 ms
- n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css · 3 KB · 474 ms
### Red: 330 peticiones, 2230 KB
- Other: 192 · 1154 KB
- Script: 91 · 593 KB
- Image: 15 · 161 KB
- Font: 3 · 118 KB
- Document: 3 · 110 KB
- Stylesheet: 7 · 52 KB
- Fetch: 13 · 36 KB
- Ping: 4 · 4 KB
- ?: 1 · 1 KB
- Preflight: 1 · 0 KB
hosts: tienda.mi-patin.es 297/1993 KB, www.googletagmanager.com 1/160 KB, cdn.shopify.com 23/75 KB, www.merchant-center-analytics.goog 1/1 KB, otlp-http-production.shopifysvc.com 5/0 KB, shop.app 3/0 KB
### 15 más pesadas
- Other 392 KB · VeryLow · inicio 1982 ms · /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.CP9enDle.js
- Script 160 KB · Low · inicio 1334 ms · https://www.googletagmanager.com/gtag/js
- Document 108 KB · VeryHigh · inicio 104 ms · /
- Script 89 KB · Low · inicio 1038 ms · /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js
- Other 48 KB · VeryLow · inicio 2157 ms · /cdn/shopifycloud/checkout-web/assets/c1/55ee7703.0P5zzi9M.js
- Other 42 KB · VeryLow · inicio 3410 ms · /cdn/shopifycloud/checkout-web/assets/c1/9b9642cb.7FlYFS-A.js
- Font 40 KB · VeryHigh · inicio 1050 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · inicio 1082 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
- Font 39 KB · VeryHigh · inicio 1050 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Other 37 KB · VeryLow · inicio 1842 ms · /cdn/shopifycloud/checkout-web/assets/c1/630ba094.D1lvtIZ0.js
- Script 35 KB · Low · inicio 1035 ms · /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js
- Script 35 KB · High · inicio 1494 ms · /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js
- Other 35 KB · VeryLow · inicio 2448 ms · /cdn/shopifycloud/checkout-web/assets/c1/37a7e47a.D6rJZRxq.js
- Other 34 KB · VeryLow · inicio 2050 ms · /cdn/shopifycloud/checkout-web/assets/c1/c639b2b4.ChVndHKC.js
- Other 34 KB · VeryLow · inicio 1604 ms · /cdn/shop/t/39/compiled_assets/styles.css
### Alta prioridad antes del LCP (65, 500 KB)
- None 1 KB · VeryHigh · 0→104 ms · /
- Document 108 KB · VeryHigh · 104→730 ms · /
- Stylesheet 1 KB · VeryHigh · 289→392 ms · /cdn/shop/t/39/assets/overflow-list.css
- Stylesheet 7 KB · VeryHigh · 290→362 ms · /cdn/shop/t/39/assets/base.css
- Stylesheet 9 KB · VeryHigh · 290→381 ms · /cdn/shop/t/39/assets/mp-ui.css
- Stylesheet 6 KB · VeryHigh · 290→404 ms · /cdn/shop/t/39/assets/mp-h2.css
- Stylesheet 3 KB · VeryHigh · 290→397 ms · /cdn/shop/t/39/assets/mp-mega.css
- Script 1 KB · High · 291→399 ms · /cdn/shop/t/39/assets/standard-actions-override.js
- Script 1 KB · High · 291→412 ms · /cdn/shop/t/39/assets/page-view-event.js
- Script 4 KB · High · 417→432 ms · https://cdn.shopify.com/storefront/standard-events.js
- Script 1 KB · High · 731→746 ms · shopify.com/shopifycloud/shop-js/modules/v2/loader.init-shop-cart-sync.es.esm.js
- Stylesheet 3 KB · VeryHigh · 732→745 ms · n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css
- Stylesheet 22 KB · VeryHigh · 732→1013 ms · /cdn/shop/t/39/compiled_assets/styles.css
- Script 2 KB · High · 737→837 ms · /cdn/shop/t/39/assets/header.js
- Image 13 KB · High · 738→756 ms · /cdn/shop/files/NIU100P_1.jpg
- Script 5 KB · High · 739→756 ms · https://cdn.shopify.com/storefront/standard-actions.js
- Script 2 KB · High · 748→762 ms · om/shopifycloud/shop-js/modules/v2/client.init-shop-cart-sync_DlWAp0z4.es.esm.js
- Script 1 KB · High · 748→762 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.document_DMcRsBXN.esm.js
- Script 1 KB · High · 748→763 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.window_CAbVMZox.esm.js
- Script 1 KB · High · 748→765 ms · tps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.init_Ca607lfZ.esm.js
- Script 17 KB · High · 748→767 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js
- Script 1 KB · High · 749→774 ms · y.com/shopifycloud/shop-js/modules/v2/chunk.networkErrorMessages_Du380vAr.esm.js
- Script 5 KB · High · 749→767 ms · ify.com/shopifycloud/shop-js/modules/v2/client.shop-cart-sync_l1uass6Z.es.esm.js
- Script 1 KB · High · 749→774 ms · ify.com/shopifycloud/shop-js/modules/v2/chunk.defineInitFunction_DyjeAYT_.esm.js
- Script 5 KB · High · 749→772 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.casing_U_9x-Om3.esm.js
- Script 1 KB · High · 750→770 ms · https://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.v4_C3N_0s0v.esm.js
- Script 4 KB · High · 750→773 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.utils_DutSSBUO.esm.js
- Script 1 KB · High · 750→776 ms · m/shopifycloud/shop-js/modules/v2/chunk.useUserRecognitionSignal_DuqHBBBf.esm.js
- Script 1 KB · High · 750→774 ms · ://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.storage_n5jjEbMM.esm.js
- Script 1 KB · High · 750→775 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.hooks_llwQApgX.esm.js
- Script 1 KB · High · 751→775 ms · /cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.authorize_DF9pVX5v.esm.js
- Script 1 KB · High · 751→778 ms · opify.com/shopifycloud/shop-js/modules/v2/chunk.useEventListener_CuzH5KV0.esm.js
- Script 1 KB · High · 751→775 ms · cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.validators_BbO3UEjF.esm.js
- Script 1 KB · High · 828→915 ms · /cdn/shop/t/39/assets/scroll-container.js
- Font 39 KB · VeryHigh · 1050→1072 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Font 40 KB · VeryHigh · 1050→1073 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · 1082→1096 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
- Image 6 KB · High · 1081→1190 ms · /cdn/shop/files/8435764455759_2_copia_02da26a0-8531-46cc-b661-cb16a94f4d0d.jpg
- Image 7 KB · High · 1082→1176 ms · /cdn/shop/files/19081.jpg
- Preflight 0 KB · High · 1216→1311 ms · https://otlp-http-production.shopifysvc.com/v1/metrics
documento HTML: 1 KB transferido, 0 KB descomprimido
### Hilo principal
- Other: 1733 ms
- Script Evaluation: 1447 ms
- Style & Layout: 576 ms
- Parse HTML & CSS: 185 ms
- Script Parsing & Compilation: 135 ms
- Rendering: 127 ms
- Garbage Collection: 26 ms
### JS por archivo (CPU)
- /: total 1291 ms, script 156 ms
- Unattributable: total 1252 ms, script 168 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js: total 523 ms, script 357 ms
- https://www.googletagmanager.com/gtag/js: total 160 ms, script 127 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js: total 87 ms, script 75 ms
- //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js: total 61 ms, script 41 ms
### Terceros
- Google Tag Manager: 160 KB, bloqueo 103 ms
- Shopify: 75 KB, bloqueo 0 ms
- merchant-center-analytics.goog: 1 KB, bloqueo 0 ms
- shop.app: 0 KB, bloqueo 0 ms
### JS sin usar (3) Est savings of 130 KiB
- https://www.googletagmanager.com/gtag/js · 72 KB
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 36 KB
- /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js · 21 KB
### CSS sin usar (1) Est savings of 19 KiB
- /cdn/shop/t/39/compiled_assets/styles.css · 19 KB
### Tareas largas (9) 9 long tasks found
- https://www.googletagmanager.com/gtag/js · 0 KB · 153 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 118 ms
- Unattributable · 0 KB · 108 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js · 0 KB · 75 ms
- Unattributable · 0 KB · 68 ms
- / · 0 KB · 63 ms
- / · 0 KB · 59 ms
- / · 0 KB · 56 ms

## /collections/cargadores · mobile · vivo
final URL: https://tienda.mi-patin.es/collections/cargadores
score **68** · FCP 2.9 s · LCP **5.5 s** · TBT 238 ms · CLS 0.000 · SI 4.2 s · TTFB 147 ms · 2548 KB · DOM 5514
sin simular (red rápida del servidor de pruebas): FCP 0.69 s · LCP 0.73 s · DOMContentLoaded 0.00 s · load 1.39 s
- LCP element: `<h1>` (div.spacing-style > div#shopify-block-ANVQvYlh0eFFDdDEzO__text_tqQTNE > div.spacing-style > h1)
  - TTFB: 454 ms (8%)
  - Load Delay: 0 ms (0%)
  - Load Time: 0 ms (0%)
  - Render Delay: 5024 ms (92%)
### Bloquean el primer pintado (6)
- /cdn/shop/t/38/compiled_assets/styles.css · 34 KB · 1263 ms
- /cdn/shop/t/38/assets/mp-ui.css · 9 KB · 791 ms
- /cdn/shop/t/38/assets/mp-mega.css · 3 KB · 634 ms
- n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css · 3 KB · 476 ms
- /cdn/shop/t/38/assets/mp-h2.css · 6 KB · 791 ms
- /cdn/shop/t/38/assets/base.css · 7 KB · 791 ms
### Red: 417 peticiones, 2548 KB
- Other: 188 · 1132 KB
- Script: 154 · 777 KB
- Font: 4 · 182 KB
- Document: 4 · 150 KB
- Image: 17 · 129 KB
- Fetch: 29 · 95 KB
- Stylesheet: 10 · 78 KB
- Ping: 4 · 4 KB
- ?: 1 · 1 KB
- XHR: 1 · 0 KB
- Preflight: 5 · 0 KB
hosts: tienda.mi-patin.es 303/2032 KB, cdn.shopify.com 52/236 KB, www.googletagmanager.com 1/160 KB, shopify-assets.shopifycdn.com 33/92 KB, shop.app 4/24 KB, monorail-edge.shopifysvc.com 5/2 KB, www.merchant-center-analytics.goog 2/1 KB, otlp-http-production.shopifysvc.com 13/0 KB, error-analytics-sessions-production.shopifysvc.com 2/0 KB, data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAABNEAAABkBAMAAABayruYAAAAJFBMVEUAAADa2tr/////9/e6urpTU… 1/0 KB
### 15 más pesadas
- Other 389 KB · VeryLow · inicio 1640 ms · /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.CUglJPn3.js
- Script 160 KB · Low · inicio 943 ms · https://www.googletagmanager.com/gtag/js
- Document 124 KB · VeryHigh · inicio 0 ms · /collections/cargadores
- Script 89 KB · Low · inicio 637 ms · /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js
- Font 64 KB · VeryHigh · inicio 1554 ms · s://cdn.shopify.com/shop-assets/static_uploads/shoplift/GTStandard-MMedium.woff2
- Fetch 49 KB · High · inicio 1078 ms · /collections/cargadores
- Other 48 KB · VeryLow · inicio 1739 ms · /cdn/shopifycloud/checkout-web/assets/c1/55ee7703.OAp7WI9p.js
- Other 41 KB · VeryLow · inicio 3239 ms · /cdn/shopifycloud/checkout-web/assets/c1/9b9642cb.CrUWkSyV.js
- Font 40 KB · VeryHigh · inicio 681 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · inicio 681 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
- Font 39 KB · VeryHigh · inicio 681 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Other 37 KB · VeryLow · inicio 1465 ms · /cdn/shopifycloud/checkout-web/assets/c1/630ba094.G3qghNAm.js
- Script 35 KB · Low · inicio 634 ms · /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js
- Script 35 KB · High · inicio 1178 ms · /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js
- Other 34 KB · VeryLow · inicio 2239 ms · /cdn/shopifycloud/checkout-web/assets/c1/37a7e47a.DXU0cKqi.js
### Alta prioridad antes del LCP (143, 828 KB)
- Document 124 KB · VeryHigh · 0→582 ms · /collections/cargadores
- Stylesheet 1 KB · VeryHigh · 175→187 ms · /cdn/shop/t/38/assets/overflow-list.css
- Stylesheet 7 KB · VeryHigh · 177→192 ms · /cdn/shop/t/38/assets/base.css
- Stylesheet 9 KB · VeryHigh · 177→197 ms · /cdn/shop/t/38/assets/mp-ui.css
- Stylesheet 6 KB · VeryHigh · 177→193 ms · /cdn/shop/t/38/assets/mp-h2.css
- Script 1 KB · High · 177→194 ms · /cdn/shop/t/38/assets/standard-actions-override.js
- Script 1 KB · High · 177→194 ms · /cdn/shop/t/38/assets/page-view-event.js
- Script 4 KB · High · 201→214 ms · https://cdn.shopify.com/storefront/standard-events.js
- Script 1 KB · High · 377→395 ms · /cdn/shop/t/38/assets/scroll-container.js
- Script 1 KB · High · 392→404 ms · /cdn/shop/t/38/assets/view-event-elements.js
- Script 1 KB · High · 408→422 ms · /cdn/shop/t/38/assets/performance.js
- Script 1 KB · High · 408→423 ms · /cdn/shop/t/38/assets/variant-resolution.js
- Script 1 KB · High · 581→593 ms · shopify.com/shopifycloud/shop-js/modules/v2/loader.init-shop-cart-sync.es.esm.js
- Stylesheet 3 KB · VeryHigh · 584→595 ms · n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css
- Stylesheet 34 KB · VeryHigh · 584→615 ms · /cdn/shop/t/38/compiled_assets/styles.css
- Stylesheet 3 KB · VeryHigh · 594→611 ms · /cdn/shop/t/38/assets/mp-mega.css
- Script 2 KB · High · 594→613 ms · /cdn/shop/t/38/assets/header.js
- Script 5 KB · High · 594→644 ms · https://cdn.shopify.com/storefront/standard-actions.js
- Script 2 KB · High · 605→666 ms · om/shopifycloud/shop-js/modules/v2/client.init-shop-cart-sync_DlWAp0z4.es.esm.js
- Script 1 KB · High · 605→668 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.document_DMcRsBXN.esm.js
- Script 1 KB · High · 606→668 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.window_CAbVMZox.esm.js
- Script 1 KB · High · 606→669 ms · tps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.init_Ca607lfZ.esm.js
- Script 17 KB · High · 606→669 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js
- Script 1 KB · High · 607→669 ms · y.com/shopifycloud/shop-js/modules/v2/chunk.networkErrorMessages_Du380vAr.esm.js
- Script 5 KB · High · 607→670 ms · ify.com/shopifycloud/shop-js/modules/v2/client.shop-cart-sync_l1uass6Z.es.esm.js
- Script 1 KB · High · 607→670 ms · ify.com/shopifycloud/shop-js/modules/v2/chunk.defineInitFunction_DyjeAYT_.esm.js
- Script 5 KB · High · 607→670 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.casing_U_9x-Om3.esm.js
- Script 1 KB · High · 608→670 ms · https://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.v4_C3N_0s0v.esm.js
- Script 4 KB · High · 608→683 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.utils_DutSSBUO.esm.js
- Script 1 KB · High · 608→684 ms · m/shopifycloud/shop-js/modules/v2/chunk.useUserRecognitionSignal_DuqHBBBf.esm.js
- Script 1 KB · High · 608→684 ms · ://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.storage_n5jjEbMM.esm.js
- Script 1 KB · High · 609→685 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.hooks_llwQApgX.esm.js
- Script 1 KB · High · 609→686 ms · /cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.authorize_DF9pVX5v.esm.js
- Script 1 KB · High · 609→686 ms · opify.com/shopifycloud/shop-js/modules/v2/chunk.useEventListener_CuzH5KV0.esm.js
- Script 1 KB · High · 610→686 ms · cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.validators_BbO3UEjF.esm.js
- Font 39 KB · VeryHigh · 681→694 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Font 40 KB · VeryHigh · 681→697 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · 681→693 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
- Fetch 2 KB · High · 725→919 ms · /collections/cargadores
- Script 2 KB · High · 751→826 ms · /cdn/shop/t/38/assets/money-formatting.js
documento HTML: 124 KB transferido, 1133 KB descomprimido
### Hilo principal
- Other: 2503 ms
- Script Evaluation: 1800 ms
- Style & Layout: 1182 ms
- Parse HTML & CSS: 243 ms
- Script Parsing & Compilation: 178 ms
- Rendering: 121 ms
- Garbage Collection: 73 ms
### JS por archivo (CPU)
- /collections/cargadores: total 2066 ms, script 167 ms
- Unattributable: total 1702 ms, script 191 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js: total 632 ms, script 394 ms
- https://www.googletagmanager.com/gtag/js: total 293 ms, script 165 ms
- //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js: total 198 ms, script 135 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js: total 151 ms, script 77 ms
- https://cdn.shopify.com/storefront/web-components/account.js: total 98 ms, script 37 ms
- /cdn/shopifycloud/storefront/assets/shop_events_listener-819172a8.js: total 65 ms, script 64 ms
### Terceros
- Google Tag Manager: 160 KB, bloqueo 231 ms
- Shopify: 330 KB, bloqueo 12 ms
- shop.app: 24 KB, bloqueo 0 ms
- merchant-center-analytics.goog: 1 KB, bloqueo 0 ms
### JS sin usar (3) Est savings of 130 KiB
- https://www.googletagmanager.com/gtag/js · 72 KB
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 36 KB
- /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js · 21 KB
### CSS sin usar (1) Est savings of 30 KiB
- /cdn/shop/t/38/compiled_assets/styles.css · 30 KB
### Tareas largas (12) 12 long tasks found
- https://www.googletagmanager.com/gtag/js · 0 KB · 281 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 98 ms
- /collections/cargadores · 0 KB · 78 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 72 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js · 0 KB · 66 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 63 ms
- //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js · 0 KB · 62 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 61 ms

## /collections/cargadores · mobile · copia 214214148441
final URL: https://tienda.mi-patin.es/collections/cargadores?pb=0
score **60** · FCP 3.6 s · LCP **5.7 s** · TBT 421 ms · CLS 0.000 · SI 4.0 s · TTFB 2 ms · 2278 KB · DOM 4790
sin simular (red rápida del servidor de pruebas): FCP 1.01 s · LCP 1.05 s · DOMContentLoaded 1.47 s · load 1.69 s
warnings: The page may not be loading as expected because your test URL (https://tienda.mi-patin.es/collections/cargadores?preview_theme_id=214214148441&pb=0) was redirec
- LCP element: `<h1>` (div.spacing-style > div#shopify-block-AZ1ViVlJ5WC8rVXBGY__text_tqQTNE > div.spacing-style > h1)
  - TTFB: 455 ms (8%)
  - Load Delay: 0 ms (0%)
  - Load Time: 0 ms (0%)
  - Render Delay: 5285 ms (92%)
### Bloquean el primer pintado (6)
- /cdn/shop/t/39/compiled_assets/styles.css · 34 KB · 1096 ms
- n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css · 3 KB · 473 ms
- /cdn/shop/t/39/assets/mp-mega.css · 3 KB · 629 ms
- /cdn/shop/t/39/assets/mp-h2.css · 6 KB · 784 ms
- /cdn/shop/t/39/assets/base.css · 7 KB · 784 ms
- /cdn/shop/t/39/assets/mp-ui.css · 9 KB · 940 ms
### Red: 345 peticiones, 2278 KB
- Other: 192 · 1140 KB
- Script: 98 · 609 KB
- Image: 19 · 133 KB
- Document: 3 · 126 KB
- Font: 3 · 118 KB
- Fetch: 17 · 83 KB
- Stylesheet: 7 · 63 KB
- Ping: 4 · 4 KB
- ?: 1 · 1 KB
- Preflight: 1 · 0 KB
hosts: tienda.mi-patin.es 300/2005 KB, www.googletagmanager.com 1/160 KB, cdn.shopify.com 31/112 KB, www.merchant-center-analytics.goog 2/1 KB, otlp-http-production.shopifysvc.com 6/0 KB, shop.app 3/0 KB, data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAABNEAAABkBAMAAABayruYAAAAJFBMVEUAAADa2tr/////9/e6urpTU… 1/0 KB, data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAACY4AAADCCAMAAADT9DSoAAAANlBMVEUAAADa2tr/////9/e5ubn39… 1/0 KB
### 15 más pesadas
- Other 392 KB · VeryLow · inicio 1831 ms · /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.CP9enDle.js
- Script 160 KB · Low · inicio 1257 ms · https://www.googletagmanager.com/gtag/js
- Document 124 KB · VeryHigh · inicio 153 ms · /collections/cargadores
- Script 89 KB · Low · inicio 958 ms · /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js
- Other 48 KB · VeryLow · inicio 1984 ms · /cdn/shopifycloud/checkout-web/assets/c1/55ee7703.0P5zzi9M.js
- Fetch 46 KB · High · inicio 1402 ms · /collections/cargadores
- Other 42 KB · VeryLow · inicio 2900 ms · /cdn/shopifycloud/checkout-web/assets/c1/9b9642cb.7FlYFS-A.js
- Font 40 KB · VeryHigh · inicio 985 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · inicio 985 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
- Font 39 KB · VeryHigh · inicio 984 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Other 37 KB · VeryLow · inicio 1765 ms · /cdn/shopifycloud/checkout-web/assets/c1/630ba094.D1lvtIZ0.js
- Script 35 KB · Low · inicio 955 ms · /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js
- Script 35 KB · High · inicio 1524 ms · /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js
- Other 35 KB · VeryLow · inicio 2216 ms · /cdn/shopifycloud/checkout-web/assets/c1/37a7e47a.D6rJZRxq.js
- Stylesheet 34 KB · VeryHigh · inicio 605 ms · /cdn/shop/t/39/compiled_assets/styles.css
### Alta prioridad antes del LCP (66, 553 KB)
- None 1 KB · VeryHigh · 0→152 ms · /collections/cargadores
- Document 124 KB · VeryHigh · 153→607 ms · /collections/cargadores
- Stylesheet 1 KB · VeryHigh · 346→362 ms · /cdn/shop/t/39/assets/overflow-list.css
- Stylesheet 7 KB · VeryHigh · 347→365 ms · /cdn/shop/t/39/assets/base.css
- Stylesheet 9 KB · VeryHigh · 347→361 ms · /cdn/shop/t/39/assets/mp-ui.css
- Stylesheet 6 KB · VeryHigh · 347→366 ms · /cdn/shop/t/39/assets/mp-h2.css
- Stylesheet 3 KB · VeryHigh · 347→367 ms · /cdn/shop/t/39/assets/mp-mega.css
- Script 1 KB · High · 348→362 ms · /cdn/shop/t/39/assets/standard-actions-override.js
- Script 1 KB · High · 348→367 ms · /cdn/shop/t/39/assets/page-view-event.js
- Script 4 KB · High · 373→388 ms · https://cdn.shopify.com/storefront/standard-events.js
- Script 1 KB · High · 544→556 ms · /cdn/shop/t/39/assets/scroll-container.js
- Script 1 KB · High · 562→573 ms · /cdn/shop/t/39/assets/view-event-elements.js
- Script 1 KB · High · 572→584 ms · /cdn/shop/t/39/assets/performance.js
- Script 1 KB · High · 572→583 ms · /cdn/shop/t/39/assets/variant-resolution.js
- Script 1 KB · High · 601→625 ms · shopify.com/shopifycloud/shop-js/modules/v2/loader.init-shop-cart-sync.es.esm.js
- Stylesheet 3 KB · VeryHigh · 605→618 ms · n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css
- Stylesheet 34 KB · VeryHigh · 605→938 ms · /cdn/shop/t/39/compiled_assets/styles.css
- Script 2 KB · High · 613→625 ms · /cdn/shop/t/39/assets/header.js
- Script 5 KB · High · 616→634 ms · https://cdn.shopify.com/storefront/standard-actions.js
- Script 2 KB · High · 628→646 ms · om/shopifycloud/shop-js/modules/v2/client.init-shop-cart-sync_DlWAp0z4.es.esm.js
- Script 1 KB · High · 628→647 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.document_DMcRsBXN.esm.js
- Script 1 KB · High · 628→650 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.window_CAbVMZox.esm.js
- Script 1 KB · High · 628→654 ms · tps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.init_Ca607lfZ.esm.js
- Script 17 KB · High · 629→647 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js
- Script 1 KB · High · 630→649 ms · y.com/shopifycloud/shop-js/modules/v2/chunk.networkErrorMessages_Du380vAr.esm.js
- Script 5 KB · High · 630→651 ms · ify.com/shopifycloud/shop-js/modules/v2/client.shop-cart-sync_l1uass6Z.es.esm.js
- Script 1 KB · High · 630→653 ms · ify.com/shopifycloud/shop-js/modules/v2/chunk.defineInitFunction_DyjeAYT_.esm.js
- Script 5 KB · High · 630→657 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.casing_U_9x-Om3.esm.js
- Script 1 KB · High · 630→652 ms · https://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.v4_C3N_0s0v.esm.js
- Script 4 KB · High · 631→657 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.utils_DutSSBUO.esm.js
- Script 1 KB · High · 631→657 ms · m/shopifycloud/shop-js/modules/v2/chunk.useUserRecognitionSignal_DuqHBBBf.esm.js
- Script 1 KB · High · 631→657 ms · ://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.storage_n5jjEbMM.esm.js
- Script 1 KB · High · 632→657 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.hooks_llwQApgX.esm.js
- Script 1 KB · High · 632→658 ms · /cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.authorize_DF9pVX5v.esm.js
- Script 1 KB · High · 632→657 ms · opify.com/shopifycloud/shop-js/modules/v2/chunk.useEventListener_CuzH5KV0.esm.js
- Script 1 KB · High · 632→662 ms · cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.validators_BbO3UEjF.esm.js
- Font 39 KB · VeryHigh · 984→996 ms · /cdn/fonts/inter/inter_n4.b2a3f24c19b4de56e8871f609e73ca7f6d2e2bb9.woff2
- Font 40 KB · VeryHigh · 985→998 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · 985→998 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
- Preflight 0 KB · High · 1096→1202 ms · https://otlp-http-production.shopifysvc.com/v1/metrics
documento HTML: 1 KB transferido, 0 KB descomprimido
### Hilo principal
- Other: 1791 ms
- Script Evaluation: 1716 ms
- Style & Layout: 984 ms
- Parse HTML & CSS: 243 ms
- Script Parsing & Compilation: 159 ms
- Rendering: 90 ms
- Garbage Collection: 43 ms
### JS por archivo (CPU)
- /collections/cargadores: total 1737 ms, script 161 ms
- Unattributable: total 1198 ms, script 192 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js: total 687 ms, script 450 ms
- https://www.googletagmanager.com/gtag/js: total 279 ms, script 176 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js: total 154 ms, script 71 ms
- /cdn/shopifycloud/storefront/assets/shop_events_listener-819172a8.js: total 92 ms, script 91 ms
- /cdn/shop/t/39/assets/utilities.js: total 62 ms, script 13 ms
### Terceros
- Google Tag Manager: 160 KB, bloqueo 214 ms
- Shopify: 112 KB, bloqueo 10 ms
- merchant-center-analytics.goog: 1 KB, bloqueo 0 ms
- shop.app: 0 KB, bloqueo 0 ms
### Imágenes demasiado grandes (1) Est savings of 4 KiB
- https://cdn.shopify.com/s/files/1/1111/7989/1033/files/8900.jpg · 4 KB
### JS sin usar (3) Est savings of 130 KiB
- https://www.googletagmanager.com/gtag/js · 72 KB
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 36 KB
- /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js · 21 KB
### CSS sin usar (1) Est savings of 30 KiB
- /cdn/shop/t/39/compiled_assets/styles.css · 30 KB
### Tareas largas (11) 11 long tasks found
- https://www.googletagmanager.com/gtag/js · 0 KB · 264 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 210 ms
- tps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.init_Ca607lfZ.esm.js · 0 KB · 123 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 101 ms
- /cdn/shop/t/39/assets/standard-actions-override.js · 0 KB · 75 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 71 ms
- /cdn/shop/t/39/assets/header.js · 0 KB · 70 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 69 ms

## /products/cargador-36v-3a-original-ninebot-g65 · mobile · vivo
final URL: https://tienda.mi-patin.es/products/cargador-36v-3a-original-ninebot-g65
score **65** · FCP 3.3 s · LCP **7.4 s** · TBT 189 ms · CLS 0.004 · SI 4.3 s · TTFB 176 ms · 3088 KB · DOM 3391
sin simular (red rápida del servidor de pruebas): FCP 0.60 s · LCP 0.69 s · DOMContentLoaded 0.00 s · load 2.25 s
warnings: The page loaded too slowly to finish within the time limit. Results may be incomplete.
- LCP element: `<img src="https://tienda.mi-patin.es/cdn/shop/files/AB_05_04_00_0453_info.jpg?v=1797…" alt="Cargador 36v 3A original Ninebot G65" srcset="//tienda.mi-patin.es/cdn/shop/files/AB_05_04_00_0453_info.jpg?v=1797401142…" width="3840" height="3840" sizes="(min-width: 95rem) 45rem, (min-width: 750px) calc(5` (slideshow-slide.product-media-container > div.product-media-constraint-wrapper > div.product-media > img.product-media__)
  - TTFB: 458 ms (6%)
  - Load Delay: 4939 ms (66%)
  - Load Time: 300 ms (4%)
  - Render Delay: 1737 ms (23%)
### Bloquean el primer pintado (6)
- /cdn/shop/t/38/compiled_assets/styles.css · 33 KB · 1119 ms
- /cdn/shop/t/38/assets/mp-ui.css · 9 KB · 960 ms
- /cdn/shop/t/38/assets/mp-mega.css · 3 KB · 325 ms
- n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css · 3 KB · 484 ms
- /cdn/shop/t/38/assets/base.css · 7 KB · 801 ms
- /cdn/shop/t/38/assets/mp-h2.css · 6 KB · 801 ms
### Red: 497 peticiones, 3088 KB
- Other: 198 · 1226 KB
- Script: 189 · 918 KB
- Image: 12 · 337 KB
- Font: 5 · 243 KB
- Document: 5 · 153 KB
- Stylesheet: 20 · 96 KB
- Fetch: 45 · 62 KB
- XHR: 8 · 45 KB
- Ping: 6 · 6 KB
- ?: 2 · 3 KB
- Preflight: 7 · 0 KB
hosts: tienda.mi-patin.es 307/2280 KB, cdn.shopify.com 88/488 KB, www.googletagmanager.com 1/160 KB, shopify-assets.shopifycdn.com 53/96 KB, shop.app 7/61 KB, otlp-http-production.shopifysvc.com 20/1 KB, www.merchant-center-analytics.goog 2/1 KB, monorail-edge.shopifysvc.com 12/0 KB, tracking.aws.judge.me 1/0 KB, error-analytics-sessions-production.shopifysvc.com 6/0 KB
### 15 más pesadas
- Other 392 KB · VeryLow · inicio 2413 ms · /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.CP9enDle.js
- Script 160 KB · Low · inicio 941 ms · https://www.googletagmanager.com/gtag/js
- Document 103 KB · VeryHigh · inicio 0 ms · /products/cargador-36v-3a-original-ninebot-g65
- Script 94 KB · High · inicio 497 ms · /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js
- Script 89 KB · Low · inicio 564 ms · /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js
- Font 63 KB · VeryHigh · inicio 1699 ms · s://cdn.shopify.com/shop-assets/static_uploads/shoplift/GTStandard-MMedium.woff2
- Font 62 KB · VeryHigh · inicio 1193 ms · ://cdn.shopify.com/shop-assets/static_uploads/shoplift/GTStandard-MRegular.woff2
- Image 58 KB · Medium · inicio 503 ms · /cdn/shop/files/14807.jpg
- Image 54 KB · High · inicio 503 ms · /cdn/shop/files/AB_05_04_00_0453_info.jpg
- Image 53 KB · Low · inicio 559 ms · /cdn/shop/files/8900.jpg
- Other 48 KB · VeryLow · inicio 2663 ms · /cdn/shopifycloud/checkout-web/assets/c1/55ee7703.0P5zzi9M.js
- Image 46 KB · Medium · inicio 503 ms · /cdn/shop/files/14806.jpg
- XHR 45 KB · High · inicio 1001 ms · xtensions/01a288eb-e5e9-7299-8173-ba81f3673d83/judgeme-907/assets/widget_base.js
- Other 42 KB · VeryLow · inicio 4313 ms · /cdn/shopifycloud/checkout-web/assets/c1/9b9642cb.7FlYFS-A.js
- Font 39 KB · VeryHigh · inicio 597 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
### Alta prioridad antes del LCP (219, 1113 KB)
- Document 103 KB · VeryHigh · 0→495 ms · /products/cargador-36v-3a-original-ninebot-g65
- Stylesheet 1 KB · VeryHigh · 242→257 ms · /cdn/shop/t/38/assets/overflow-list.css
- Stylesheet 7 KB · VeryHigh · 242→260 ms · /cdn/shop/t/38/assets/base.css
- Stylesheet 9 KB · VeryHigh · 242→269 ms · /cdn/shop/t/38/assets/mp-ui.css
- Stylesheet 6 KB · VeryHigh · 242→259 ms · /cdn/shop/t/38/assets/mp-h2.css
- Script 1 KB · High · 243→269 ms · /cdn/shop/t/38/assets/standard-actions-override.js
- Script 1 KB · High · 243→263 ms · /cdn/shop/t/38/assets/page-view-event.js
- Script 3 KB · High · 268→287 ms · https://cdn.shopify.com/storefront/standard-events.js
- Script 1 KB · High · 392→407 ms · /cdn/shop/t/38/assets/scroll-container.js
- Script 1 KB · High · 418→436 ms · /cdn/shop/t/38/assets/view-event-elements.js
- Script 1 KB · High · 435→450 ms · /cdn/shop/t/38/assets/performance.js
- Script 1 KB · High · 435→450 ms · /cdn/shop/t/38/assets/variant-resolution.js
- Script 1 KB · High · 493→508 ms · shopify.com/shopifycloud/shop-js/modules/v2/loader.init-shop-cart-sync.es.esm.js
- Script 94 KB · High · 497→531 ms · /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js
- Stylesheet 3 KB · VeryHigh · 497→520 ms · n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css
- Stylesheet 33 KB · VeryHigh · 497→524 ms · /cdn/shop/t/38/compiled_assets/styles.css
- Stylesheet 3 KB · VeryHigh · 502→526 ms · /cdn/shop/t/38/assets/mp-mega.css
- Script 2 KB · High · 502→528 ms · /cdn/shop/t/38/assets/header.js
- Script 2 KB · High · 502→528 ms · /cdn/shop/t/38/assets/zoom-dialog.js
- Script 3 KB · High · 503→598 ms · /cdn/shop/t/38/assets/drag-zoom-wrapper.js
- Image 54 KB · High · 503→531 ms · /cdn/shop/files/AB_05_04_00_0453_info.jpg
- Script 2 KB · High · 503→576 ms · /cdn/shop/t/38/assets/local-pickup.js
- Script 5 KB · High · 504→517 ms · https://cdn.shopify.com/storefront/standard-actions.js
- Script 2 KB · High · 512→536 ms · om/shopifycloud/shop-js/modules/v2/client.init-shop-cart-sync_DlWAp0z4.es.esm.js
- Script 1 KB · High · 512→535 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.document_DMcRsBXN.esm.js
- Script 1 KB · High · 512→540 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.window_CAbVMZox.esm.js
- Script 1 KB · High · 513→536 ms · tps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.init_Ca607lfZ.esm.js
- Script 16 KB · High · 513→539 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js
- Script 1 KB · High · 513→536 ms · y.com/shopifycloud/shop-js/modules/v2/chunk.networkErrorMessages_Du380vAr.esm.js
- Script 4 KB · High · 514→541 ms · ify.com/shopifycloud/shop-js/modules/v2/client.shop-cart-sync_l1uass6Z.es.esm.js
- Script 0 KB · High · 515→548 ms · ify.com/shopifycloud/shop-js/modules/v2/chunk.defineInitFunction_DyjeAYT_.esm.js
- Script 5 KB · High · 515→535 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.casing_U_9x-Om3.esm.js
- Script 1 KB · High · 515→544 ms · https://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.v4_C3N_0s0v.esm.js
- Script 3 KB · High · 515→566 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.utils_DutSSBUO.esm.js
- Script 0 KB · High · 516→557 ms · m/shopifycloud/shop-js/modules/v2/chunk.useUserRecognitionSignal_DuqHBBBf.esm.js
- Script 0 KB · High · 516→554 ms · ://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.storage_n5jjEbMM.esm.js
- Script 0 KB · High · 516→565 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.hooks_llwQApgX.esm.js
- Script 0 KB · High · 516→565 ms · /cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.authorize_DF9pVX5v.esm.js
- Script 1 KB · High · 517→565 ms · opify.com/shopifycloud/shop-js/modules/v2/chunk.useEventListener_CuzH5KV0.esm.js
- Script 1 KB · High · 517→565 ms · cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.validators_BbO3UEjF.esm.js
documento HTML: 103 KB transferido, 620 KB descomprimido
### Hilo principal
- Other: 4929 ms
- Script Evaluation: 2547 ms
- Style & Layout: 1604 ms
- Parse HTML & CSS: 216 ms
- Rendering: 181 ms
- Garbage Collection: 154 ms
- Script Parsing & Compilation: 115 ms
### JS por archivo (CPU)
- Unattributable: total 4403 ms, script 147 ms
- /products/cargador-36v-3a-original-ninebot-g65: total 1855 ms, script 155 ms
- com/extensions/01a288eb-e5e9-7299-8173-ba81f3673d83/judgeme-907/assets/loader.js: total 589 ms, script 425 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js: total 589 ms, script 451 ms
- /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js: total 437 ms, script 346 ms
- /cdn/shop/t/38/assets/drag-zoom-wrapper.js: total 199 ms, script 4 ms
- //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js: total 181 ms, script 148 ms
- https://www.googletagmanager.com/gtag/js: total 163 ms, script 113 ms
- https://cdn.shopify.com/storefront/web-components/account.js: total 155 ms, script 28 ms
- /cdn/shopifycloud/storefront/assets/shop_events_listener-819172a8.js: total 125 ms, script 119 ms
### Terceros
- Google Tag Manager: 160 KB, bloqueo 102 ms
- Shopify: 585 KB, bloqueo 28 ms
- shop.app: 61 KB, bloqueo 0 ms
- merchant-center-analytics.goog: 1 KB, bloqueo 0 ms
- Judge.me: 0 KB, bloqueo 0 ms
### Saltos de maquetación
- 0.004 · `<product-price class="text-block text-block--align-left rte text-left paragraph spacing-style" data-block-id="AVzJrN3ZjYmc5Y1lyb__price_tVjtKg" data-product-id="16937925116249" style="--padding-block-`
### Imágenes demasiado grandes (5) Est savings of 130 KiB
- /cdn/shop/files/8900.jpg · 44 KB
- /cdn/shop/files/8435764431425.jpg · 29 KB
- /cdn/shop/files/8435764444678_1.jpg · 28 KB
- /cdn/shop/files/AB_05_04_00_0439.jpg · 24 KB
- /cdn/shop/files/19509_f31c4ec8-725a-4bbd-ab1b-a56f577bc006.jpg · 5 KB
### Imágenes fuera de pantalla sin lazy (1) Est savings of 57 KiB
- /cdn/shop/files/14807.jpg · 57 KB
### JS sin usar (5) Est savings of 200 KiB
- https://www.googletagmanager.com/gtag/js · 72 KB
- /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js · 51 KB
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 35 KB
- /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js · 21 KB
- -7299-8173-ba81f3673d83/judgeme-907/assets/_plugin-vue_export-helper-BtrH_Qyx.js · 21 KB
### CSS sin usar (2) Est savings of 39 KiB
- /cdn/shop/t/38/compiled_assets/styles.css · 28 KB
- sions/01a288eb-e5e9-7299-8173-ba81f3673d83/judgeme-907/assets/widget_v3_base.css · 11 KB
### Tareas largas (19) 19 long tasks found
- https://www.googletagmanager.com/gtag/js · 0 KB · 152 ms
- Unattributable · 0 KB · 139 ms
- /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js · 0 KB · 119 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 106 ms
- /cdn/shop/t/38/assets/drag-zoom-wrapper.js · 0 KB · 96 ms
- /products/cargador-36v-3a-original-ninebot-g65 · 0 KB · 83 ms
- Unattributable · 0 KB · 81 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 74 ms

## /products/cargador-36v-3a-original-ninebot-g65 · mobile · copia 214214148441
final URL: https://tienda.mi-patin.es/products/cargador-36v-3a-original-ninebot-g65?pb=0
score **59** · FCP 3.7 s · LCP **8.2 s** · TBT 271 ms · CLS 0.004 · SI 5.0 s · TTFB 490 ms · 2885 KB · DOM 2832
sin simular (red rápida del servidor de pruebas): FCP 1.04 s · LCP 1.12 s · DOMContentLoaded 0.00 s · load 2.31 s
warnings: The page loaded too slowly to finish within the time limit. Results may be incomplete. | The page may not be loading as expected because your test URL (https://tienda.mi-patin.es/products/cargador-36v-3a-original-ninebot-g65?preview_theme_id=2142141
- LCP element: `<img src="https://tienda.mi-patin.es/cdn/shop/files/AB_05_04_00_0453_info.jpg?v=1797…" alt="Cargador 36v 3A original Ninebot G65" srcset="//tienda.mi-patin.es/cdn/shop/files/AB_05_04_00_0453_info.jpg?v=1797401142…" width="3840" height="3840" sizes="(min-width: 95rem) 45rem, (min-width: 750px) calc(5` (slideshow-slide.product-media-container > div.product-media-constraint-wrapper > div.product-media > img.product-media__)
  - TTFB: 581 ms (7%)
  - Load Delay: 4034 ms (49%)
  - Load Time: 246 ms (3%)
  - Render Delay: 3311 ms (41%)
### Bloquean el primer pintado (6)
- /cdn/shop/t/39/compiled_assets/styles.css · 34 KB · 1272 ms
- /cdn/shop/t/39/assets/mp-mega.css · 3 KB · 480 ms
- /cdn/shop/t/39/assets/mp-h2.css · 6 KB · 638 ms
- /cdn/shop/t/39/assets/mp-ui.css · 9 KB · 797 ms
- /cdn/shop/t/39/assets/base.css · 7 KB · 797 ms
- n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css · 3 KB · 480 ms
### Red: 422 peticiones, 2885 KB
- Other: 194 · 1217 KB
- Script: 133 · 816 KB
- Image: 14 · 337 KB
- Font: 4 · 180 KB
- Document: 4 · 128 KB
- Stylesheet: 17 · 96 KB
- Fetch: 34 · 58 KB
- XHR: 7 · 45 KB
- Ping: 6 · 6 KB
- ?: 2 · 3 KB
- Preflight: 7 · 0 KB
hosts: tienda.mi-patin.es 303/2271 KB, cdn.shopify.com 60/344 KB, www.googletagmanager.com 1/160 KB, shopify-assets.shopifycdn.com 20/71 KB, shop.app 6/37 KB, www.merchant-center-analytics.goog 2/1 KB, otlp-http-production.shopifysvc.com 14/0 KB, tracking.aws.judge.me 1/0 KB, monorail-edge.shopifysvc.com 9/0 KB, error-analytics-sessions-production.shopifysvc.com 4/0 KB
### 15 más pesadas
- Other 389 KB · VeryLow · inicio 2455 ms · /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.CUglJPn3.js
- Script 160 KB · Low · inicio 1368 ms · https://www.googletagmanager.com/gtag/js
- Document 102 KB · VeryHigh · inicio 89 ms · /products/cargador-36v-3a-original-ninebot-g65
- Script 94 KB · High · inicio 632 ms · /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js
- Script 89 KB · Low · inicio 1018 ms · /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js
- Font 62 KB · VeryHigh · inicio 1595 ms · ://cdn.shopify.com/shop-assets/static_uploads/shoplift/GTStandard-MRegular.woff2
- Image 58 KB · Medium · inicio 634 ms · /cdn/shop/files/14807.jpg
- Image 54 KB · High · inicio 634 ms · /cdn/shop/files/AB_05_04_00_0453_info.jpg
- Image 53 KB · Low · inicio 1017 ms · /cdn/shop/files/8900.jpg
- Other 48 KB · VeryLow · inicio 2550 ms · /cdn/shopifycloud/checkout-web/assets/c1/55ee7703.OAp7WI9p.js
- Image 46 KB · Medium · inicio 634 ms · /cdn/shop/files/14806.jpg
- XHR 45 KB · High · inicio 1377 ms · xtensions/01a288eb-e5e9-7299-8173-ba81f3673d83/judgeme-907/assets/widget_base.js
- Other 41 KB · VeryLow · inicio 3572 ms · /cdn/shopifycloud/checkout-web/assets/c1/9b9642cb.CrUWkSyV.js
- Font 40 KB · VeryHigh · inicio 1032 ms · /cdn/fonts/inter/inter_n5.d7101d5e168594dd06f56f290dd759fba5431d97.woff2
- Font 39 KB · VeryHigh · inicio 1084 ms · /cdn/fonts/inter/inter_n7.02711e6b374660cfc7915d1afc1c204e633421e4.woff2
### Alta prioridad antes del LCP (145, 923 KB)
- None 1 KB · VeryHigh · 0→89 ms · /products/cargador-36v-3a-original-ninebot-g65
- Document 102 KB · VeryHigh · 89→588 ms · /products/cargador-36v-3a-original-ninebot-g65
- Stylesheet 1 KB · VeryHigh · 624→638 ms · /cdn/shop/t/39/assets/overflow-list.css
- Stylesheet 7 KB · VeryHigh · 624→646 ms · /cdn/shop/t/39/assets/base.css
- Stylesheet 9 KB · VeryHigh · 625→647 ms · /cdn/shop/t/39/assets/mp-ui.css
- Stylesheet 6 KB · VeryHigh · 625→648 ms · /cdn/shop/t/39/assets/mp-h2.css
- Stylesheet 3 KB · VeryHigh · 625→649 ms · /cdn/shop/t/39/assets/mp-mega.css
- Script 1 KB · High · 625→657 ms · /cdn/shop/t/39/assets/standard-actions-override.js
- Script 1 KB · High · 625→662 ms · /cdn/shop/t/39/assets/page-view-event.js
- Script 0 KB · High · 632→675 ms · shopify.com/shopifycloud/shop-js/modules/v2/loader.init-shop-cart-sync.es.esm.js
- Script 94 KB · High · 632→669 ms · /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js
- Stylesheet 3 KB · VeryHigh · 632→649 ms · n/shopifycloud/portable-wallets/latest/accelerated-checkout-backwards-compat.css
- Stylesheet 34 KB · VeryHigh · 632→992 ms · /cdn/shop/t/39/compiled_assets/styles.css
- Script 2 KB · High · 632→666 ms · /cdn/shop/t/39/assets/header.js
- Script 2 KB · High · 633→746 ms · /cdn/shop/t/39/assets/zoom-dialog.js
- Script 3 KB · High · 633→720 ms · /cdn/shop/t/39/assets/drag-zoom-wrapper.js
- Image 54 KB · High · 634→667 ms · /cdn/shop/files/AB_05_04_00_0453_info.jpg
- Script 2 KB · High · 635→755 ms · /cdn/shop/t/39/assets/local-pickup.js
- Script 4 KB · High · 636→682 ms · https://cdn.shopify.com/storefront/standard-actions.js
- Script 3 KB · High · 665→687 ms · https://cdn.shopify.com/storefront/standard-events.js
- Script 1 KB · High · 672→690 ms · /cdn/shop/t/39/assets/scroll-container.js
- Script 1 KB · High · 677→692 ms · om/shopifycloud/shop-js/modules/v2/client.init-shop-cart-sync_DlWAp0z4.es.esm.js
- Script 0 KB · High · 680→701 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.document_DMcRsBXN.esm.js
- Script 1 KB · High · 681→699 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.window_CAbVMZox.esm.js
- Script 0 KB · High · 681→701 ms · tps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.init_Ca607lfZ.esm.js
- Script 16 KB · High · 681→709 ms · //cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.register_ByoCu61X.esm.js
- Script 0 KB · High · 681→714 ms · y.com/shopifycloud/shop-js/modules/v2/chunk.networkErrorMessages_Du380vAr.esm.js
- Script 4 KB · High · 681→710 ms · ify.com/shopifycloud/shop-js/modules/v2/client.shop-cart-sync_l1uass6Z.es.esm.js
- Script 0 KB · High · 681→710 ms · ify.com/shopifycloud/shop-js/modules/v2/chunk.defineInitFunction_DyjeAYT_.esm.js
- Script 5 KB · High · 682→718 ms · s://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.casing_U_9x-Om3.esm.js
- Script 1 KB · High · 682→716 ms · https://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.v4_C3N_0s0v.esm.js
- Script 3 KB · High · 683→717 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.utils_DutSSBUO.esm.js
- Script 0 KB · High · 683→717 ms · m/shopifycloud/shop-js/modules/v2/chunk.useUserRecognitionSignal_DuqHBBBf.esm.js
- Script 0 KB · High · 684→716 ms · ://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.storage_n5jjEbMM.esm.js
- Script 0 KB · High · 685→718 ms · ps://cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.hooks_llwQApgX.esm.js
- Script 0 KB · High · 685→718 ms · /cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.authorize_DF9pVX5v.esm.js
- Script 1 KB · High · 685→718 ms · opify.com/shopifycloud/shop-js/modules/v2/chunk.useEventListener_CuzH5KV0.esm.js
- Script 1 KB · High · 686→718 ms · cdn.shopify.com/shopifycloud/shop-js/modules/v2/chunk.validators_BbO3UEjF.esm.js
- Script 1 KB · High · 962→976 ms · /cdn/shop/t/39/assets/view-event-elements.js
- Script 1 KB · High · 978→991 ms · /cdn/shop/t/39/assets/performance.js
documento HTML: 1 KB transferido, 0 KB descomprimido
### Hilo principal
- Script Evaluation: 2300 ms
- Other: 2027 ms
- Style & Layout: 1442 ms
- Parse HTML & CSS: 189 ms
- Garbage Collection: 156 ms
- Script Parsing & Compilation: 119 ms
- Rendering: 101 ms
### JS por archivo (CPU)
- /products/cargador-36v-3a-original-ninebot-g65: total 1711 ms, script 149 ms
- Unattributable: total 1531 ms, script 146 ms
- com/extensions/01a288eb-e5e9-7299-8173-ba81f3673d83/judgeme-907/assets/loader.js: total 578 ms, script 400 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js: total 562 ms, script 448 ms
- /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js: total 297 ms, script 227 ms
- https://www.googletagmanager.com/gtag/js: total 211 ms, script 133 ms
- /cdn/shop/t/39/assets/drag-zoom-wrapper.js: total 148 ms, script 3 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js: total 111 ms, script 95 ms
- /cdn/shopifycloud/storefront/assets/shop_events_listener-819172a8.js: total 101 ms, script 95 ms
- /cdn/shop/t/39/assets/predictive-search.js: total 83 ms, script 12 ms
### Terceros
- Google Tag Manager: 160 KB, bloqueo 149 ms
- Shopify: 415 KB, bloqueo 74 ms
- shop.app: 37 KB, bloqueo 0 ms
- merchant-center-analytics.goog: 1 KB, bloqueo 0 ms
- Judge.me: 0 KB, bloqueo 0 ms
### Saltos de maquetación
- 0.004 · `<product-price class="text-block text-block--align-left rte text-left paragraph spacing-style" data-block-id="AaUV3UGx2blJKQ2RLU__price_tVjtKg" data-product-id="16937925116249" style="--padding-block-`
### Imágenes demasiado grandes (5) Est savings of 130 KiB
- /cdn/shop/files/8900.jpg · 44 KB
- /cdn/shop/files/8435764431425.jpg · 29 KB
- /cdn/shop/files/8435764444678_1.jpg · 28 KB
- /cdn/shop/files/AB_05_04_00_0439.jpg · 24 KB
- /cdn/shop/files/19509_f31c4ec8-725a-4bbd-ab1b-a56f577bc006.jpg · 5 KB
### Imágenes fuera de pantalla sin lazy (1) Est savings of 57 KiB
- /cdn/shop/files/14807.jpg · 57 KB
### JS sin usar (5) Est savings of 200 KiB
- https://www.googletagmanager.com/gtag/js · 72 KB
- /cdn/shopifycloud/portable-wallets/latest/portable-wallets.es.js · 51 KB
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 35 KB
- /cdn/shopifycloud/storefront/assets/storefront/webmcp-9a531b3a.js · 21 KB
- -7299-8173-ba81f3673d83/judgeme-907/assets/_plugin-vue_export-helper-BtrH_Qyx.js · 21 KB
### CSS sin usar (2) Est savings of 39 KiB
- /cdn/shop/t/39/compiled_assets/styles.css · 28 KB
- sions/01a288eb-e5e9-7299-8173-ba81f3673d83/judgeme-907/assets/widget_v3_base.css · 11 KB
### Tareas largas (17) 17 long tasks found
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 212 ms
- https://www.googletagmanager.com/gtag/js · 0 KB · 199 ms
- /cdn/wpm/b1213a1c2wc659c192pbb476f8cmde3b20dcm.js · 0 KB · 118 ms
- /products/cargador-36v-3a-original-ninebot-g65 · 0 KB · 104 ms
- Unattributable · 0 KB · 96 ms
- /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js · 0 KB · 89 ms
- /cdn/shop/t/39/assets/utilities.js · 0 KB · 86 ms
- Unattributable · 0 KB · 75 ms

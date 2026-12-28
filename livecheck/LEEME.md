# Шлюз «0 проблем на копии» (с 17.12.2026)

Правило: карточку «публиковать тему» Алексу отправлять ТОЛЬКО если шлюз на копии темы напечатал «GATE OK — 0 проблем»
и все «Cambios visuales» (если есть) просмотрены и намеренные.

## Как запускать (в контейнере треда, ~25 мин fast / ~50 мин full)
    bash /mnt/project-files/mi-patin/tools/gate/gate.sh <id копии темы> fast
    bash /mnt/project-files/mi-patin/tools/gate/gate.sh <id копии темы>        # все 20 языков, перед вечерним выпуском
Итог: /mnt/project-files/mi-patin/audit/gate/<id>-<время UTC>/summary.md
  - «## Problemas» = блокируют публикацию;
  - «## Cambios visuales» = страницы, где копия отличается от живой темы: смотреть visual/<страница>_cmp.png
    (живая | копия | различия красным) и подтвердить, что изменение задумано;
  - «## Notas» = не блокируют.
Не запускать два шлюза/livecheck одновременно: Shopify отвечает 429.

## Что входит (все скрипты принимают PREVIEW_THEME_ID и проверяют, что страница отрисована ИМЕННО копией)
- check.py: 20 языков × 9 страниц, испанский текст в других языках, Liquid error, «tagged», 8 стран доставки, битые ссылки.
- structure.py: 30 случайных страниц «модель + тип» × 20 языков (H1 = тип + модель, не по-испански, кнопка «в корзину»),
  DGT/homologado/VMP/matrícula только при стране доставки Испания, меню во всех языках, новые коллекции.
- layout.mjs: ничего не вылезает из карточек, нет сдвига вбок (iOS).
- align.mjs: строки с точкой («En stock», «Precio solo online») начинаются ровно; кнопки/поля не прилипли (<4 px).
- tools/monitor/layout_qa.js: выравнивание карточек, зазоры, меню на компьютере.
- tools/verstka/check.js: 31 тип страниц, наложения, обрезанный текст, битые картинки.
- visual.mjs: скриншоты 14 страниц × 390/1280/1920, копия против живой (pixelmatch).
- console.mjs: ошибки JS (исключения и console.error) на 22 типах страниц, es + ar, 390 и 1280.
- i18n.mjs: главная и хаб «Frenos» на 20 языках при 390 px: ключи без перевода, испанский интерфейс, вылезание за экран, H1; скриншоты i18n/<язык>_{home,hub}.jpg.
- seo.py: title, meta description, canonical, hreflang (все языки + x-default), JSON-LD (Product с ценой и наличием), один H1; испанские названия товаров на других языках = заметки (это данные товаров, не тема).
- pais.py (правило T17 «страна доставки решает, язык только переводит»): блок законов на главной в КАЖДОЙ стране доставки = normativa.json (страны без надёжных данных: блока нет, слова «obligatorio» нет); Испания на ru/en/de/ar сохраняет DGT; в других странах нет слов DGT/VMP/matrícula/península/«en España»/Baleares и их переводов (главная, самокаты, шлемы, товар, корзина, поиск); данные товаров и коллекций (fast: es, full: 20 языков). Анонсы статей блога про Испанию = заметки. Отдельно: PREVIEW_THEME_ID=<id> LANGS=es python3 pais.py (fast ≈1 мин, full ≈5 мин). Изменился закон → править normativa/normativa.json И snippets/mp-h2-law-x, копию normativa.json положить рядом со скриптом.
- journey.mjs: «в корзину» на 6 языках, 4 кассы (страны, цена доставки, Канары закрыты), EU-самокат в Испании, минимальный заказ MT/CY/TR, формы (поиск, контакты, «Avísame») без отправки.
- compra.mjs (21.12): путь покупателя в браузере, телефон 390 и ПК 1280: поиск модели → карточка → корзина, «+», «−», удалить (итог на экране = /cart.js), двойной клик, очень длинное название, товар без наличия (кнопка выключена, касса отказывает), плитки цвет/размер, арабский RTL, список стран = 24 страны доставки, /account ведёт на вход на языке покупателя, контакт и рассылка не принимают пустое/кривой e-mail. Ничего не отправляет и не оплачивает. `CHECKOUT=1` = одна касса (возврат «назад» из оформления), в gate выключено. `COMPRA_SELFTEST=1 node compra.mjs` — правила на плохих/хороших примерах.
- envio_paises.py (21.12): реальные корзины по 45 направлениям через Storefront API без браузера: закрытые страны/регионы без доставки, минимальный заказ MT 150 / CY 300 / TR 150, цена и порог бесплатной доставки, надбавка за маленький заказ. `--selftest` без сети. Таблица цен внутри скрипта: менять вместе с рынками Shopify.
- limites_envio.py (24.12, аудит №5): границы до цента через реальные корзины Storefront API: порог бесплатной доставки (ES 99,99/100,00/100,01, FR, Балеары, PT), минимальный заказ MT/CY/TR (149,99 нельзя, 150,00 можно), доплата 2,12 € ниже 6,05 € (ближайшие реальные суммы 5,95 и 6,85), Сеута/Мелилья/Канары закрыты, самокат или велосипед + запчасть (тариф eWheel + посылка, если корзина ниже порога), несуществующий код скидки ничего не меняет. `--selftest`. Шаг gate `limites_envio`. Точные суммы собираются из товаров с ценами не на ,95 (12,71; 18,39; 20,54; 22,81; 51,43; 72,12): если их снимут с продажи, скрипт пишет заметку.
- filtros.py (23.12): фильтры категорий без браузера: «в наличии» + «нет в наличии» = всего и карточки соответствуют, каждый тип товара даёт результаты и сумма = всего, цена «до X»/«от X» показывает только такие цены, счётчик = числу карточек. `--selftest`. В gate (4 категории, es).
- caja_paises.mjs (23.12): реальная касса по странам: подытог, способ и цена доставки, итог и кнопка оплаты против корзины (Storefront API) и таблицы (`envio_paises.py --tabla`). НЕ в gate: не больше 4–5 касс подряд (TANDA/PAUSA), запускать вручную после изменений доставки. `CAJA_SELFTEST=1`. `VIEW=390` — телефон.
- speed.mjs: Lighthouse mobile (главная, Frenos, товар, Cargadores) копия против живой; падение больше 10 пунктов или +30 % веса = стоп. Идёт последним, один.
«SCRIPT CIEGO» = скрипт не нашёл карточек/меню/не та тема: это ошибка, а не «0 проблем».

## После публикации (живой сайт, бесплатно на GitHub)
Репозиторий mipatinshop-dev/mi-patin-monitor: изменить livecheck/run.txt в main (push) → checks.yml.
В run.txt строка «preview=<id>» = проверка копии на GitHub, «fast» = 4 языка. Итог: ветка out-livecheck (RESULT.txt, report.md, structure.md).
Исходники: mi-patin-monitor/livecheck/ (копия здесь, в tools/gate/).

## Скорость и очередь (с 17.12 вечер, тред «Ускорить и оптимизировать всю текущую работу»)
- Лимит Shopify (429) ОБЩИЙ на все треды проекта. Поэтому запросы не ускоряем, а сокращаем и ставим в очередь.
  Нагрузочные замеры на живом магазине запрещены (17.12: серия замеров дала 429 на несколько минут, блог первым).
- gate.sh сам встаёт в общую очередь (tools/lock/crawl_lock.py): если идёт чужой gate, ждёт своей очереди и пишет ожидание в lock.txt.
  Любой другой тяжёлый обход (браузер или больше ~300 запросов) запускать так:
      python3 /mnt/project-files/mi-patin/tools/lock/crawl_lock.py wrap "что за обход" -- <команда>
      python3 /mnt/project-files/mi-patin/tools/lock/crawl_lock.py status      # кто сейчас обходит
  Лёгкие проверки (десятки запросов) очередь не занимают.
- Браузерные проверки стартуют сразу (раньше 13–16 минут ждали check.py). Время каждого шага: первая строка «Notas» в summary.md и timing.txt.
- Проверка ссылок: HEAD вместо полной страницы; в режиме fast ссылки, ответившие 200 за последние 4 часа, не повторяются
  (audit/gate/.cache/links-ok.json). Полный режим спрашивает все ссылки заново. Отключить кэш: LINK_CACHE= bash gate.sh …
- Частичный перезапуск при правке: `bash gate.sh <id> fast only=align,layout_qa` → в итоге «PARCIAL», код 3.
  Для карточки «публиковать» он НЕ годится: перед карточкой всегда полный прогон с «GATE OK».
- Шаги: check, structure, seo, pais, regress, align, layout_qa, verstka, layout, journey, visual, console, i18n, kit, kitreg, speed.
- GATE_LANES=2 = два браузера сразу (быстрее, но только когда очередь пуста и никто больше не обходит сайт, например ночью).
- Пакеты node ставятся один раз на контейнер (/tmp/gate-node), а не при каждом запуске.

## Categorías, filtros, búsqueda, idioma (28.12, hilo «Проверить все категории, фильтры и поиск»)
Por qué `estilo-blanco` (6 productos, 2 tarjetas) no se vio: `filtros.py` solo recorría 4 categorías, en es, sin comparar la página SIN filtro con su contador y sin filtros de metacampos (mp_spec).
- `filtros.py` ahora: página sin filtro (tarjetas = contador), cada valor de mp_spec (medida, diámetro, voltaje, conector, talla): >0 resultados y tarjetas = contador, suma ≤ total. `COLECCIONES=@hubs|@smart|@estilo|a,b EXPORT_DIR=cat_export/out LANGS=es,de SPEC_MAX=12 python3 filtros.py`.
- `cat_data.py <export_dir>`: de los DATOS (sin peticiones): smart collections = sus reglas, hubs = tag tipo:, valores mp_spec válidos y sin duplicados, producto sin tipo/sub; notas: huecos de filtro, modelos casi vacíos, productos que nombran un modelo y no están en su página. Export: workflow cat-export.yml de ewheel-shopify (rama claude/project-thread-aen7li).
- `buscar_cat.py`: tallas de neumático (3 grafías), códigos de producto, «pieza + modelo» contra los miembros reales. `EXPORT_DIR=... N=25 LANGS=es python3 buscar_cat.py`.
- `lang_return_check.mjs [--proposal]`: segunda visita de un navegador ru a «/» (script mp_lang): hoy vuelve a español; `lang_return_fix.js` es la propuesta y pasa A–F (bots nunca redirigidos).
Todos con `--selftest` (malo falla, bueno pasa).
- `back_filters_check.mjs` (tester 100): filtros + «Atrás» ×2 = página sin filtros, mismo contador, nada marcado (secciones y búsqueda, `W=390|1280`). Causa: assets/facets.js hace `history.pushState` y nadie escucha `popstate`. `--selftest` con página mala/buena.
- `cat_data.py`: `tag_not_member` (A) y `title_not_member` (B): la página del modelo = productos con la etiqueta modelo: o con el modelo en el título (alias de generación).

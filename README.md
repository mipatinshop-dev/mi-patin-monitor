# mi-patin-monitor
Monitor externo de https://tienda.mi-patin.es — solo páginas públicas, **sin secretos**. Repositorio público: GitHub Actions sin límite de minutos.
- `smoke.yml` cada hora: tienda abierta, sin errores Liquid, carrito funciona, SSL real de tienda.mi-patin.es y mi-patin.es (≥21 días). Alertas solo al cambiar el estado, como comentario en el PR abierto «Canal de alertas».
- `daily.yml` 05:29 Madrid: livecheck (workflow checks) + checkout real en 20 idiomas (`livecheck/checkout.mjs`: nombres de envío de técnica y recambios traducidos; referencia = nombres españoles de la Storefront API) + velocidad Lighthouse (LCP, CLS, puntuación); problemas → PR «Canal de alertas».
- `weekly.yml` domingo: maquetación en WebKit (Safari) y Firefox, 8 tipos de página × es, de, ru, ar, 390 y 1280 px; resultados como artefactos. Commit de mantenimiento para que GitHub no apague los cron.
- Límite: ≤1 petición por segundo a la tienda (Cloudflare).
- `checks.yml` a demanda (push de `<herramienta>/run.txt` o Run workflow): `livecheck` (tienda, 20 idiomas, países, enlaces, maquetación), `site-check` (mi-patin.es en Chrome real + Lighthouse), `tags-check` (etiquetas Google/Meta de mi-patin.es), `compat-check` (compatibilidad pieza↔modelo: la tienda no afirma más que ewheel.es; lunes automático desde daily.yml). Resultados en la rama `out-<herramienta>` y como artefacto. Movidos aquí el 17.12 desde el repositorio privado (allí cada minuto cuenta).
El monitor interno (sincronización, pedidos, tema) vive en el repositorio privado del conector.

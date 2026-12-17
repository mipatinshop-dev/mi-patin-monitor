# mi-patin-monitor
Monitor externo de https://tienda.mi-patin.es — solo páginas públicas, **sin secretos**. Repositorio público: GitHub Actions sin límite de minutos.
- `smoke.yml` cada hora: tienda abierta, sin errores Liquid, carrito funciona, SSL real de tienda.mi-patin.es y mi-patin.es (≥21 días). Alertas solo al cambiar el estado, como comentario en el PR abierto «Canal de alertas».
- `weekly.yml` domingo: maquetación en WebKit (Safari) y Firefox, 8 tipos de página × es, de, ru, ar, 390 y 1280 px; resultados como artefactos. Commit de mantenimiento para que GitHub no apague los cron.
- Límite: ≤1 petición por segundo a la tienda (Cloudflare).
El monitor interno (sincronización, pedidos, tema) vive en el repositorio privado del conector.

---
title: "¡Hemos migrado! Cómo publica a su hora un blog sin servidor"
description: "Frikiteam dejó WordPress por un sitio estático con Astro. Cómo se resolvieron las entradas programadas, la búsqueda y las redirecciones, y qué falló el día del cambio."
updated: 2026-12-26
---

Cuatro contenedores (PHP, MySQL, Redis y un proxy con TLS), más un script que vigilaba que nada se rompiera. Todo eso hacía falta para servir unos 150 textos que cambiaban, como mucho, una vez al día. Cada visita ejecutaba código para generar una página idéntica a la anterior.

Desde el 22 de noviembre de 2026, frikiteam.es es un sitio estático hecho con [Astro](https://astro.build) 7 y servido desde Cloudflare Workers. Las direcciones antiguas siguen funcionando, el RSS sigue en `/feed/` y no hay cookies. Lo que había que resolver eran tres cosas que parecen pedir un servidor.

## Publicar a las 9:00 sin nadie que publique

La fecha es un dato de cada artículo y hay un único filtro que decide qué existe:

```ts
// src/lib/site.ts
const BUILD_TIME = Date.now();
export async function allPosts() {
  return (await getCollection('posts', (p) => p.data.date.getTime() <= BUILD_TIME))
    .sort((a, b) => b.data.date.getTime() - a.data.date.getTime());
}
```

Las rutas, el RSS y el sitemap leen de ahí, así que una entrada futura no se cuela por ningún lado. Al final de la compilación, otro script revisa los ficheros generados y la detiene si encuentra una programada que se ha publicado o una que toca y falta.

Queda que alguien compile cada mañana. Lo hace una Action de GitHub que llama al *deploy hook* de Cloudflare, con cuatro horas distintas:

```yaml
on:
  schedule:
    - cron: '5 7 * * *'    # 09:05 Madrid en verano
    - cron: '5 8 * * *'    # 09:05 Madrid en invierno
    - cron: '35 9 * * *'   # de recuperación
    - cron: '5 12 * * *'
```

Cuatro, porque el cron de GitHub no es un reloj. Su documentación [avisa de que puede retrasarse y hasta descartar trabajos](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) cuando hay carga. A nosotros nos pasó: el 22/11/2026 no se ejecutó ni el de las 07:05 ni el de las 08:05 UTC, y la entrada de las 09:00 dio 404 hasta lanzar la Action a mano. Los primeros disparos por cron llegaron a las 15:13, 16:11 y 19:29 UTC.

Por eso cada ejecución comprueba antes si la entrada ya está en línea y, en ese caso, no hace nada. Repetir no puede hacer daño.

## Buscar sin base de datos

[Pagefind](https://pagefind.app) indexa el HTML ya compilado, justo después de `astro build`, y el navegador solo descarga los trozos del índice que necesita. El buscador ni siquiera se carga con la página: se pide cuando lo abres, con `/` o `Ctrl/⌘+K`.

Lo medido con Chromium sin caché, una sola pasada por página, así que tómalo como un orden de magnitud: una entrada transfería 170 KB, y abrir el buscador añadía unos 50.

## Redirecciones sin reglas de servidor

Cloudflare lee un fichero `_redirects`. Astro no enruta los ficheros que empiezan por `_`, así que se genera como `redirects.txt` y se renombra al terminar la compilación. De ahí salen las reglas que mantienen vivas las direcciones de WordPress.

Hay una trampa. `/devsecops/` redirigía y `/devsecops`, sin barra, daba 404: la regla solo casa la ruta exacta. Ahora cada una se emite en sus dos variantes.

El otro fichero que importa es el más corto:

```jsonc
{
  "name": "frikiteam-astro",
  "compatibility_date": "2026-11-01",
  "assets": { "directory": "./dist", "not_found_handling": "404-page" }
}
```

No borres ese `wrangler.jsonc`. Sin él, `npx wrangler deploy` intenta configurar el proyecto solo y le añade el adaptador de Cloudflare, que rompe un sitio puramente estático. Fue el primer fallo del despliegue.

Estos fragmentos son los de este blog en noviembre de 2026, recortados. Desde entonces habrán cambiado versiones, así que úsalos como plano y no como plantilla para copiar.

## El día del cambio

El cambio se hizo en cuatro fases, cada una con su comprobación y su vuelta atrás: copia final de WordPress, despliegue del sitio nuevo, cambio de dominio y apagado del viejo, sin borrarlo. Un mismo script repetía unas 45 comprobaciones antes y después.

Si vas a hacer algo parecido, mira la caché. WordPress se servía cacheado un año en el borde de Cloudflare; cambiar el origen sin purgarla y sin quitar las reglas del plugin habría seguido entregando las páginas viejas. Y parar los contenedores no bastaba: tenían `restart: always` y habrían vuelto tras el siguiente reinicio.

Hubo dos tropiezos, y los encontró la comprobación automática. Durante unos minutos la web se sirvió con `noindex`, porque el interruptor estaba en otra rama sin desplegar, y `www` pasó unas horas sin registro DNS. Que una web cargue dice poco: comprueba también la indexación y las redirecciones.

## Para seguir

El esquema de las entradas, el plugin de Markdown, las cabeceras, el SEO y la tabla de errores están en la [página completa de la documentación](https://docs.frikiteam.es/doc/programming/astro/). Las erratas y las dudas se mandan por [GitHub](https://github.com/rasty94/Frikiteam-docs/issues/new/choose).

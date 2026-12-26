---
title: "Tu app de React ya compila: cómo servirla sin 404 ni secretos a la vista"
description: "Nginx en un contenedor, el fallback de rutas, la caché que no te deja con la versión vieja y dónde va la URL de la API."
updated: 2026-12-26
---

Todo funciona con `npm run dev`. Lo subes a un servidor, navegas hasta `/usuarios/42` sin problema, pulsas F5 y te sale un 404. Poco después descubres que la URL de la API apunta a tu portátil.

Ninguna de las dos cosas es un fallo de React. Pasan porque lo que despliegas es muy distinto de lo que usas al programar: `npm run build` deja una carpeta de ficheros estáticos (`dist/` con Vite) y ya está. No hay ningún proceso de Node, solo un `index.html` y unos assets cuyo nombre lleva un hash del contenido. Cualquier servidor web sirve, siempre que le expliques dos cosas.

## La primera: las rutas que no existen

El navegador sabe qué es `/usuarios/42` porque el router vive en JavaScript. El servidor busca un fichero con ese nombre, no lo encuentra y responde 404. La solución es que entregue `index.html` cuando no haya fichero y que el router se encargue.

## La segunda: qué se puede cachear

Los ficheros de `assets/` pueden guardarse un año, porque si cambian, cambian de nombre. `index.html` es el que apunta a ellos, así que el navegador tiene que preguntar siempre si hay uno nuevo. Al revés tendrás usuarios viendo la versión de la semana pasada.

Todo junto en `nginx.conf`:

```nginx
server {
    listen 80;
    root /usr/share/nginx/html;

    add_header_inherit merge;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    location /assets/ {
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    location = /index.html {
        add_header Cache-Control "no-cache";
    }

    location = /config.js {
        add_header Cache-Control "no-store";
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

La línea `add_header_inherit merge` evita una sorpresa clásica de nginx: un `add_header` dentro de un `location` borra todos los de arriba, y las cabeceras de seguridad desaparecen justo donde pusiste la de caché. La directiva existe [desde la versión 1.29.3](https://nginx.org/en/docs/http/ngx_http_headers_module.html#add_header_inherit); con una anterior hay que repetir las cabeceras en cada bloque.

La caché de `assets/` va sin `always` a propósito. Con él, un 404 pasajero durante un despliegue también se guardaría un año.

Si la API cuelga del mismo dominio, añade su `location /api/` con el `proxy_pass`. Si se te olvida, una ruta de API mal escrita devolverá el HTML de la aplicación con un 200, y en la consola verás un `SyntaxError` al leer el JSON.

## La URL de la API

Vite [sustituye](https://vite.dev/guide/env-and-mode.html) `import.meta.env.VITE_API_URL` por su valor al compilar. Queda escrito dentro del JavaScript, y eso tiene dos consecuencias.

La primera es grave: todo lo que pongas en una variable `VITE_` lo puede leer cualquiera. Una clave de un servicio de terceros ahí es una clave publicada. Si ya ha pasado, recompilar no basta; hay que rotarla y mover esa llamada al backend.

La segunda es incómoda: la imagen que probaste en preproducción no sirve para producción, porque lleva la otra URL dentro. Se arregla leyendo la configuración al arrancar el contenedor. Crea `40-config.sh`:

```sh
#!/bin/sh
set -eu
cat > /usr/share/nginx/html/config.js <<CONF
window.APP_CONFIG = { apiUrl: "${API_URL}" };
CONF
```

En `index.html`, carga `<script src="/config.js"></script>` antes del script principal y lee `window.APP_CONFIG.apiUrl` en el código. Sigue siendo público; lo único que cambia es cuándo se escribe.

## La imagen

```dockerfile
FROM node:lts-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --chmod=755 40-config.sh /docker-entrypoint.d/
```

La imagen oficial de nginx ejecuta al arrancar lo que encuentre en `/docker-entrypoint.d/`, pero solo si tiene permiso de ejecución. Node se queda en la primera etapa y no llega a producción.

Al lado, un `.dockerignore`:

```text
node_modules
dist
.git
.env*
```

Sin él, `COPY . .` mete en la imagen los módulos de tu máquina y, peor, tus ficheros `.env`.

```bash
docker build -t mi-app .
docker run --rm -p 8080:80 -e API_URL=https://api.example.com mi-app
```

Comprueba con `curl` contra el contenedor, porque leer la configuración engaña:

```bash
curl -sI http://localhost:8080/usuarios/42
curl -sI http://localhost:8080/config.js
```

La primera tiene que responder 200 y las dos tienen que traer `X-Content-Type-Options`. Los ficheros de esta página están sin construir ni ejecutar, así que esa comprobación no te la saltes.

Falta el TLS, que va en el proxy de delante, sea [Traefik](../traefik/traefik_base.md) o [HAProxy](../haproxy/haproxy_base.md). Y si todavía dudas entre esto y renderizar en servidor: sin una necesidad clara de SEO o de usuarios con redes lentas, me quedaría con los ficheros estáticos. Un proceso de Node hay que vigilarlo.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

La [página completa de React en producción](https://docs.frikiteam.es/doc/programming/react/) añade el pipeline de CI, el tamaño del bundle y la tabla de fallos. Para construir imágenes más pequeñas y rápidas, [optimización de imágenes](../docker/docker_optimizations.md).

---
title: "Imágenes de Docker que pesan poco y no recompilan todo por cambiar una línea"
description: "Separar compilación y ejecución, ordenar el Dockerfile para aprovechar la caché y dejar fuera lo que sobra, con un servicio en Go como ejemplo."
updated: 2026-12-26
---

Cambias una línea de código, lanzas `docker build` y vuelve a descargar todas las dependencias. Cuando termina, la imagen ocupa mucho más que tu programa, porque lleva dentro el compilador, las cabeceras y media distribución que solo hizo falta durante unos segundos.

Las dos cosas salen de un `Dockerfile` como este:

```dockerfile
FROM golang:1.27-alpine
WORKDIR /app
COPY . .
RUN go build -o app
CMD ["./app"]
```

Funciona, y por eso se queda así. El ejemplo es en Go, pero el arreglo vale para cualquier lenguaje que compile o instale dependencias.

Antes de tocar nada, mira de dónde partes:

```bash
docker image ls miapp
docker history miapp
```

El primero da el tamaño total y el segundo, lo que aporta cada capa. Guarda el número para comparar.

## Compila en una imagen y ejecuta en otra

Un `Dockerfile` puede tener varios `FROM`. Cada uno empieza una etapa, y en la imagen final solo queda la última más lo que copies expresamente desde las anteriores. A esto se le llama [multi-stage build](https://docs.docker.com/build/building/multi-stage/).

```dockerfile
# Etapa de compilación
FROM golang:1.27-alpine AS build
WORKDIR /src
COPY go.* ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o /out/app

# Etapa de ejecución
FROM alpine:3.25
RUN apk add --no-cache ca-certificates && adduser -D -u 1000 appuser
COPY --from=build /out/app /usr/local/bin/app
USER appuser
ENTRYPOINT ["app"]
```

El compilador y el código fuente se quedan en la primera etapa. A la segunda pasa un binario. `CGO_ENABLED=0` hace que no dependa de librerías C del sistema, que es lo que permite moverlo sin sorpresas. Y ya que estás reescribiendo el final, `USER` evita que corra como root.

## El orden decide qué se repite

Mira que `go.mod` y `go.sum` se copian antes que el resto del código. Docker reutiliza cada capa mientras no cambie nada de lo que la produce, y en cuanto una cambia, rehace todas las de debajo.

Con `COPY . .` al principio, cualquier edición invalida la descarga de dependencias. Copiando primero los ficheros que las declaran, la descarga solo se repite cuando cambian ellas. La regla general es poner arriba lo que cambia poco y abajo lo que tocas a diario.

La misma lógica explica un fallo clásico en imágenes Debian o Ubuntu. Si `apt-get update` va en un `RUN` y `apt-get install` en otro, el índice de paquetes se queda cacheado y un día intentas instalar versiones que ya no existen. Van juntos, y la limpieza en la misma instrucción, porque borrar en una capa posterior no quita peso a la anterior:

```dockerfile
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
```

## Lo que no debería entrar

`COPY . .` copia todo lo que haya en el directorio: el historial de Git, los binarios que compilaste a mano y, con mala suerte, el `.env` con las contraseñas. Un fichero `.dockerignore` junto al `Dockerfile` lo evita:

```text
.git
.env
*.log
bin/
```

Con varias etapas, además, lo que se quede en la de compilación no llega a la imagen final, pero sí a la caché de la máquina que construye. Los secretos no se copian en ninguna.

## Si aún tarda

Cuando `go.mod` cambia, la capa de dependencias se descarga entera otra vez. BuildKit permite montar una [caché que persiste entre builds](https://docs.docker.com/build/cache/optimize/) sin formar parte de la imagen. Sustituye las dos órdenes `RUN` de la primera etapa por estas:

```dockerfile
RUN --mount=type=cache,target=/go/pkg/mod go mod download
RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 go build -o /out/app
```

Ten en cuenta que esa caché vive en la máquina. En un runner de CI que nace vacío cada vez no encontrarás nada dentro.

## Cuánto más apurar

Para la etapa final, Alpine es un buen punto de partida: es pequeña y tiene shell para mirar dentro cuando algo falla. Si tu programa necesita glibc, usa Debian slim, porque Alpine trae musl y ahí aparecen errores raros. Las imágenes [distroless](https://github.com/GoogleContainerTools/distroless) quitan también el shell y el gestor de paquetes; las elegiría cuando ya sepas depurar sin entrar en el contenedor.

Vuelve a ejecutar `docker image ls` y compara. Y reconstruye de vez en cuando con `docker build --pull`, o seguirás sobre la imagen base que descargaste la primera vez.

Sin construir en una máquina: los fragmentos están contrastados con la documentación de Docker.

## Para seguir

Una imagen pequeña no es un contenedor cerrado: el siguiente paso es [ejecutarlo con los permisos justos](docker_security.md). El resto de consejos, con los volúmenes y la configuración, está en la [página de optimización de la documentación](https://docs.frikiteam.es/doc/docker/docker_optimizations/).

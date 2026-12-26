---
title: "Docker desde cero: tu página en un contenedor y una base de datos que no pierde nada"
description: "Una imagen con tu propia página, un contenedor que puedes borrar sin pena y un fichero Compose con un volumen para lo que sí importa."
updated: 2026-12-26
---

Tienes una aplicación que funciona en tu portátil. La copias a otra máquina y no arranca: falta un paquete, hay otra versión, alguien tocó una configuración hace meses y nadie se acuerda.

Docker resuelve eso empaquetando la aplicación junto con lo que necesita. Se entiende mejor haciéndolo, así que vamos a meter una página web en un contenedor y a ver qué se conserva y qué no cuando lo borras. Necesitas Docker instalado con Compose; la [guía oficial](https://docs.docker.com/get-started/) te lleva hasta ahí.

## Una imagen con tu página

Crea un directorio vacío con un `index.html` dentro y, al lado, un fichero llamado `Dockerfile`:

```dockerfile
FROM nginx:1.30-alpine
COPY index.html /usr/share/nginx/html/index.html
```

La primera línea dice de dónde partes: la imagen oficial de Nginx sobre Alpine, una distribución muy pequeña. La segunda copia tu fichero donde Nginx lo sirve. Constrúyela:

```bash
docker build -t mi-web:1.0 .
```

Lo que acabas de crear es una **imagen**: un paquete de solo lectura. Todavía no hay nada en marcha.

## Un contenedor a partir de ella

```bash
docker run -d --name web -p 127.0.0.1:8080:80 mi-web:1.0
docker ps
```

Abre `http://localhost:8080` y deberías ver tu página. Ese proceso en marcha es un **contenedor**, y de la misma imagen puedes arrancar los que quieras. `-d` lo deja en segundo plano y `-p` une el puerto 8080 de tu equipo con el 80 de dentro. El `127.0.0.1` de delante evita que quede expuesto a toda la red, que es lo que pasa si escribes solo `8080:80`.

Cuando algo falle, lo primero es `docker logs web`.

Ahora cambia el texto de `index.html` y recarga. No pasa nada, porque la página que se sirve es la copia que quedó dentro de la imagen. Para ver el cambio construyes otra versión y sustituyes el contenedor:

```bash
docker build -t mi-web:1.1 .
docker rm -f web
docker run -d --name web -p 127.0.0.1:8080:80 mi-web:1.1
```

Esta es la costumbre que cuesta coger si vienes de administrar servidores. Un contenedor no se arregla por dentro: se tira y se crea otro. Todo lo que quieras conservar tiene que estar fuera.

## Lo que no se puede tirar

Con una web estática da igual. Con una base de datos, borrar el contenedor y perder las tablas es un disgusto. Para eso están los **volúmenes**, un espacio que gestiona Docker y que sobrevive al contenedor.

Y como ya son dos piezas, en lugar de encadenar comandos conviene describirlas en un fichero. Borra el contenedor de antes (`docker rm -f web`) y crea `compose.yaml`:

```yaml
services:
  web:
    build: .
    ports:
      - "127.0.0.1:8080:80"
  db:
    image: postgres:18
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?define la contraseña en .env}
    volumes:
      - datos:/var/lib/postgresql

volumes:
  datos:
```

La contraseña va en un fichero `.env` junto al Compose, con una línea `POSTGRES_PASSWORD=` seguida de la tuya, y ese fichero no se sube a Git. La ruta del volumen depende de la versión: desde PostgreSQL 18 la [imagen oficial](https://hub.docker.com/_/postgres) espera el montaje en `/var/lib/postgresql`, y muchos ejemplos antiguos usan `/var/lib/postgresql/data`.

```bash
docker compose up -d --build
docker compose ps
```

La base de datos no publica ningún puerto. Los dos servicios comparten una red que Compose crea solo, y desde `web` la base se alcanza por el nombre `db`. Aquí Nginx no la usa; está para que veas cómo se declara.

Si antes veías ficheros Compose que empezaban por `version:`, esa línea [ya no hace falta](https://docs.docker.com/reference/compose-file/version-and-name/) y Compose avisa de que está obsoleta.

## Parar sin perder datos

`docker compose down` elimina los contenedores y la red, y deja el volumen. Al levantar de nuevo, los datos siguen ahí. En cambio, `docker compose down -v` borra también los volúmenes. Esa `-v` se escribe en un segundo y no pregunta.

Un volumen tampoco es una copia de seguridad: vive en el mismo disco que todo lo demás.

Los ejemplos están sin probar en una máquina: se han contrastado con la documentación oficial.

## Para seguir

Cuando tu imagen tenga que compilar algo, verás que engorda y tarda: de eso va [cómo adelgazar un Dockerfile](docker_optimizations.md). La referencia de comandos está en la [página de Docker de la documentación](https://docs.frikiteam.es/doc/docker/docker_base/).

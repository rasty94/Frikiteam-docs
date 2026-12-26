---
title: "PostgreSQL en Docker sin atajos: contraseña fuera, usuario propio y copia que restaura"
description: "Lo que cambia entre el compose de cinco líneas y una base que puedas operar: secretos, un rol para la aplicación, memoria, backups y el salto de versión."
updated: 2026-12-26
---

Copias un compose de cinco líneas, pones `postgres` como usuario, la contraseña dentro del fichero y el 5432 abierto. Funciona. Meses después alguien pregunta si hay copia, la aplicación lleva todo ese tiempo entrando como superusuario y no sabes qué pasará al cambiar la etiqueta de la imagen.

Arreglarlo el primer día cuesta poco.

## El compose

```yaml
services:
  db:
    image: postgres:18-alpine
    restart: unless-stopped
    environment:
      POSTGRES_USER: myuser
      POSTGRES_PASSWORD_FILE: /run/secrets/pg_password
      POSTGRES_DB: mydatabase
    secrets:
      - pg_password
    volumes:
      - pgdata:/var/lib/postgresql
    ports:
      - "127.0.0.1:5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U myuser -d mydatabase"]
      interval: 10s
      retries: 5

volumes:
  pgdata:

secrets:
  pg_password:
    file: ./pg_password.txt
```

La contraseña va en `pg_password.txt`, con permisos `600` y fuera de git. Si la aplicación corre en el mismo compose, borra también el bloque `ports`: llega a la base por el nombre `db`.

Mira la ruta del volumen. Desde la versión 18, [la imagen oficial se monta en `/var/lib/postgresql`](https://hub.docker.com/_/postgres). En la 17 y anteriores era `/var/lib/postgresql/data`, y copiar la ruta que no toca es una forma muy tonta de acabar con los datos fuera de tu volumen.

## Un rol para la aplicación

`myuser` es superusuario. Es tu llave de mantenimiento, no la de la aplicación. Entra con `docker compose exec db psql -U myuser -d mydatabase` y crea otro:

```sql
CREATE ROLE app LOGIN;
\password app
CREATE DATABASE appdb OWNER app;
REVOKE CONNECT ON DATABASE appdb FROM PUBLIC;
```

`\password` pide la clave sin dejarla en el historial. `app` manda en su base y en nada más.

Si luego quieres un usuario de solo lectura para Grafana, hay una trampa: los permisos por defecto van ligados a quien crea las tablas. La [página completa](https://docs.frikiteam.es/doc/databases/postgres/) tiene las órdenes con el `FOR ROLE app` que hace falta.

## La memoria, sin volverse loco

Los valores de serie son para una máquina pequeña. Como punto de partida, `shared_buffers` en torno a la cuarta parte de la memoria que tenga el contenedor. Con `work_mem`, prudencia: no es un límite por conexión, sino por cada ordenación o hash, y una consulta complicada usa varias a la vez.

Si la aplicación se queda sin conexiones, subir `max_connections` es la salida cómoda y la que peor envejece, porque cada conexión cuesta memoria. Revisa el pool de la aplicación y, si no llega, pon un PgBouncer delante.

## La copia son dos ficheros

```bash
docker compose exec -T db pg_dump -U myuser -Fc appdb > appdb-$(date +%F).dump
docker compose exec -T db pg_dumpall -U myuser --globals-only > globals-$(date +%F).sql
```

El segundo guarda los roles, que [`pg_dump`](https://www.postgresql.org/docs/current/app-pgdump.html) no incluye. Sin él, restaurar en una máquina nueva falla preguntando por un usuario que no existe.

Y ahora restáuralo, en una base de prueba:

```bash
docker compose exec -T db createdb -U myuser prueba
docker compose exec -T db pg_restore -U myuser -d prueba --no-owner < appdb-2026-12-26.dump
```

Hasta que eso no termine bien no tienes copia, tienes un fichero. Sácalo del servidor y programa las dos órdenes con un temporizador.

## El salto de versión mayor

Pasar de una 18 a la siguiente versión menor es cambiar la imagen. Pasar de 18 a 19 no: el formato de los datos cambia y la nueva no puede usar lo que dejó la anterior tal cual.

Lo más seguro en una base de tamaño modesto es volcar con la versión vieja, levantar la nueva con un volumen vacío y restaurar, primero los roles y luego los datos. No borres el volumen antiguo hasta que la aplicación lleve un tiempo funcionando. `pg_upgrade` es más rápido en bases grandes, pero en contenedores necesita los binarios de las dos versiones y se complica.

El compose está sin probar en un contenedor: sigue la documentación de la imagen y de PostgreSQL.

## Para seguir

En la [página completa de PostgreSQL](https://docs.frikiteam.es/doc/databases/postgres/) están `pg_hba.conf`, cómo encontrar una consulta lenta y una tabla de averías. Si una sola instancia ya no te vale, [PostgreSQL en alta disponibilidad](postgresql_ha.md).

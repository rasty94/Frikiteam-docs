---
title: "PostgreSQL in Docker without shortcuts: password outside, its own user and a backup that restores"
description: "What changes between the five-line compose file and a database you can operate: secrets, a role for the application, memory, backups and major upgrades."
updated: 2026-12-26
---

You copy a five-line compose file, set `postgres` as the user, the password inside the file and 5432 open. It works. Months later someone asks whether there is a backup, the application has been connecting as superuser all along and you do not know what will happen when you change the image tag.

Fixing it on day one costs little.

## The compose file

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

The password goes in `pg_password.txt`, with `600` permissions and out of git. If the application runs in the same compose project, delete the `ports` block too: it reaches the database by the name `db`.

Watch the volume path. Since version 18, [the official image is mounted at `/var/lib/postgresql`](https://hub.docker.com/_/postgres). In 17 and earlier it was `/var/lib/postgresql/data`, and copying the wrong path is a very silly way to end up with your data outside your volume.

## A role for the application

`myuser` is a superuser. It is your maintenance key, not the application's. Get in with `docker compose exec db psql -U myuser -d mydatabase` and create another one:

```sql
CREATE ROLE app LOGIN;
\password app
CREATE DATABASE appdb OWNER app;
REVOKE CONNECT ON DATABASE appdb FROM PUBLIC;
```

`\password` asks for the key without leaving it in the history. `app` rules its own database and nothing else.

If you later want a read-only user for Grafana, there is a catch: default privileges are tied to whoever creates the tables. The [full page](https://docs.frikiteam.es/en/doc/databases/postgres/) has the statements with the `FOR ROLE app` they need.

## Memory, without going overboard

The defaults are meant for a small machine. As a starting point, set `shared_buffers` to around a quarter of the memory the container has. With `work_mem`, be careful: it is not a limit per connection but per sort or hash, and a complicated query uses several at once.

If the application runs out of connections, raising `max_connections` is the easy way out and the one that ages worst, because every connection costs memory. Check the application's pool and, if that is not enough, put PgBouncer in front.

## The backup is two files

```bash
docker compose exec -T db pg_dump -U myuser -Fc appdb > appdb-$(date +%F).dump
docker compose exec -T db pg_dumpall -U myuser --globals-only > globals-$(date +%F).sql
```

The second one keeps the roles, which [`pg_dump`](https://www.postgresql.org/docs/current/app-pgdump.html) does not include. Without it, restoring on a new machine fails asking for a user that does not exist.

And now restore it, into a test database:

```bash
docker compose exec -T db createdb -U myuser prueba
docker compose exec -T db pg_restore -U myuser -d prueba --no-owner < appdb-2026-12-26.dump
```

Until that finishes cleanly you do not have a backup, you have a file. Get it off the server and schedule both commands with a timer.

## The major version jump

Going from an 18 to its next minor release means changing the image. Going from 18 to 19 does not work that way: the data format changes and the new one cannot use what the old one left as it is.

The safest route for a modest database is to dump with the old version, start the new one with an empty volume and restore, roles first and then data. Do not delete the old volume until the application has been running for a while. `pg_upgrade` is faster on large databases, but in containers it needs the binaries of both versions and gets fiddly.

The compose file is untested in a container: it follows the image and PostgreSQL documentation.

## Keep going

The [full PostgreSQL page](https://docs.frikiteam.es/en/doc/databases/postgres/) has `pg_hba.conf`, how to find a slow query and a troubleshooting table. If a single instance is no longer enough, [PostgreSQL high availability](postgresql_ha.md).

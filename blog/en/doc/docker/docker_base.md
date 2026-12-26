---
title: "Docker from scratch: your page in a container and a database that keeps its data"
description: "An image with your own page, a container you can delete without regret and a Compose file with a volume for what matters."
updated: 2026-12-26
---

You have an application that works on your laptop. You copy it to another machine and it won't start: a package is missing, there is a different version, someone changed a setting months ago and nobody remembers.

Docker solves that by packaging the application together with what it needs. It makes more sense once you do it, so let's put a web page in a container and see what survives and what doesn't when you delete it. You need Docker with Compose installed; the [official guide](https://docs.docker.com/get-started/) gets you there.

## An image with your page

Create an empty directory with an `index.html` in it and, next to it, a file called `Dockerfile`:

```dockerfile
FROM nginx:1.30-alpine
COPY index.html /usr/share/nginx/html/index.html
```

The first line says where you start from: the official Nginx image on Alpine, a very small distribution. The second copies your file to where Nginx serves it. Build it:

```bash
docker build -t mi-web:1.0 .
```

What you just created is an **image**: a read-only package. Nothing is running yet.

## A container from it

```bash
docker run -d --name web -p 127.0.0.1:8080:80 mi-web:1.0
docker ps
```

Open `http://localhost:8080` and you should see your page. That running process is a **container**, and you can start as many as you like from the same image. `-d` leaves it in the background and `-p` joins port 8080 on your computer to port 80 inside. The `127.0.0.1` in front keeps it from being exposed to the whole network, which is what happens if you write just `8080:80`.

When something fails, start with `docker logs web`.

Now change the text in `index.html` and reload. Nothing happens, because the page being served is the copy that stayed inside the image. To see the change you build another version and replace the container:

```bash
docker build -t mi-web:1.1 .
docker rm -f web
docker run -d --name web -p 127.0.0.1:8080:80 mi-web:1.1
```

This is the habit that takes getting used to if you come from running servers. You don't fix a container from the inside: you throw it away and create another. Anything you want to keep has to live outside.

## What you can't throw away

With a static website it makes no difference. With a database, deleting the container and losing the tables hurts. That is what **volumes** are for: space managed by Docker that outlives the container.

And since there are now two pieces, instead of chaining commands you are better off describing them in a file. Delete the earlier container (`docker rm -f web`) and create `compose.yaml`:

```yaml
services:
  web:
    build: .
    ports:
      - "127.0.0.1:8080:80"
  db:
    image: postgres:18
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?set the password in .env}
    volumes:
      - datos:/var/lib/postgresql

volumes:
  datos:
```

The password goes in a `.env` file next to the Compose file, with a line `POSTGRES_PASSWORD=` followed by yours, and that file does not go into Git. The volume path depends on the version: from PostgreSQL 18 on, the [official image](https://hub.docker.com/_/postgres) expects the mount at `/var/lib/postgresql`, while many older examples use `/var/lib/postgresql/data`.

```bash
docker compose up -d --build
docker compose ps
```

The database publishes no port. Both services share a network that Compose creates on its own, and from `web` the database is reachable by the name `db`. Nginx doesn't use it here; it is there so you can see how it is declared.

If you have seen Compose files starting with `version:`, that line [is no longer needed](https://docs.docker.com/reference/compose-file/version-and-name/) and Compose warns that it is obsolete.

## Stopping without losing data

`docker compose down` removes the containers and the network, and leaves the volume. When you bring it up again, the data is still there. `docker compose down -v`, on the other hand, deletes the volumes too. That `-v` takes a second to type and doesn't ask.

A volume is not a backup either: it lives on the same disk as everything else.

The examples have not been tried on a machine: they were checked against the official documentation.

## Where to go next

Once your image has to compile something, you will see it get fat and slow: that is what [slimming down a Dockerfile](docker_optimizations.md) is about. The command reference is in the [Docker page of the documentation](https://docs.frikiteam.es/en/doc/docker/docker_base/).

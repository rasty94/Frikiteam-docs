---
title: "Traefik: publish a container over HTTPS without touching the proxy"
description: "Traefik with Let's Encrypt in front of Docker: each new service announces itself with a few labels and the certificate arrives on its own."
updated: 2026-12-26
---

You have several services in Docker, each on its own port. For every new one you edit the proxy configuration, reload it and remember, or not, about the certificate.

Traefik turns this around: the container says which name it wants to be published under and the proxy reconfigures itself. Let's set it up for a public domain, with HTTPS from Let's Encrypt.

## The proxy

You need Docker, a DNS name pointing at the machine and ports 80 and 443 reachable from the internet. First, a network shared by the proxy and whatever you publish:

```bash
docker network create proxy
```

And its `docker-compose.yml`:

```yaml
services:
  traefik:
    image: traefik:v3.8
    restart: unless-stopped
    security_opt:
      - no-new-privileges:true
    networks: [proxy]
    ports:
      - "80:80"
      - "443:443"
    command:
      - "--providers.docker=true"
      - "--providers.docker.exposedbydefault=false"
      - "--providers.docker.network=proxy"
      - "--entryPoints.web.address=:80"
      - "--entryPoints.websecure.address=:443"
      - "--entryPoints.web.http.redirections.entryPoint.to=websecure"
      - "--entryPoints.web.http.redirections.entryPoint.scheme=https"
      - "--entryPoints.websecure.http.tls.certresolver=le"
      - "--certificatesresolvers.le.acme.email=your-email@example.com"
      - "--certificatesresolvers.le.acme.storage=/letsencrypt/acme.json"
      - "--certificatesresolvers.le.acme.httpchallenge.entrypoint=web"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - ./letsencrypt:/letsencrypt

networks:
  proxy:
    external: true
```

The `exposedbydefault=false` line is the one I would never remove: without it, any container you start, a database included, gets published.

Pin the image version. And if you copy an old example, watch out: releases [before 3.6.1](https://github.com/traefik/traefik/releases/tag/v3.6.1) can't talk to Docker Engine 29 and the log fills up with `client version 1.24 is too old`.

## The service

The application's compose file has no `ports:`. Only the network and the labels:

```yaml
services:
  whoami:
    image: traefik/whoami
    restart: unless-stopped
    networks: [proxy]
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.whoami.rule=Host(`whoami.example.com`)"
      - "traefik.http.routers.whoami.entrypoints=websecure"

networks:
  proxy:
    external: true
```

Start both with `docker compose up -d` and visit `https://whoami.example.com`. If your container exposes several ports, say which one with `traefik.http.services.whoami.loadbalancer.server.port=8080`.

## The certificate

Traefik requests it the first time and renews it itself. It keeps it, private keys included, in `acme.json`: preserve that file and include it in your backups.

While testing, use the Let's Encrypt staging environment, because [failed attempts are limited](https://letsencrypt.org/docs/rate-limits/). Add `--certificatesresolvers.le.acme.caserver=https://acme-staging-v02.api.letsencrypt.org/directory`. The browser will complain, as expected. Once it works, remove the line and delete `acme.json` so it requests a real one.

If port 80 isn't reachable or you want a wildcard, you need the DNS-01 challenge with your provider's API. [Which certificate to request](../networking/certificados_tls.md) explains the difference.

## Worth knowing before you leave it running

Mounting the Docker socket in a container gives it, in practice, control over the host. `:ro` doesn't prevent that, because it protects the file and not the API. If that risk doesn't suit you, put a socket proxy in front that limits the calls, or configure Traefik with files.

The web dashboard shows your whole topology. In this setup it isn't published, and I would leave it that way unless you put it behind authentication and only for your LAN or VPN. Never with `--api.insecure=true` on a server.

When something doesn't work, `docker logs` on the Traefik container usually says why. A 404 means no router matches that name; a 502, that it reaches the container on the wrong port; the self-signed certificate, that Let's Encrypt failed.

And if you already run Nginx or HAProxy? If your services rarely change, stay where you are. Traefik pays off when containers come and go.

The compose files follow the official Traefik documentation; they haven't been run on a machine for this article.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Read next

Middlewares, a secure dashboard, metrics and the troubleshooting table are on the [full documentation page](https://docs.frikiteam.es/en/doc/traefik/traefik_base/). If you use the socket, read [Docker security](../docker/docker_security.md) first.

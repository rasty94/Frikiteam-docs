---
title: "Give a login to the app that has none, with Authentik and Traefik"
description: "Forward auth step by step: deploy Authentik, protect an internal panel with Traefik and leave no back door open."
updated: 2026-12-26
---

You have an internal panel that asks for no password. It doesn't because its author assumed nobody would ever reach it, and so far you have got away with it. Maybe it is the metrics viewer, an admin interface or that little tool you set up one Sunday.

You don't need to touch the application. You can put a doorman in front that asks who you are before letting each request through. With [Authentik](https://docs.goauthentik.io/) and Traefik that is called *forward auth*, and along the way you get a single place for users for whatever does support OIDC or SAML.

If you only want the latter and already have [Keycloak](keycloak.md), stay with Keycloak. Authentik wins when there are applications like your panel, because the authentication proxy is included.

## Bring it up

You need Docker Compose, a Traefik that already serves TLS and a machine with at least 2 cores and 2 GB of RAM. The project publishes its own `compose.yml`, and using it beats copying one from a blog:

```bash
curl -O https://docs.goauthentik.io/compose.yml
echo "PG_PASS=$(openssl rand -base64 36 | tr -d '\n')" >> .env
echo "AUTHENTIK_SECRET_KEY=$(openssl rand -base64 60 | tr -d '\n')" >> .env
echo "AUTHENTIK_WEB__BASE_URL=https://auth.example.com" >> .env
chmod 600 .env
docker compose up -d
```

The third variable is Authentik's public URL. Since version 2026.11 [it is required](https://docs.goauthentik.io/releases/2026.11/). Keep the `.env` in your password manager, because without that secret key a restore is left lame.

The first time you open port 9000 it asks for the password of the `akadmin` user. Do it as soon as it starts: until then, whoever gets there first can set it.

## Tell it what to protect

In the admin interface you create two things that go together. A proxy *provider*, in forward auth mode for a single application, where the external host is the panel's URL, for example `https://panel.example.com`. And an *application* that uses it, which is where you decide who gets in. Bind a group to it; with no restriction, any user you have gets through.

The third step is often forgotten: add that application to the embedded *outpost*. The outpost is the component that answers Traefik, and it knows nothing about the application until you assign it.

## Tell Traefik

This is the dynamic file, with the panel at `panel:8080`, inside a network shared by Traefik, Authentik and the application:

```yaml
http:
  middlewares:
    authentik:
      forwardAuth:
        address: http://server:9000/outpost.goauthentik.io/auth/traefik
        trustForwardHeader: true
        authResponseHeaders:
          - X-authentik-username
          - X-authentik-groups
          - X-authentik-email

  routers:
    panel:
      rule: "Host(`panel.example.com`)"
      middlewares: [authentik]
      priority: 10
      service: panel
      tls: {}
    panel-auth:
      rule: "Host(`panel.example.com`) && PathPrefix(`/outpost.goauthentik.io/`)"
      priority: 15
      service: authentik
      tls: {}

  services:
    panel:
      loadBalancer:
        servers:
          - url: http://panel:8080
    authentik:
      loadBalancer:
        servers:
          - url: http://server:9000
```

The second router is the one almost everybody forgets. The way back from login goes through `/outpost.goauthentik.io/` on the panel's domain, and without that route you authenticate fine and end up in a redirect loop. The format follows the [official Traefik configuration](https://docs.goauthentik.io/add-secure-apps/providers/proxy/server_traefik/), not run here.

Open the panel in a private window. It should send you to the login and bring you back to the panel. Then try with a user outside the group and check that they stay out.

## The back door

If the panel still publishes its port on the network, all of this is scenery. Whoever goes in directly skips the login, and can also make up the `X-authentik-username` header your application may believe. Remove the panel's `ports:` and let only Traefik reach it.

## Before you rely on it

With a doorman in front of your services, locking yourself out hurts. Create a second admin account and test it. If you are going to change the login flows, clone the default one and work on the copy.

Turn on a second factor too, with a catch that misleads: the stage that validates it, by default, [lets through anyone who has none configured](https://docs.goauthentik.io/add-secure-apps/flows-stages/stages/authenticator_validate/). To force it, change that action to *Configure*, and each user will register one the next time they log in.

And back up three things together: the PostgreSQL dump, the secret key and the `data` directory.

## Where to go next

The [full Authentik page](https://docs.frikiteam.es/en/doc/identity/authentik/) explains the model of flows, stages and policies, OIDC with Grafana and the backup. If you're unsure about the provider, see [Keycloak](keycloak.md) or [Dex](dex.md).

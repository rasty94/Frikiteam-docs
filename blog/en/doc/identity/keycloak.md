---
title: "One user for the whole lab: Keycloak in front of Grafana"
description: "Run Keycloak with PostgreSQL behind your proxy, connect the first application over OIDC and have a backup before you depend on it."
updated: 2026-12-26
---

Grafana has its users, Proxmox has its own, Gitea a few more. Adding someone means several forms, and removing them means remembering every one. The account you forget keeps working for months.

Keycloak puts that login in one place: applications ask it who you are. In exchange you now operate the service everything else depends on, so here we set it up with a single application and a backup from day one.

## Keycloak and its database

`start-dev` is fine for five minutes of poking around. To keep it you need `start` mode, a separate database and a proxy with TLS in front ([Traefik](../traefik/traefik_base.md) or [HAProxy](../haproxy/haproxy_base.md)).

```yaml
services:
  postgres:
    image: postgres:16
    restart: unless-stopped
    environment:
      POSTGRES_DB: keycloak
      POSTGRES_USER: keycloak
      POSTGRES_PASSWORD: ${KC_DB_PASSWORD}
    volumes:
      - ./postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U keycloak -d keycloak"]
      interval: 10s
      retries: 5

  keycloak:
    image: quay.io/keycloak/keycloak:26.8.4
    restart: unless-stopped
    command: start
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      KC_DB: postgres
      KC_DB_URL: jdbc:postgresql://postgres:5432/keycloak
      KC_DB_USERNAME: keycloak
      KC_DB_PASSWORD: ${KC_DB_PASSWORD}
      KC_HOSTNAME: https://sso.ejemplo.com
      KC_HTTP_ENABLED: "true"
      KC_PROXY_HEADERS: xforwarded
      KC_BOOTSTRAP_ADMIN_USERNAME: admin
      KC_BOOTSTRAP_ADMIN_PASSWORD: ${KC_ADMIN_PASSWORD}
    ports:
      - "127.0.0.1:8080:8080"
```

Both passwords go in a `.env` file next to it, with `600` permissions and out of git. 26.8.4 is the version at the end of December 2026; pin whatever is current when you read this, never `latest`.

Almost every first-day headache comes from the proxy. Keycloak builds the addresses it returns from what it believes its public URL is. `KC_HOSTNAME` tells it, and `KC_PROXY_HEADERS` lets it trust the `X-Forwarded-*` headers. The proxy has to [overwrite those headers](https://www.keycloak.org/server/reverseproxy), not append to whatever the client sends, or anyone can fake their IP.

Expose only `/realms/`, `/resources/` and `/.well-known/`. The `/admin` console and the `master` realm stay on your management network.

## Your own account first

The `admin` account you put in `.env` is [temporary](https://www.keycloak.org/server/bootstrap-admin-recovery) and is only created on the first start. Sign in with it, create your own administrator in `master` with a second factor and delete the other one.

Then create a realm for your own things, for example `frikiteam`. Your users go there. `master` is only for administering Keycloak.

## Connecting Grafana

In the new realm, *Clients → Create client*, with OpenID Connect and the identifier `grafana`. Turn on *Client authentication*, copy the secret from the *Credentials* tab and put the exact address in *Valid redirect URIs*:

```text
https://grafana.ejemplo.com/login/generic_oauth
```

No asterisks. A wildcard there lets someone send the authorization code somewhere else.

In Grafana these are the variables:

```bash
GF_SERVER_ROOT_URL=https://grafana.ejemplo.com
GF_AUTH_GENERIC_OAUTH_ENABLED=true
GF_AUTH_GENERIC_OAUTH_NAME=Keycloak
GF_AUTH_GENERIC_OAUTH_CLIENT_ID=grafana
GF_AUTH_GENERIC_OAUTH_CLIENT_SECRET=${GRAFANA_CLIENT_SECRET}
GF_AUTH_GENERIC_OAUTH_SCOPES="openid profile email"
GF_AUTH_GENERIC_OAUTH_AUTH_URL=https://sso.ejemplo.com/realms/frikiteam/protocol/openid-connect/auth
GF_AUTH_GENERIC_OAUTH_TOKEN_URL=https://sso.ejemplo.com/realms/frikiteam/protocol/openid-connect/token
GF_AUTH_GENERIC_OAUTH_API_URL=https://sso.ejemplo.com/realms/frikiteam/protocol/openid-connect/userinfo
```

Keep the first one: Grafana uses it to build the return address. If Keycloak answers `Invalid parameter: redirect_uri`, compare the one in the browser's address bar with the one you declared, character by character.

That gets you in. Permissions are the next step: Keycloak does not send groups in the token unless you add a *Group Membership* mapper, and the *Client scopes → Evaluate* screen shows you what the application will receive.

## Before connecting the second one

Everything that matters is in PostgreSQL. Take a dump and check that it restores into another database.

```bash
docker compose exec -T postgres pg_dump -U keycloak keycloak | gzip > keycloak-$(date +%F).sql.gz
```

Exporting realms to JSON is useful for versioning the configuration, but [it is not a backup](https://www.keycloak.org/server/importExport): it leaves out events, sessions and revoked tokens.

The dump is also your way back when upgrading. Keycloak changes the schema when a new version starts and [cannot undo it](https://www.keycloak.org/docs/latest/upgrading/index.html).

Finally, leave a local emergency account in each application, stored in your password manager. The day Keycloak will not start, you will want it.

The whole setup is untested on this version: it comes from the Keycloak and Grafana documentation.

## Keep going

The [full Keycloak page](https://docs.frikiteam.es/en/doc/identity/keycloak/) covers mappers, LDAP federation and a troubleshooting table. If it feels like too much for your home, look at [Authentik](authentik.md).

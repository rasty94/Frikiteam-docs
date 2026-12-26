---
title: "One login for your tools with Dex, without moving your user directory"
description: "How to put Dex in front of Keystone, LDAP or another provider so Grafana and friends speak OIDC, and when something else suits you better."
updated: 2026-12-26
---

You already have your users somewhere: an LDAP, your OpenStack's Keystone, an external provider. And still Grafana has its own accounts, the tool next to it has others, and offboarding someone means going door to door.

[Dex](https://dexidp.io/docs/) sits in the middle. On one side it talks to your directory through a "connector". On the other it offers OpenID Connect, which is what most modern applications know how to consume. Your directory doesn't move and the applications only know Dex.

It isn't an identity manager. If what you want is to create users, require a second factor and have a portal to administer everything, look at [Keycloak](keycloak.md) or [Authentik](authentik.md). Dex fits when the users already exist and all you're missing is translating them into OIDC.

## Bringing it up

One container, one config file and one volume:

```yaml
services:
  dex:
    image: ghcr.io/rasty94/dex:fork-v2.4.0
    restart: unless-stopped
    command: ["dex", "serve", "/etc/dex/config.yaml"]
    ports:
      - "127.0.0.1:5556:5556"
    environment:
      GRAFANA_CLIENT_SECRET: ${GRAFANA_CLIENT_SECRET}
      KEYSTONE_PASSWORD: ${KEYSTONE_PASSWORD}
    volumes:
      - ./config.yaml:/etc/dex/config.yaml:ro
      - dex-data:/var/dex

volumes:
  dex-data:
```

The image is the one from [my Dex fork](https://github.com/rasty94/dex). With Keystone 2026.2's default policies, the session dropped as soon as the access token expired, and [that version fixes it](https://github.com/rasty94/dex/releases/tag/fork-v2.4.0). If you don't use Keystone, the [official one](https://github.com/dexidp/dex/pkgs/container/dex) will do.

The volume matters: that's where the SQLite database with the signing keys and sessions lives. Without it, recreating the container means everyone has to log in again.

The port only listens locally because your TLS reverse proxy goes in front. The two variables come from a `.env` file you don't push to Git.

## The config file

This example authenticates against Keystone and registers Grafana as a client:

```yaml
issuer: https://dex.example.com/dex

storage:
  type: sqlite3
  config:
    file: /var/dex/dex.db

web:
  http: 0.0.0.0:5556

staticClients:
  - id: grafana
    name: "Grafana"
    secretEnv: GRAFANA_CLIENT_SECRET
    redirectURIs:
      - "https://grafana.example.com/login/generic_oauth"

connectors:
  - type: keystone
    id: keystone
    name: "OpenStack Keystone"
    config:
      keystoneHost: https://keystone.example.com:5000
      domain: default
      keystoneUsername: dex-service
      keystonePassword: $KEYSTONE_PASSWORD
```

The `issuer` is the line that causes the most trouble. It has to be the exact URL that both the user's browser and the application's server use to reach Dex. If you put `127.0.0.1` because it works on your machine, it will fail as soon as Grafana is on another machine or in another container.

The `dex-service` account deserves a moment. The [Keystone connector](https://dexidp.io/docs/connectors/keystone/) asks for a user with the admin role, so that password is worth much more than it looks. Dedicated account, its own password and never in the repository.

With a different source only the `connectors` block changes. The [list of connectors](https://dexidp.io/docs/connectors/) includes LDAP, OIDC, SAML and GitHub, and each one provides different data, so check on its page whether it gives you groups.

## The Grafana side

```ini
[auth.generic_oauth]
enabled = true
client_id = grafana
scopes = openid profile email groups
auth_url = https://dex.example.com/dex/auth
token_url = https://dex.example.com/dex/token
api_url = https://dex.example.com/dex/userinfo
```

Pass the secret through the `GF_AUTH_GENERIC_OAUTH_CLIENT_SECRET` variable, and check that `root_url` is Grafana's public address, because the callback URL is built from it. It has to match the one in `redirectURIs` character for character.

## Test before handing it out

First, that Dex answers from where the application is:

```bash
curl https://dex.example.com/dex/.well-known/openid-configuration
```

If it returns JSON with the `issuer` you expect, try logging in with an ordinary user. Then look at what the application received: email and groups are what usually go missing, and permissions depend on them. Keep a local admin account in Grafana until all of this works.

## Further reading

The [Dex page in the documentation](https://docs.frikiteam.es/en/doc/identity/dex/) has the OIDC flow diagrams and the integration checklist. If you found yourself missing user management while reading, [Authentik](authentik.md) is your next article.

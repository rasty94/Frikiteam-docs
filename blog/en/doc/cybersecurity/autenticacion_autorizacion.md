---
title: "OIDC, SAML or LDAP: how to give your services a single login"
description: "What each protocol does, which one to pick for each application and the configuration mistakes that turn single sign-on into an open door."
updated: 2026-12-26
---

You have Grafana, a Git server, a couple of admin panels and a Kubernetes cluster, each with its own users and passwords. The day someone leaves the team you have to remember to delete them everywhere, and one always slips through.

The way out is for applications to stop storing passwords and ask a single place who is who. There are three protocols you will run into for that, and they do different jobs.

## Which one to use

**LDAP** is a directory: a tree of users and groups that applications query. To check a password, the application receives it and tries it against the directory with a *bind* operation. It works and very old software supports it, but the password goes through every application and there is no shared session. Use it as the user store, or with programs that can't do anything else.

**SAML** is real single sign-on. The application sends you to the identity provider, you authenticate there and a signed XML assertion comes back. You will find it in corporate products. If it is all the application offers, go ahead.

**OpenID Connect (OIDC)** does the same with JSON and tokens, and it is what I would pick for anything new. It sits on top of OAuth 2.0, which on its own is for authorization (granting limited access to a resource), not for knowing who you are. That identity layer is what OIDC adds.

A provider such as Keycloak speaks OIDC and SAML towards applications and can read users from an LDAP, so you don't have to choose one for everything. If you already have Linux machines to manage, FreeIPA gives you the directory with Kerberos and `sudo` rules.

## Bringing up a Keycloak to try it

```bash
docker run -p 127.0.0.1:8080:8080 \
  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
  -e KC_BOOTSTRAP_ADMIN_PASSWORD='change-me' \
  quay.io/keycloak/keycloak:latest start-dev
```

The `KC_BOOTSTRAP_ADMIN_*` variables [replace the old](https://www.keycloak.org/server/containers) `KEYCLOAK_ADMIN` ones still found in many tutorials. Publishing it on `127.0.0.1` only matters: `start-dev` runs over HTTP and is not meant to be exposed.

Then you create a *realm*, register each application as a client and add users, or connect the directory you already have.

## What gets configured wrong

The flow you want is *authorization code*: the application gets a single-use code and exchanges it for the tokens. Turn it on with PKCE. The [OAuth security guide (RFC 9700)](https://www.rfc-editor.org/rfc/rfc9700.html) requires it for clients that can't keep a secret and recommends it for the rest; the same guide forbids the password flow and advises against the implicit one. Also register the exact redirect URL, with no wildcards.

The other place where it breaks is token validation. Decoding a JWT is not verifying it. You have to check the signature with the provider's public keys, the expiry, who issued it and for whom:

```javascript
import { createRemoteJWKSet, jwtVerify } from 'jose';

const issuer = 'https://keycloak.example.com/realms/myrealm';
const jwks = createRemoteJWKSet(new URL(`${issuer}/protocol/openid-connect/certs`));

const { payload } = await jwtVerify(token, jwks, {
  issuer,
  audience: 'my-api',
  algorithms: ['RS256'],
});
```

`audience` is the one most often forgotten. Without it, a token issued for another application on the same provider works on yours. In Keycloak you will need to add an audience *mapper* so that `my-api` shows up in the token.

Being authenticated doesn't grant permission for everything either. The roles or groups in the token say what each person can do, and your application still has to check it. Hand out the minimum.

And since everything now hangs from one account, turn on a second factor in the provider, starting with administrators. If it goes down, access goes down with it, so keep a local emergency user in whatever you can't afford to lose.

The examples were checked against the documentation and have not been tested in a lab.

## Where to go next

To set it up properly, see the [Keycloak](../identity/keycloak.md) or [Authentik](../identity/authentik.md) guides. The LDAP, FreeIPA and Kubernetes OIDC examples are on the [authentication and authorization page](https://docs.frikiteam.es/en/doc/cybersecurity/autenticacion_autorizacion/).

---
title: "Dex IdP (Federated OIDC)"
description: "Deploying and configuring Dex as a federated OIDC provider to unify login across Kubernetes and internal tools."
tags: ['identity', 'cybersecurity']
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: intermediate
category: Identity Management
status: published
estimated_time: 7 min
prerequisites: ["Basic knowledge of OAuth2/OIDC"]
---

# Dex IdP (Federated OIDC)

Dex is an **OIDC Identity Provider (IdP)** focused on cloud-native and self-hosted environments.
In Frikiteam, it can be used as a federation layer so multiple external identity backends expose a single OIDC interface to applications.

- Reference fork: [rasty94/dex](https://github.com/rasty94/dex)
- Image used in deployments: `ghcr.io/rasty94/dex`, public. The example below pins the `fork-v2.4.0` tag, which [fixes session refresh with Keystone 2026.2](https://github.com/rasty94/dex/releases/tag/fork-v2.4.0). If you don't use Keystone, the [official image](https://github.com/dexidp/dex/pkgs/container/dex) works just as well.

## Authentication architecture

```mermaid
flowchart LR
    U[User] --> APP[Application / RP]
    APP --> DEX[Dex IdP]
    DEX --> C1[Connector: Keystone]
    DEX --> C2[Connector: LDAP/OIDC/SAML]
    C1 --> IDP1[External provider]
    C2 --> IDP2[External provider]
    DEX --> TOK[ID Token / Access Token]
    TOK --> APP
```

## OIDC flow (Authorization Code)

```mermaid
sequenceDiagram
    participant U as User
    participant A as Application
    participant D as Dex
    participant P as External IdP

    U->>A: Access app
    A->>D: Redirect /auth
    D->>P: Authenticate through connector
    P->>D: Authenticated user
    D->>A: Code (redirect_uri)
    A->>D: Exchange code for tokens
    D->>A: ID Token + Access Token
    A->>U: Session established
```

## Quick Docker Compose example

```yaml
services:
  dex:
    image: ghcr.io/rasty94/dex:fork-v2.4.0
    command: ["dex", "serve", "/etc/dex/config.yaml"]
    ports:
      - "5556:5556"
      - "5557:5557"
    volumes:
      - ./config.yaml:/etc/dex/config.yaml:ro
      - dex-data:/var/dex # SQLite database (keys and sessions)

volumes:
  dex-data:
```

## Example `config.yaml`

```yaml
issuer: http://127.0.0.1:5556/dex

storage:
  type: sqlite3
  config:
    file: /var/dex/dex.db

web:
  http: 0.0.0.0:5556

staticClients:
  - id: grafana
    name: "Grafana"
    secret: "<client-secret>"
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
      keystonePassword: <keystone-password>
```

## References

- [Frikiteam Dex fork on GitHub](https://github.com/rasty94/dex)
- [Dex official documentation](https://dexidp.io/docs/)
- [Keycloak: Identity Management](keycloak.md)
- [Authentik — SSO, flows and forward auth](authentik.md)

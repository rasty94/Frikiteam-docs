---
title: "Un solo usuario para todo el laboratorio: Keycloak delante de Grafana"
description: "Montar Keycloak con PostgreSQL detrás de tu proxy, conectar la primera aplicación por OIDC y tener una copia antes de depender de él."
updated: 2026-12-26
---

Grafana tiene sus usuarios, Proxmox los suyos, Gitea otros tantos. Dar de alta a alguien son varios formularios, y darle de baja es acordarte de todos. La cuenta que se te olvida sigue funcionando meses.

Keycloak junta ese login en un sitio: las aplicaciones le preguntan a él quién eres. A cambio pasas a operar el servicio del que dependen los demás, así que aquí lo montamos con una sola aplicación y con copia de seguridad desde el primer día.

## Keycloak y su base de datos

`start-dev` sirve para curiosear cinco minutos. Para quedarte necesitas el modo `start`, una base de datos aparte y un proxy con TLS delante ([Traefik](../traefik/traefik_base.md) o [HAProxy](../haproxy/haproxy_base.md)).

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

Las dos contraseñas van en un `.env` junto al fichero, con permisos `600` y fuera de git. La 26.8.4 es la versión a finales de diciembre de 2026; fija la que sea actual cuando lo leas, nunca `latest`.

Casi todos los disgustos del primer día son del proxy. Keycloak construye las direcciones que devuelve a partir de lo que cree que es su URL pública. `KC_HOSTNAME` se la dice y `KC_PROXY_HEADERS` le permite fiarse de las cabeceras `X-Forwarded-*`. El proxy tiene que [sobrescribir esas cabeceras](https://www.keycloak.org/server/reverseproxy), no añadir a las que traiga el cliente, o cualquiera podrá falsear su IP.

Publica solo `/realms/`, `/resources/` y `/.well-known/`. La consola `/admin` y el realm `master` se quedan en tu red de gestión.

## Primero, tu cuenta

La cuenta `admin` que has puesto en el `.env` es [temporal](https://www.keycloak.org/server/bootstrap-admin-recovery) y solo se crea en el primer arranque. Entra con ella, crea en `master` tu usuario administrador con segundo factor y borra la otra.

Después crea un realm para lo tuyo, por ejemplo `frikiteam`. Ahí van tus usuarios. `master` es solo para administrar Keycloak.

## Conectar Grafana

En el realm nuevo, *Clients → Create client*, con OpenID Connect y el identificador `grafana`. Activa *Client authentication*, copia el secreto de la pestaña *Credentials* y en *Valid redirect URIs* pon la dirección exacta:

```text
https://grafana.ejemplo.com/login/generic_oauth
```

Sin asteriscos. Un comodín ahí permite que alguien se lleve el código de acceso a otra parte.

En Grafana son estas variables:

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

No quites la primera: Grafana la usa para construir la dirección de vuelta. Si Keycloak contesta `Invalid parameter: redirect_uri`, compara letra a letra la que aparece en la barra del navegador con la que declaraste.

Con esto ya entras. Los permisos son el paso siguiente: Keycloak no manda los grupos en el token salvo que añadas un mapper *Group Membership*, y la pantalla *Client scopes → Evaluate* te enseña qué recibirá la aplicación.

## Antes de conectar la segunda

Todo lo que importa está en PostgreSQL. Saca un volcado y comprueba que se restaura en otra base.

```bash
docker compose exec -T postgres pg_dump -U keycloak keycloak | gzip > keycloak-$(date +%F).sql.gz
```

La exportación de realms a JSON es útil para versionar la configuración, pero [no hace de copia](https://www.keycloak.org/server/importExport): deja fuera eventos, sesiones y tokens revocados.

El volcado es además tu marcha atrás al actualizar. Keycloak cambia el esquema al arrancar una versión nueva y [no sabe deshacerlo](https://www.keycloak.org/docs/latest/upgrading/index.html).

Por último, deja en cada aplicación una cuenta local de emergencia guardada en tu gestor de contraseñas. El día que Keycloak no arranque la vas a querer.

El conjunto está sin probar en esta versión: sale de la documentación de Keycloak y Grafana.

## Para seguir

La [página completa de Keycloak](https://docs.frikiteam.es/doc/identity/keycloak/) cubre mappers, federación con LDAP y una tabla de averías. Si te parece demasiado para tu casa, mira [Authentik](authentik.md).

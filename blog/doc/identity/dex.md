---
title: "Un solo login para tus herramientas con Dex, sin cambiar de directorio de usuarios"
description: "Cómo poner Dex delante de Keystone, LDAP u otro proveedor para que Grafana y compañía hablen OIDC, y cuándo te conviene más otra cosa."
updated: 2026-12-26
---

Ya tienes los usuarios en algún sitio: un LDAP, el Keystone de tu OpenStack, un proveedor externo. Y aun así Grafana tiene sus cuentas, la herramienta de al lado tiene las suyas, y dar de baja a alguien es ir puerta por puerta.

[Dex](https://dexidp.io/docs/) se pone en medio. Por un lado habla con tu directorio mediante un «connector». Por el otro ofrece OpenID Connect, que es lo que la mayoría de aplicaciones modernas saben consumir. Tu directorio no se mueve y las aplicaciones solo conocen a Dex.

No es un gestor de identidades. Si lo que quieres es crear usuarios, exigir segundo factor y tener un portal donde administrarlo todo, mira [Keycloak](keycloak.md) o [Authentik](authentik.md). Dex encaja cuando los usuarios ya existen y solo te falta traducirlos a OIDC.

## Levantarlo

Un contenedor, un fichero de configuración y un volumen:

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

La imagen es la de [mi fork de Dex](https://github.com/rasty94/dex). Con las políticas por defecto de Keystone 2026.2, la sesión se caía en cuanto caducaba el token de acceso, y [esa versión lo corrige](https://github.com/rasty94/dex/releases/tag/fork-v2.4.0). Si no usas Keystone, te sirve la [oficial](https://github.com/dexidp/dex/pkgs/container/dex).

El volumen importa: ahí va la base de datos SQLite con las claves de firma y las sesiones. Sin él, al recrear el contenedor todo el mundo tiene que volver a entrar.

El puerto solo escucha en local porque delante va tu proxy inverso con TLS. Las dos variables salen de un fichero `.env` que no subes a Git.

## El fichero de configuración

Este ejemplo autentica contra Keystone y da de alta a Grafana como cliente:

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

El `issuer` es la línea que más guerra da. Tiene que ser la URL exacta por la que llegan tanto el navegador del usuario como el servidor de la aplicación. Si pones `127.0.0.1` porque en tu equipo funciona, fallará en cuanto Grafana esté en otra máquina o en otro contenedor.

La cuenta `dex-service` merece un momento. El [connector de Keystone](https://dexidp.io/docs/connectors/keystone/) pide un usuario con rol de administrador, así que esa contraseña vale mucho más de lo que parece. Cuenta dedicada, contraseña propia y nunca en el repositorio.

Con otro origen cambia solo el bloque `connectors`. La [lista de connectors](https://dexidp.io/docs/connectors/) incluye LDAP, OIDC, SAML y GitHub, y cada uno aporta datos distintos, así que comprueba en su página si te da grupos.

## La parte de Grafana

```ini
[auth.generic_oauth]
enabled = true
client_id = grafana
scopes = openid profile email groups
auth_url = https://dex.example.com/dex/auth
token_url = https://dex.example.com/dex/token
api_url = https://dex.example.com/dex/userinfo
```

El secreto pásalo por la variable `GF_AUTH_GENERIC_OAUTH_CLIENT_SECRET`, y revisa que `root_url` sea la dirección pública de Grafana, porque de ahí sale la URL de retorno. Tiene que coincidir carácter a carácter con la de `redirectURIs`.

## Probar antes de repartirlo

Primero, que Dex responda desde donde está la aplicación:

```bash
curl https://dex.example.com/dex/.well-known/openid-configuration
```

Si devuelve un JSON con el `issuer` que esperas, intenta entrar con un usuario normal. Después mira qué ha recibido la aplicación: el correo y los grupos son lo que suele faltar, y de ellos dependen los permisos. Deja una cuenta local de administrador en Grafana hasta que todo esto funcione.

## Para seguir

La [página de Dex de la documentación](https://docs.frikiteam.es/doc/identity/dex/) tiene los diagramas del flujo OIDC y la lista de integración. Si al leer esto has echado en falta gestión de usuarios, [Authentik](authentik.md) es el siguiente artículo que te toca.

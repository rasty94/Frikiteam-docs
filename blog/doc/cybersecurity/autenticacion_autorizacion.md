---
title: "OIDC, SAML o LDAP: con qué dar un solo login a tus servicios"
description: "Qué hace cada protocolo, cuál elegir para cada aplicación y los fallos de configuración que convierten el login único en una puerta abierta."
updated: 2026-12-26
---

Tienes Grafana, un Git, un par de paneles de administración y un Kubernetes, y cada uno con sus usuarios y contraseñas. El día que alguien se va del equipo hay que acordarse de borrarlo en todos, y siempre queda uno.

La salida es que las aplicaciones dejen de guardar contraseñas y pregunten a un único sitio quién es quién. Para eso hay tres protocolos con los que te vas a cruzar, y no sirven para lo mismo.

## Cuál usar

**LDAP** es un directorio: un árbol con usuarios y grupos que las aplicaciones consultan. Para validar una contraseña, la aplicación la recibe y la prueba contra el directorio con una operación *bind*. Funciona y lo soporta software muy antiguo, pero la contraseña pasa por cada aplicación y no hay sesión compartida. Úsalo como almacén de usuarios, o con programas que no sepan hacer otra cosa.

**SAML** sí es login único. La aplicación te manda al proveedor de identidad, te autenticas allí y vuelve una aserción firmada en XML. Lo encontrarás en productos corporativos. Si es lo único que ofrece la aplicación, adelante.

**OpenID Connect (OIDC)** hace lo mismo con JSON y tokens, y es lo que elegiría para cualquier cosa nueva. Va montado sobre OAuth 2.0, que por sí solo sirve para autorizar (dar acceso limitado a un recurso) y no para saber quién eres. Esa capa de identidad es la que añade OIDC.

Un proveedor como Keycloak habla OIDC y SAML hacia las aplicaciones y puede leer los usuarios de un LDAP, así que no tienes que escoger uno para todo. Si ya tienes máquinas Linux que administrar, FreeIPA da el directorio con Kerberos y reglas de `sudo`.

## Levantar un Keycloak para probar

```bash
docker run -p 127.0.0.1:8080:8080 \
  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
  -e KC_BOOTSTRAP_ADMIN_PASSWORD='cambia-esto' \
  quay.io/keycloak/keycloak:latest start-dev
```

Las variables `KC_BOOTSTRAP_ADMIN_*` [sustituyen a las antiguas](https://www.keycloak.org/server/containers) `KEYCLOAK_ADMIN` que todavía circulan por muchos tutoriales. Publicarlo solo en `127.0.0.1` importa: `start-dev` va por HTTP y no está pensado para exponerse.

Después creas un *realm*, das de alta cada aplicación como cliente y añades usuarios, o conectas el directorio que ya tengas.

## Lo que se configura mal

El flujo que quieres es *authorization code*: la aplicación recibe un código de un solo uso y lo cambia por los tokens. Actívalo con PKCE. La [guía de seguridad de OAuth (RFC 9700)](https://www.rfc-editor.org/rfc/rfc9700.html) lo exige a los clientes que no pueden guardar un secreto y lo recomienda al resto; la misma guía prohíbe el flujo de contraseña y desaconseja el implícito. Registra además la URL de retorno exacta, sin comodines.

El otro sitio donde se rompe es al validar el token. Decodificar un JWT no es verificarlo. Hay que comprobar la firma con las claves públicas del proveedor, la caducidad, quién lo emitió y para quién:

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

El `audience` es el que más se olvida. Sin él, un token emitido para otra aplicación del mismo proveedor te vale. En Keycloak tendrás que añadir un *mapper* de audiencia para que `my-api` aparezca en el token.

Estar autenticado tampoco da permiso para todo. Los roles o grupos que vienen en el token dicen qué puede hacer cada uno, y esa comprobación la sigue haciendo tu aplicación. Reparte los mínimos.

Y como ahora todo cuelga de una sola cuenta, pon segundo factor en el proveedor, empezando por los administradores. Si cae, se caen los accesos, así que guarda un usuario local de emergencia en lo que no puedas permitirte perder.

Los ejemplos están contrastados con la documentación, sin probar en un laboratorio.

## Para seguir

Para montarlo de verdad, mira la guía de [Keycloak](../identity/keycloak.md) o la de [Authentik](../identity/authentik.md). Los ejemplos de LDAP, FreeIPA y OIDC en Kubernetes están en la [página de autenticación y autorización](https://docs.frikiteam.es/doc/cybersecurity/autenticacion_autorizacion/).

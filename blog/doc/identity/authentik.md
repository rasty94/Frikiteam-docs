---
title: "Ponle un login a la aplicación que no tiene ninguno, con Authentik y Traefik"
description: "Forward auth paso a paso: desplegar Authentik, proteger un panel interno con Traefik y no dejar una puerta trasera abierta."
updated: 2026-12-26
---

Tienes un panel interno que no pide contraseña. No la pide porque su autor dio por hecho que nadie iba a llegar hasta él, y hasta ahora ha colado. Puede que sea el visor de métricas, una interfaz de administración o esa herramienta pequeña que montaste un domingo.

No hace falta tocar la aplicación. Puedes poner delante un portero que pregunte quién eres antes de dejar pasar cada petición. Con [Authentik](https://docs.goauthentik.io/) y Traefik eso se llama *forward auth*, y de paso te quedas con un sitio único de usuarios para lo que sí soporte OIDC o SAML.

Si solo buscas lo segundo y ya tienes [Keycloak](keycloak.md), quédate con Keycloak. Authentik gana cuando hay aplicaciones como la de tu panel, porque el proxy de autenticación viene incluido.

## Levantarlo

Necesitas Docker Compose, un Traefik que ya sirva TLS y una máquina con 2 núcleos y 2 GB de RAM como mínimo. El proyecto publica su propio `compose.yml`, y es mejor usarlo que copiar uno de un blog:

```bash
curl -O https://docs.goauthentik.io/compose.yml
echo "PG_PASS=$(openssl rand -base64 36 | tr -d '\n')" >> .env
echo "AUTHENTIK_SECRET_KEY=$(openssl rand -base64 60 | tr -d '\n')" >> .env
echo "AUTHENTIK_WEB__BASE_URL=https://auth.example.com" >> .env
chmod 600 .env
docker compose up -d
```

La tercera variable es la URL pública de Authentik. Desde la versión 2026.11 [es obligatoria](https://docs.goauthentik.io/releases/2026.11/). Guarda el `.env` en tu gestor de contraseñas, porque sin esa clave secreta una restauración queda coja.

Al entrar por primera vez en el puerto 9000 te pide la contraseña del usuario `akadmin`. Hazlo en cuanto arranque: hasta entonces, la puede poner quien llegue antes.

## Decirle qué proteger

En la interfaz de administración creas dos cosas que van juntas. Un *provider* de tipo proxy, en modo forward auth para una sola aplicación, donde el host externo es la URL del panel, por ejemplo `https://panel.example.com`. Y una *application* que lo use, que es donde decides quién puede entrar. Enlázale un grupo; sin ninguna restricción pasa cualquier usuario que tengas.

El tercer paso se olvida mucho: añade esa aplicación al *outpost* integrado. El outpost es el componente que responde a Traefik, y no sabe nada de la aplicación hasta que se la asignas.

## Decírselo a Traefik

Este es el fichero dinámico, con el panel en `panel:8080`, dentro de una red que comparten Traefik, Authentik y la aplicación:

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

El segundo router es el que casi todo el mundo olvida. El regreso del login pasa por `/outpost.goauthentik.io/` en el dominio del panel, y sin esa ruta te autenticas bien y acabas en un bucle de redirecciones. El formato sigue la [configuración oficial para Traefik](https://docs.goauthentik.io/add-secure-apps/providers/proxy/server_traefik/), sin ejecutarlo aquí.

Abre el panel en una ventana privada. Tiene que mandarte al login y devolverte al panel. Después prueba con un usuario que no esté en el grupo y comprueba que se queda fuera.

## La puerta de atrás

Si el panel sigue publicando su puerto en la red, todo esto es decorado. Quien entre directamente se salta el login, y además puede inventarse la cabecera `X-authentik-username` que tu aplicación quizá se crea. Quita el `ports:` del panel y deja que solo Traefik llegue hasta él.

## Antes de fiarte

Con un portero delante de tus servicios, quedarte fuera duele. Crea una segunda cuenta de administrador y pruébala. Si vas a modificar los flujos de login, clona el que viene por defecto y trabaja sobre la copia.

Activa también un segundo factor, con un matiz que despista: la etapa que lo valida, por defecto, [deja pasar a quien no tiene ninguno configurado](https://docs.goauthentik.io/add-secure-apps/flows-stages/stages/authenticator_validate/). Para obligar, cambia esa acción a *Configure*, y así cada usuario lo registra la siguiente vez que entre.

Y copia tres cosas juntas: el volcado de PostgreSQL, la clave secreta y el directorio `data`.

## Para seguir

La [página completa de Authentik](https://docs.frikiteam.es/doc/identity/authentik/) explica el modelo de flows, stages y policies, OIDC con Grafana y el backup. Si dudas del proveedor, [Keycloak](keycloak.md) o [Dex](dex.md).

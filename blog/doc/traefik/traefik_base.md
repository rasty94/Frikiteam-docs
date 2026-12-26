---
title: "Traefik: publica un contenedor con HTTPS sin tocar el proxy"
description: "Un Traefik con Let's Encrypt delante de Docker: cada servicio nuevo se anuncia con unas etiquetas y el certificado llega solo."
updated: 2026-12-26
---

Tienes varios servicios en Docker, cada uno en su puerto. Por cada uno nuevo editas la configuración del proxy, la recargas y te acuerdas, o no, del certificado.

Traefik le da la vuelta: el contenedor dice con qué nombre quiere que lo publiquen y el proxy se reconfigura solo. Vamos a dejarlo montado para un dominio público, con HTTPS de Let's Encrypt.

## El proxy

Necesitas Docker, un nombre DNS que apunte a la máquina y los puertos 80 y 443 accesibles desde Internet. Primero, una red que compartirán el proxy y lo que publiques:

```bash
docker network create proxy
```

Y su `docker-compose.yml`:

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
      - "--certificatesresolvers.le.acme.email=tu-email@example.com"
      - "--certificatesresolvers.le.acme.storage=/letsencrypt/acme.json"
      - "--certificatesresolvers.le.acme.httpchallenge.entrypoint=web"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - ./letsencrypt:/letsencrypt

networks:
  proxy:
    external: true
```

La línea de `exposedbydefault=false` es la que yo no quitaría nunca: sin ella, cualquier contenedor que levantes, incluida una base de datos, queda publicado.

Fija la versión de la imagen. Y si copias un ejemplo antiguo, ojo: las [anteriores a la 3.6.1](https://github.com/traefik/traefik/releases/tag/v3.6.1) no hablan con Docker Engine 29 y el log se llena de `client version 1.24 is too old`.

## El servicio

En el compose de la aplicación no hay `ports:`. Solo la red y las etiquetas:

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

Levanta los dos con `docker compose up -d` y entra en `https://whoami.example.com`. Si tu contenedor expone varios puertos, dile cuál con `traefik.http.services.whoami.loadbalancer.server.port=8080`.

## El certificado

Traefik lo pide la primera vez y lo renueva él. Lo guarda, con las claves privadas, en `acme.json`: consérvalo y mételo en tus copias.

Mientras pruebas, usa el entorno de ensayo de Let's Encrypt, porque [los intentos fallidos tienen límite](https://letsencrypt.org/docs/rate-limits/). Añade `--certificatesresolvers.le.acme.caserver=https://acme-staging-v02.api.letsencrypt.org/directory`. El navegador se quejará, que es lo esperado. Cuando funcione, quita la línea y borra `acme.json` para que pida uno de verdad.

Si el puerto 80 no es accesible o quieres un comodín, necesitas el desafío DNS-01 con la API de tu proveedor. En [qué certificado pedir](../networking/certificados_tls.md) está la diferencia.

## Lo que conviene saber antes de dejarlo puesto

Montar el socket de Docker en un contenedor es darle, en la práctica, control sobre el host. El `:ro` no lo impide, porque protege el fichero y no la API. Si ese riesgo no te encaja, pon delante un proxy de socket que limite las llamadas, o configura Traefik por ficheros.

El panel web enseña toda tu topología. En este montaje no está publicado, y así lo dejaría salvo que lo pongas tras autenticación y solo para tu LAN o VPN. Nunca con `--api.insecure=true` en un servidor.

Cuando algo no salga, `docker logs` del contenedor de Traefik suele decirlo. Un 404 es que ningún router coincide con ese nombre; un 502, que llega al contenedor por el puerto equivocado; el certificado autofirmado, que Let's Encrypt ha fallado.

¿Y si ya tienes Nginx o HAProxy? Si tus servicios cambian poco, quédate donde estás. Traefik compensa cuando aparecen y desaparecen contenedores.

El compose sigue la documentación oficial de Traefik; no se ha levantado en una máquina para este artículo.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

Middlewares, panel seguro, métricas y la tabla de averías están en la [página completa de la documentación](https://docs.frikiteam.es/doc/traefik/traefik_base/). Si usas el socket, lee antes [seguridad en Docker](../docker/docker_security.md).

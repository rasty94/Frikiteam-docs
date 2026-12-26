---
title: "HAProxy, NGINX o Traefik: mira de dónde salen tus servidores"
description: "Los tres reparten tráfico. Se elige por cómo se enteran de que hay un backend nuevo y de que otro ha dejado de funcionar."
updated: 2026-12-26
---

Tienes que poner algo delante de tu aplicación para repartir las peticiones y servir el HTTPS, y los tres nombres de siempre sirven. Buscas una comparativa, encuentras tablas con estrellas y cifras de peticiones por segundo, y sigues igual, porque esas cifras no son de tu aplicación.

La pregunta que sí separa a los tres es otra: cómo cambia la lista de servidores que hay detrás, y quién se da cuenta de que uno ha fallado.

## Son pocos y los conoces: HAProxy

Si tus backends son máquinas con su IP, que cambian cuando tú las cambias, una lista escrita a mano es lo más claro. HAProxy se dedica a balancear, sirve igual para HTTP que para TCP puro (una base de datos, un LDAP) y comprueba activamente cada servidor:

```haproxy
backend app
  balance roundrobin
  option httpchk GET /health
  http-check expect status 200
  server web1 10.0.1.10:80 check
  server web2 10.0.1.11:80 check
```

Cada pocos segundos pide `/health` y retira al que no contesta 200, haya usuarios o no.

## Ya tienes NGINX sirviendo la web: quédate

Si NGINX ya está delante sirviendo ficheros, cacheando o haciendo de proxy, añadir un grupo de servidores son cuatro líneas y no sumas otra pieza que mantener:

```nginx
upstream app {
    server 10.0.1.10:80 max_fails=3 fail_timeout=30s;
    server 10.0.1.11:80 max_fails=3 fail_timeout=30s;
}

server {
    listen 80;
    location / {
        proxy_pass http://app;
        proxy_set_header Host $host;
    }
}
```

La diferencia que conviene saber antes: en la versión libre el chequeo es pasivo. NGINX aprende que un servidor falla cuando le falla a una petición real. Los [chequeos activos](https://nginx.org/en/docs/http/ngx_http_upstream_hc_module.html) son de la versión comercial, NGINX Plus. Para muchas webs el pasivo basta, porque la petición se reintenta en otro servidor. Si necesitas detectar el fallo sin que lo pague nadie, ahí gana HAProxy.

En cambio, la persistencia por cookie, que durante años fue motivo para irse, [ya está en la versión libre](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#sticky) desde la 1.29.6.

## Los contenedores van y vienen: Traefik

Cuando cada despliegue crea contenedores con direcciones nuevas, mantener la lista a mano deja de tener sentido. Traefik le pregunta a Docker o a Kubernetes qué hay y se configura solo a partir de etiquetas:

```yaml
services:
  webapp:
    image: nginx:alpine
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.webapp.rule=Host(`app.example.com`)"
      - "traefik.http.services.webapp.loadbalancer.server.port=80"
      - "traefik.http.services.webapp.loadbalancer.healthcheck.path=/"
```

Además pide y renueva certificados de Let's Encrypt por su cuenta. El precio es que la configuración queda repartida entre las etiquetas de cada servicio, y que para descubrirlos necesita acceso al socket de Docker. Montarlo como solo lectura no limita lo que se puede pedir a través de él, así que trátalo como acceso de administrador a la máquina.

Con contenedores que declaras en un fichero y casi no cambian, esa automatización aporta menos de lo que parece.

## Lo que yo haría

Máquinas fijas, o cualquier cosa que no sea HTTP, HAProxy. Una web que ya sale por NGINX, NGINX. Docker con servicios que aparecen y desaparecen, Traefik. No son excluyentes: es habitual un par de HAProxy en la entrada y Traefik dentro de cada plataforma, aunque son dos cosas que operar y no lo montaría sin un motivo.

El rendimiento, si de verdad te preocupa, se mide con tu aplicación, tu TLS y tu hardware. Los tres suelen ir sobrados mucho antes que el backend que tienen detrás.

Los fragmentos salen de la documentación y no se han probado en una máquina. Valida cada uno con la herramienta correspondiente antes de recargar nada.

## Para seguir

Para montar el primero, [HAProxy delante de dos servidores](../haproxy/haproxy_base.md). Para el último, [Traefik con HTTPS](../traefik/traefik_base.md). La tabla comparativa y las configuraciones largas siguen en la [página de la documentación](https://docs.frikiteam.es/doc/networking/load_balancer_comparison/).

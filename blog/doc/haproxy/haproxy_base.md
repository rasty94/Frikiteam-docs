---
title: "HAProxy delante de dos servidores: HTTPS y reparto sin mandar a nadie al caído"
description: "Un frontend, un backend con health check y el certificado en el formato que HAProxy espera. Lo justo para que perder un servidor no sea perder el servicio."
updated: 2026-12-26
---

Tu aplicación corre en un servidor y el día que se para, se para todo. Arrancas una segunda copia en otra máquina y aparece la pregunta siguiente: a cuál de las dos apunta el dominio, y qué pasa cuando una deja de contestar.

Eso es lo que resuelve HAProxy puesto delante. Recibe el HTTPS, reparte las peticiones entre las dos copias y deja de enviar a la que falla. Vamos a montar justo eso, con dos servidores en `10.0.0.11` y `10.0.0.12` escuchando en el puerto 8080.

## Instalar y decir a quién repartir

```bash
# Debian y Ubuntu
sudo apt install haproxy

# RHEL y Rocky
sudo dnf install haproxy
```

El paquete ya trae un `/etc/haproxy/haproxy.cfg` con sus secciones `global` y `defaults`. Déjalas, quita los `frontend` y `backend` de ejemplo si los hay, y añade al final:

```cfg
frontend web
  bind *:80
  default_backend app

backend app
  balance roundrobin
  option httpchk GET /healthz
  http-check expect status 200
  server app1 10.0.0.11:8080 check inter 3s fall 3 rise 2
  server app2 10.0.0.12:8080 check inter 3s fall 3 rise 2
```

La parte que merece atención son las dos líneas de `httpchk`. Con un `check` a secas, HAProxy solo mira que el puerto acepte conexiones, y una aplicación que devuelve error en todas las páginas las sigue aceptando. Así que se le pide una URL y se exige un 200. Si tu aplicación no tiene `/healthz`, usa una ruta ligera que solo responda bien cuando de verdad está sana.

Con `inter 3s fall 3`, un servidor sale del reparto tras tres fallos seguidos, unos nueve segundos. Vuelve cuando acierta dos veces.

Antes de aplicar, valida. Y aplica con `reload`, que deja terminar las conexiones abiertas:

```bash
sudo systemctl enable --now haproxy
sudo haproxy -c -f /etc/haproxy/haproxy.cfg && sudo systemctl reload haproxy
```

## Poner el HTTPS

HAProxy quiere la cadena de certificados y la clave privada juntas en un solo fichero. Si tienes un certificado de Let's Encrypt, se unen así:

```bash
sudo mkdir -p /etc/haproxy/certs
sudo sh -c 'umask 077; cat /etc/letsencrypt/live/tu-dominio/fullchain.pem \
  /etc/letsencrypt/live/tu-dominio/privkey.pem > /etc/haproxy/certs/tu-dominio.pem'
```

El `umask 077` evita que la clave quede legible para cualquiera. Ten presente que es una copia: cuando el certificado se renueve, hay que volver a generarla y recargar HAProxy, o seguirás sirviendo el viejo hasta que caduque. Engánchalo al proceso de renovación desde el primer día.

Ahora el `frontend` queda así:

```cfg
frontend web
  bind *:80
  bind *:443 ssl crt /etc/haproxy/certs/tu-dominio.pem alpn h2,http/1.1
  http-request redirect scheme https code 301 unless { ssl_fc }
  http-request set-header X-Forwarded-Proto https if { ssl_fc }
  option forwardfor
  default_backend app
```

El tráfico llega cifrado hasta HAProxy y de ahí a tus servidores va en HTTP. Las dos cabeceras le cuentan a la aplicación lo que ya no ve: que el usuario entró por HTTPS y desde qué IP. Si la red entre el balanceador y los servidores no es de confianza, habrá que cifrar también ese tramo.

## Comprobar que hace lo que crees

Para la aplicación en uno de los dos servidores y sigue pidiendo la web. Pasados unos segundos, todo debería responder desde el otro. Lo que ha decidido HAProxy se ve en sus logs:

```bash
journalctl -u haproxy -f
```

Si devuelve 503, es que ningún servidor está pasando el chequeo. Prueba `curl -i http://10.0.0.11:8080/healthz` desde el propio balanceador antes de tocar la configuración. En RHEL y Rocky, mira además si SELinux está bloqueando la conexión.

Queda una cosa que este montaje no arregla: el HAProxy es ahora la única puerta. Si cae esa máquina, da igual cuántas copias haya detrás. Para eso está el par con keepalived, que merece su propio rato.

Y si la aplicación guarda la sesión en memoria, los usuarios la perderán al saltar de un servidor a otro. Lo limpio es sacar la sesión fuera, a una base de datos o a Redis.

Ensaya la configuración antes de ponerla delante de nada que importe.

## Para seguir

Cuando esto funcione, lee [qué hacer cuando un servidor está roto pero parece sano](haproxy_advanced.md). Si sirves varios dominios por HTTPS, tienes [varios certificados en el mismo frontend](haproxy_multicertificado.md). Las ACL, la persistencia y los logs están en la [página de HAProxy de la documentación](https://docs.frikiteam.es/doc/haproxy/haproxy_base/).

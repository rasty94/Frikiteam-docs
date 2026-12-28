---
title: "HAProxy con varios certificados en el mismo frontend"
description: "Cómo servir dominios de varios clientes en el mismo frontend de HAProxy, cada uno con su certificado, y qué pasa cuando llega un nombre que no conoce."
updated: 2026-12-28
---

Necesitaba montar un servicio S3 detrás de un HAProxy en modo marca blanca: cada cliente entra por su propio dominio y aporta su certificado. Yo estaba acostumbrado a una configuración como esta:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs/certificate.pem
    mode http
    default_backend s3_nodes
```

Carga un certificado y ya está. Un wildcard cubre `*.dominio.es`, pero no los dominios de los demás clientes.

## Una carpeta en vez de un fichero

`crt` también admite un directorio:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs
    mode http
    default_backend s3_nodes
```

HAProxy carga todos los certificados que encuentra y elige uno en cada conexión según el nombre que pide el navegador, que viaja en el saludo TLS (SNI). Añadir un cliente es dejar otro fichero en la carpeta y recargar.

Cada `.pem` lleva el certificado, los intermedios y la clave privada, uno detrás de otro. Con los ficheros de Let's Encrypt sería así:

```bash
cat fullchain.pem privkey.pem > /etc/haproxy/certs/frikiteam_es.pem
chmod 600 /etc/haproxy/certs/frikiteam_es.pem
haproxy -c -f /etc/haproxy/haproxy.cfg && systemctl reload haproxy
```

Hay que repetirlo en cada renovación. Si se te olvida, HAProxy seguirá sirviendo el certificado antiguo hasta que caduque.

## Lo que sale cuando ningún nombre encaja

Lo he probado con HAProxy 2.4 y 3.4 y dos certificados en la carpeta, `*.ejemplo.org` y `*.frikiteam.es`:

| Nombre pedido | Certificado que llega |
|---|---|
| `s3.frikiteam.es` | `*.frikiteam.es` |
| `media.ejemplo.org` | `*.ejemplo.org` |
| `a.b.frikiteam.es` | `*.ejemplo.org` |
| `otro.net` | `*.ejemplo.org` |

Las dos últimas filas son las que dan sorpresas. Si no encuentra pareja, HAProxy entrega el primero que cargó, y [los carga por orden alfabético](https://docs.haproxy.org/3.4/configuration.html). El visitante ve un aviso del navegador con el dominio de otro cliente, que en marca blanca es justo lo que no quieres enseñar.

Para que corte la conexión en vez de improvisar, añade `strict-sni`:

```haproxy
    bind *:443 ssl crt /etc/haproxy/certs strict-sni
```

Con eso, las dos últimas conexiones de la tabla se rechazan. También se quedan fuera los clientes tan antiguos que no envían el nombre. Hoy son muy pocos, pero si tienes alguno, compruébalo antes.

## Un wildcard solo cubre un nivel

La tercera fila tiene otra lectura: `*.frikiteam.es` no sirve para `a.b.frikiteam.es`. En S3 se tropieza pronto con esto, porque muchos clientes ponen el nombre del bucket delante del dominio. Si el servicio está en `s3.dominio.es`, los buckets llegan como `fotos.s3.dominio.es`, y el certificado tiene que incluir `*.s3.dominio.es`.

## Nada más en esa carpeta

HAProxy intenta cargar todo lo que haya en ella, salvo los ficheros ocultos y unas pocas extensiones reservadas, como `.key` u `.ocsp`. Dejé un `notas.txt` para ver qué pasaba y la configuración dejó de ser válida: `unable to load certificate from file`. Un servidor que lleva meses en marcha puede no levantarse tras un reinicio por una copia de seguridad guardada en mal sitio, así que valida con `haproxy -c` después de tocarla.

## Y si con la carpeta no funciona

A mí no me fue a la primera. Tenía HAProxy 2.0.33, la última versión disponible para Ubuntu 20.04. Su documentación ya admite un directorio en `crt` y no daba ningún error al cargar, pero no funcionaba bien, y no llegué a encontrar la causa.

Lo resolví pasando a Ubuntu 22.04, que trae HAProxy 2.4, con la [guía oficial de actualización](https://ubuntu.com/server/docs/how-to/software/upgrade-your-release/). Podría haber instalado una versión más nueva desde un repositorio externo, pero la 20.04 ya había llegado al [final de su soporte estándar](https://ubuntu.com/about/release-cycle) y preferí ponerlo todo al día.

Para ver qué certificado recibe cada dominio sin abrir el navegador:

```bash
openssl s_client -connect IP_DEL_HAPROXY:443 -servername s3.frikiteam.es </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -enddate
```

## Para seguir

Si todavía no tienes los certificados, empieza por [certificados TLS](../networking/certificados_tls.md). Para repartir el tráfico entre varios servidores, [HAProxy delante de dos servidores](haproxy_base.md). Y la versión corta de este caso está en la [documentación](https://docs.frikiteam.es/doc/haproxy/haproxy_multicertificado/).

---
title: "HAProxy con varios certificados en el mismo frontend"
description: "Un único certificado en HAProxy no cubre varios wildcards. Cómo servir múltiples dominios y subdominios con certificados distintos en el mismo frontend."
tags: ['networking', 'encryption', 'linux']
updated: 2026-12-28
difficulty: beginner
estimated_time: 3 min
category: Redes
status: published
last_reviewed: 2026-12-26
prerequisites: ["Ninguno"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# HAProxy con varios certificados en el mismo frontend

Como cada día, acabas aprendiendo cosas nuevas que te acaban sirviendo para atacar un problema.

## ¿Cuál ha sido mi aventura y el problema?

Necesitaba montar un servicio S3 detrás de un HAProxy para el balanceo, necesitaba poder tener múltiples dominios (y subdominios) y estoy acostumbrado a trabajar con un formato similar a este:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs/certificate.pem
    mode http
    default_backend s3_nodes
```

¿Qué problema tiene este tipo de configuración? Tal como está, solo carga un certificado y, por ejemplo, los certificados wildcard solo validan `*.dominio.es`, no múltiples wildcards distintos. En el caso que me planteaba necesitaba dar servicio a múltiples dominios y subdominios de clientes en modo marca blanca, donde cada cliente aporta su propio dominio y su certificado.

## ¿Cuál ha sido la solución?

Es posible indicar un directorio con certificados y el propio HAProxy se encarga de seleccionar el necesario para cada dominio mediante SNI según llegan las peticiones:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs
    mode http
    default_backend s3_nodes
```

> En `/etc/haproxy/certs` tendremos varios certificados: por ejemplo, `frikiteam_es.pem` para todo el dominio frikiteam.es, un segundo `dominioejemplo_es.pem` y así tantos como necesites.

Eso sí, me encontré con otro problema: el HAProxy que tenía instalado era la última versión disponible para Ubuntu 20.04, la 2.0.33. La documentación de la 2.0 ya admite un directorio en `crt`, pero en mi caso, aunque no mostraba ningún error al cargar la configuración, no funcionaba bien. No llegué a encontrar la causa.

¿Cómo lo he solucionado? Muy sencillo, pasar de Ubuntu 20.04 a Ubuntu 22.04 siguiendo la [guía oficial de actualización de Ubuntu Server](https://ubuntu.com/server/docs/how-to/software/upgrade-your-release/). Inicialmente, salvo configuraciones muy específicas, la versión de Ubuntu 22.04 (HAProxy 2.4) es completamente compatible con la original de Ubuntu 20.04.

Hay alternativas, claro, como subir la versión de HAProxy con repositorios externos, pero ya que Ubuntu 20.04 llegó al final de su soporte estándar (ver el [ciclo de soporte de versiones de Ubuntu](https://ubuntu.com/about/release-cycle)) he preferido actualizar y ponerlo al día en todos los sentidos.

Espero que esto os pueda servir para vuestros proyectos frikis y hayáis aprendido algo nuevo como me ha pasado a mí hoy.

Más casos en la guía completa de [HAProxy](haproxy_base.md).

## Si ningún certificado encaja

Comprobado con HAProxy 2.4 y 3.4: si el nombre pedido no coincide con ningún certificado, se entrega el primero que se cargó, y el directorio se carga por orden alfabético. Con `strict-sni` al final de la línea `bind`, la conexión se rechaza. En el directorio solo puede haber certificados: cualquier otro fichero, salvo los ocultos y las extensiones reservadas (`.key`, `.ocsp`…), hace que la configuración no sea válida.

## Referencias

- [HAProxy 2.0, `crt` en `bind`](https://docs.haproxy.org/2.0/configuration.html#5.1-crt): qué hace cuando recibe un directorio
- [Ciclo de soporte de Ubuntu](https://ubuntu.com/about/release-cycle)

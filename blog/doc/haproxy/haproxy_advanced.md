---
title: "Tu backend está roto y HAProxy le sigue mandando gente"
description: "Por qué un check TCP no basta, cómo sacar un servidor por lo que de verdad responde y qué mirar en el log cuando los usuarios ven un 503."
updated: 2026-12-26
---

El balanceador lleva meses funcionando: dos servidores, `check`, reparto por turnos. Un día uno de los dos empieza a devolver 500 en todo y la mitad de tus usuarios se lo come durante horas. HAProxy no se ha enterado de nada.

No es un fallo del balanceador. `server app1 10.0.0.11:8080 check` solo abre una conexión TCP y la cierra, o sea, pregunta si hay algo escuchando. Un servidor con el pool de conexiones agotado, o con la aplicación mal desplegada, sigue escuchando.

## Pregunta por HTTP

```haproxy
backend app
  option httpchk GET /healthz
  http-check expect status 200
  server app1 10.0.0.11:8080 check inter 3s fall 3 rise 2
  server app2 10.0.0.12:8080 check inter 3s fall 3 rise 2
```

Ahora un servidor tiene que contestar un 200 para quedarse. `fall 3` evita expulsarlo por un tropiezo y `rise 2` evita que entre y salga sin parar.

La calidad de esto depende de lo que haga `/healthz`. Si devuelve 200 siempre, has vuelto al check TCP dando un rodeo. Tiene que probar lo que ese servidor necesita para atender. Con una precaución: si comprueba una base de datos que comparten todos y la base de datos tose, fallan todos a la vez y te quedas sin ningún servidor. Yo dejaría en el chequeo lo que es propio de cada nodo, y lo compartido lo vigilaría con el monitor.

Si necesitas mandar cabeceras en el sondeo, por ejemplo `Host`, usa `http-check send`. La sintaxis de estas líneas ha cambiado entre versiones, así que mira la [documentación](https://docs.haproxy.org/) de la tuya (`haproxy -v`) antes de copiar ejemplos.

## Y vigila también el tráfico real

Entre sondeo y sondeo pasan segundos, y en esos segundos siguen entrando usuarios. HAProxy puede además fijarse en las respuestas que ya está viendo:

```haproxy
backend app
  option httpchk GET /healthz
  http-check expect status 200
  server app1 10.0.0.11:8080 check inter 3s fall 3 rise 2 observe layer7 error-limit 10 on-error mark-down
  server app2 10.0.0.12:8080 check inter 3s fall 3 rise 2 observe layer7 error-limit 10 on-error mark-down
```

Con `observe layer7`, diez errores seguidos en peticiones reales sacan al servidor sin esperar al siguiente sondeo. El `check` sigue siendo el que decide cuándo vuelve.

## Sacarlo tú antes de desplegar

Para actualizar un servidor no esperes a que el chequeo lo descubra caído. Vacíalo primero:

```bash
echo "set server app/app1 state drain" | sudo socat stdio /run/haproxy/admin.sock
# despliega, comprueba y vuelve a meterlo
echo "set server app/app1 state ready" | sudo socat stdio /run/haproxy/admin.sock
```

En `drain` deja de recibir reparto nuevo, pero termina lo que tiene y sigue atendiendo a quien vuelve con persistencia. Los comandos necesitan `socat` instalado y un `stats socket` con `level admin` en la sección `global`.

## Cuando aun así hay errores, lee el estado del log

Con `option httplog` cada petición deja una línea, y el campo que más cuenta es el estado de terminación, cuatro caracteres que dicen quién cortó y en qué fase. Los dos primeros bastan para orientarse:

| Estado | Qué ha pasado |
|---|---|
| `SC` | No se pudo conectar con el servidor: rechazo o red |
| `sH` | El servidor no mandó las cabeceras antes de `timeout server` |
| `SD` | El servidor cortó a mitad de la respuesta |
| `sQ` | La petición caducó esperando en cola |

El navegador muestra casi lo mismo en todos, pero el arreglo no se parece. `sH` es tu aplicación tardando demasiado y `SD` es tu aplicación muriéndose mientras contesta. Y si en lugar de servidor aparece `NOSRV`, no quedaba ninguno sano: vuelve al chequeo y pruébalo con `curl` desde el balanceador.

`sQ` solo aparece si has puesto `maxconn` por servidor. Antes de subirlo, mide cuánta concurrencia aguanta de verdad el backend, porque encolar en HAProxy se ve y se puede medir, y ahogar el servidor no.

Todo lo anterior está contrastado con la documentación y sin probar en un balanceador real. Valida con `haproxy -c -f /etc/haproxy/haproxy.cfg` antes de cada recarga.

## Para seguir

Si todavía no tienes el montaje básico, empieza por [HAProxy delante de dos servidores](haproxy_base.md). Persistencia, TLS, rate limiting, recargas y el par con keepalived están en la [página avanzada de la documentación](https://docs.frikiteam.es/doc/haproxy/haproxy_advanced/).

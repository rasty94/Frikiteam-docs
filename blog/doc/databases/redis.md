---
title: "Redis en tu servidor: que no pierda datos, no se coma la RAM ni quede abierto"
description: "Volumen, persistencia, límite de memoria, contraseña y puerto: lo que hay que decidir antes de dejar un Redis funcionando."
updated: 2026-12-26
---

Un `docker run redis` y la aplicación vuela. Semanas después reinicias el contenedor y las sesiones de todos tus usuarios han desaparecido. O el proceso muere una noche porque se ha quedado sin memoria. O descubres que el puerto 6379 responde a cualquiera.

Las tres cosas se evitan con un puñado de líneas. La cuestión es saber qué le estás pidiendo a Redis, porque de eso depende casi todo lo demás.

## Caché o datos

Si solo guarda resultados que puedes volver a calcular, puedes permitirte perderlos todos. Si guarda sesiones o una cola de tareas, ya no. Decídelo ahora, porque cambia dos ajustes.

El primero es la persistencia. Redis vive en memoria y puede volcar a disco de dos maneras: RDB hace una foto cada cierto tiempo, y AOF apunta cada escritura y, en su modo habitual, pierde como mucho el último segundo. Para datos que importan, activa AOF. Para una caché puedes apagar las dos cosas y arrancar vacío.

El segundo es qué hacer cuando se llena. Con `allkeys-lru`, Redis tira lo que lleva más tiempo sin usarse, que es lo que quieres en una caché. Con `noeviction` rechaza las escrituras nuevas y te da un error, que es mucho mejor que perder un trabajo de la cola sin enterarte.

## El compose

Este está pensado para sesiones o colas:

```yaml
services:
  redis:
    image: redis:8.2-alpine
    restart: unless-stopped
    command:
      - redis-server
      - --appendonly
      - "yes"
      - --maxmemory
      - 512mb
      - --maxmemory-policy
      - noeviction
      - --requirepass
      - ${REDIS_PASSWORD:?falta REDIS_PASSWORD}
    environment:
      REDISCLI_AUTH: ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD-SHELL", "redis-cli ping | grep PONG"]
      interval: 10s

volumes:
  redis_data:
```

La contraseña va en un `.env` junto al fichero, con permisos `600`. `REDISCLI_AUTH` hace que `redis-cli` la use sin escribirla en cada comando, donde quedaría en el historial.

El `maxmemory` tiene que quedar holgadamente por debajo de la RAM que hay. Para hacer copias en segundo plano Redis duplica parte de la memoria, y si no queda sitio, el kernel lo mata. En el host conviene además `vm.overcommit_memory=1`.

Fíjate en lo que falta: no hay `ports`. Si tu aplicación está en el mismo compose, llega a Redis por el nombre `redis` y no hace falta publicar nada. Si vive en otra máquina, publica solo en la IP privada, como `"10.0.0.5:6379:6379"`. Ojo, porque un puerto publicado por Docker [se salta las reglas habituales del firewall del host](https://docs.docker.com/engine/network/packet-filtering-firewalls/). Y el tráfico va sin cifrar: entre redes que no controlas, mete TLS o una VPN.

## Un usuario por aplicación

La contraseña única es la llave de todo, incluido borrar la base entera. Con las ACL puedes dar a cada aplicación solo lo suyo:

```bash
docker compose exec redis redis-cli \
  ACL SETUSER app on '>otra-clave-larga' '~app:*' +@read +@write +@connection -@dangerous
```

Ese usuario lee y escribe las claves que empiezan por `app:` y no puede ejecutar `FLUSHALL`, `CONFIG` ni `KEYS`. Creado así, desaparece al reiniciar; para que se quede hay que declararlo en el fichero de configuración o en un [`aclfile`](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/).

## Persistir no es una copia

AOF te protege de un reinicio. No te protege de un borrado ni de un disco roto. Para eso, pide una foto y sácala de la máquina:

```bash
docker compose exec redis redis-cli BGSAVE
docker compose exec redis redis-cli LASTSAVE
docker compose cp redis:/data/dump.rdb ./redis-$(date +%F).rdb
```

`BGSAVE` trabaja en segundo plano, así que espera a que cambie el número de `LASTSAVE` antes de copiar.

Restaurar tiene una trampa. Con AOF activado, Redis carga el AOF e ignora el `dump.rdb` que acabas de colocar, y puede que arranques con una base vacía. Para restaurar, pon `"no"` en el `appendonly` del compose, arranca, comprueba que están los datos y actívalo con `CONFIG SET appendonly yes`. Después devuelve el fichero a `"yes"`.

## Si te preocupa la licencia

Redis ha cambiado de licencia más de una vez y desde la versión 8 [ofrece AGPLv3 entre sus opciones](https://redis.io/legal/licenses/). Si quieres una licencia BSD, la alternativa es Valkey, que habla el mismo protocolo. Elige antes de tener datos: Valkey [no puede leer los ficheros de Redis 7.4 o posterior](https://valkey.io/topics/migration/), así que cambiar más tarde obliga a migrar los datos de otra forma.

El compose está contrastado con la documentación y sin levantar; antes de confiarle nada, reinícialo y mira que tus claves siguen ahí.

## Para seguir

La [página completa de Redis](https://docs.frikiteam.es/doc/databases/redis/) tiene los comandos de diagnóstico, las políticas de expulsión y la versión con Quadlet. Para cifrar y sacar las copias de casa, [backup seguro](../cybersecurity/backup_seguro.md).

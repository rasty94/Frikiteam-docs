---
title: "PostgreSQL en alta disponibilidad: qué pasa cuando muere el primario"
description: "Patroni, etcd y HAProxy explicados por lo que tienen que hacer al caer un nodo, y las pruebas que dicen si tu clúster de verdad conmuta."
updated: 2026-12-31
---

Tienes un PostgreSQL con su réplica y te sientes cubierto. Una noche el primario deja de responder. La réplica tiene los datos, pero sigue siendo de solo lectura, la aplicación sigue apuntando a la IP del nodo muerto y alguien tiene que decidir a las cuatro de la mañana si de verdad está muerto.

Tener una réplica es tener una copia. Alta disponibilidad es que tres cosas pasen solas: se elige un nuevo primario, los clientes se enteran y el nodo viejo no vuelve escribiendo por su cuenta. La tercera es la que causa los desastres. He vivido conmutaciones reales: funcionaron, aunque alguna dio problemas.

## Quién decide

[Patroni](https://patroni.readthedocs.io/) se ejecuta junto a cada PostgreSQL y no decide por sí mismo quién manda. Usa un almacén con consenso, normalmente etcd, como árbitro. El primario mantiene allí una clave que caduca; mientras la renueva, es el líder. Si deja de hacerlo, la clave expira y una réplica la toma.

Con tres nodos de etcd, solo la parte de la red que ve a dos puede elegir líder. El nodo que se queda aislado no puede renovar su clave y se degrada solo. Por eso etcd va en número impar y, si puedes, en máquinas distintas de las de PostgreSQL.

El fragmento de `patroni.yml` que fija el comportamiento es pequeño:

```yaml
bootstrap:
  dcs:
    ttl: 30
    loop_wait: 10
    retry_timeout: 10
    maximum_lag_on_failover: 1048576
    synchronous_mode: true
    postgresql:
      use_pg_rewind: true
      parameters:
        max_slot_wal_keep_size: 64GB
        wal_log_hints: "on"

watchdog:
  mode: required
  device: /dev/watchdog
```

Los tres primeros marcan cuánto tarda en darse cuenta, y conviene respetar la regla de la [documentación](https://patroni.readthedocs.io/en/latest/dynamic_configuration.html): `loop_wait + 2 * retry_timeout <= ttl`. Bajarlos acelera la conmutación y también las falsas alarmas. `maximum_lag_on_failover` es cuántos datos aceptas perder, en bytes de WAL: una réplica más retrasada no puede ser promovida.

El bloque `bootstrap.dcs` solo se lee al crear el clúster. Después se cambia con `patronictl edit-config`.

## El dato que no puedes perder

Con replicación asíncrona, el primario confirma el `COMMIT` sin esperar a nadie, y lo que no haya llegado a la réplica se pierde si muere. Con `synchronous_mode`, Patroni hace que espere a una réplica. Pagas un viaje de red en cada escritura, y cuánto duele depende de tu red, así que mídelo con `pgbench`. Si no queda ninguna réplica sana, Patroni vuelve a asíncrono en lugar de bloquear las escrituras, salvo que actives el modo estricto.

`max_slot_wal_keep_size` evita otro desastre: una réplica caída puede hacer que el primario guarde WAL hasta llenar el disco. Con el límite, sacrificas la réplica y salvas el primario.

El watchdog cubre el peor caso, un Patroni colgado con PostgreSQL todavía aceptando escrituras. El dispositivo reinicia la máquina. Con `required`, un nodo sin watchdog no puede ser líder. Si usas `softdog`, recuerda que es software: un kernel bloqueado no lo ejecuta.

## Que la aplicación se entere

Si tu cadena de conexión tiene la IP de un nodo, todo lo anterior no sirve. Pon HAProxy delante y pregunta a la API de Patroni, que responde 200 en `/primary` solo en el líder:

```haproxy
listen postgres_escritura
    bind *:5432
    mode tcp
    option httpchk GET /primary
    http-check expect status 200
    default-server inter 3s fall 3 rise 2 on-marked-down shutdown-sessions
    server nodo1 10.0.0.11:5432 check port 8008
    server nodo2 10.0.0.12:5432 check port 8008
    server nodo3 10.0.0.13:5432 check port 8008
```

No quites `on-marked-down shutdown-sessions`. Sin eso, las conexiones abiertas contra el primario antiguo siguen vivas después de conmutar. Y HAProxy tampoco puede ser único: dos instancias con una IP virtual, o el balanceador de tu proveedor.

Si ya estás en Kubernetes, mira [CloudNativePG](https://cloudnative-pg.io/documentation/) antes de montar todo esto. Usa la API del clúster como árbitro y te da un Service que apunta siempre al primario.

## Romperlo a propósito

Hasta que no lo has visto conmutar, solo tienes una configuración. Haz esto en preproducción, de menos a más. Primero un cambio planificado:

```bash
patronictl -c /etc/patroni/patroni.yml switchover pg-produccion
```

Después mata Patroni con PostgreSQL vivo y comprueba que el watchdog reinicia el nodo:

```bash
# Sin --kill-whom=main la señal llega también a PostgreSQL (en systemd anterior a 252, --kill-who)
sudo systemctl kill --kill-whom=main -s SIGKILL patroni
```

Y por último aísla el primario de la red sin apagarlo. Si en algún momento dos nodos responden 200 en `/primary`, tienes dos bases de datos divergiendo y hay que arreglarlo antes de producción.

Cronometra desde que rompes hasta que la aplicación vuelve a escribir. Esa cifra, con reintentos y pool incluidos, es tu tiempo de caída real.

Una última cosa. Antes de cualquier mantenimiento que reinicie PostgreSQL, `patronictl pause`, y `resume` al terminar. Y nada de esto es una copia de seguridad: un `DELETE` sin `WHERE` se replica a los tres nodos con la misma fidelidad que todo lo demás.

## Para seguir

La configuración completa, PgBouncer, las consultas de monitorización y la escalera de pruebas están en la [página completa de la documentación](https://docs.frikiteam.es/doc/databases/postgresql_ha/). Para lo que HA no cubre, [Backup Seguro](../cybersecurity/backup_seguro.md).

Ensaya la configuración con las pruebas de arriba antes de confiar en ella.

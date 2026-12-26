---
title: "PostgreSQL sobre Ceph RBD: mide el fsync antes de mover la base de datos"
description: "Cada commit espera a que el WAL llegue a disco, y en Ceph ese disco está al otro lado de la red. Cómo medirlo, qué se puede relajar y cómo no quedarte con un snapshot inservible."
updated: 2026-12-26
---

Tienes un clúster Ceph funcionando, alguien propone poner la base de datos encima y la idea suena bien: un volumen que sigue vivo aunque muera un disco o un nodo. La pega aparece después, cuando las inserciones pequeñas van más lentas que en el servidor viejo con su SSD local.

La causa suele estar en el commit. PostgreSQL no da una transacción por hecha hasta que su WAL está escrito de forma segura, y sobre Ceph eso significa mandar la escritura por la red y esperar a las réplicas. Da igual lo grande que sea el clúster: una sesión que hace commits de uno en uno va al ritmo de esa ida y vuelta.

## Primero, el número

PostgreSQL trae una herramienta para esto, [`pg_test_fsync`](https://www.postgresql.org/docs/current/pgtestfsync.html), que dice cuánto tarda cada vaciado a disco. Móntale un volumen RBD de prueba y ejecútala ahí, y repítela en el disco que usas hoy. En Debian y derivados está junto al resto de binarios del servidor:

```bash
# Cambia 17 por tu versión. Escribe un fichero de prueba en la ruta que le des.
sudo -u postgres /usr/lib/postgresql/17/bin/pg_test_fsync -f /ruta/en/el/volumen/prueba
```

Fíjate en los microsegundos por operación de `fdatasync`, que es el método habitual en Linux. No te voy a dar una cifra «buena»: depende de tus discos y de tu red. Lo que importa es la diferencia con lo que tienes ahora y si tu aplicación puede pagarla.

Si la diferencia es grande y la carga son muchas transacciones diminutas en serie, me quedaría con discos locales y [replicación de PostgreSQL](../databases/postgresql_ha.md). Ceph compensa cuando lo que quieres es poder arrancar la base de datos en otro nodo con sus datos, y la latencia te cabe.

## Lo que se puede relajar y lo que no

Hay un ajuste honesto para ganar velocidad: [`synchronous_commit = off`](https://www.postgresql.org/docs/current/wal-async-commit.html). El commit responde antes de que el WAL esté en disco. Si el servidor se cae, pierdes las últimas transacciones confirmadas, pero la base de datos queda coherente. Se puede poner solo en las sesiones que lo toleran, como la carga de métricas, y dejar los pagos como estaban:

```sql
SET synchronous_commit TO OFF;
```

`fsync = off` es otra historia. Ahí lo que arriesgas es la base de datos entera. No lo toques.

## Datos y WAL, en la misma imagen

Es tentador crear una imagen RBD para los datos y otra, en un pool más rápido, para el WAL. El problema llega con las copias: un snapshot de RBD es atómico dentro de una imagen, y dos snapshots lanzados uno detrás de otro no son una foto del mismo instante. La propia [documentación de PostgreSQL](https://www.postgresql.org/docs/current/backup-file.html) avisa de que con datos y WAL en volúmenes separados un snapshot puede no servir.

Con todo en una imagen, el snapshot equivale a tirar del cable: al restaurarlo, PostgreSQL aplica el WAL y arranca. Estos comandos no están probados en una máquina; salen de la documentación:

```bash
# El CHECKPOINT previo acorta la recuperación al restaurar
sudo -u postgres psql -c "CHECKPOINT;"
rbd snap create pg_data/postgres_data@antes_del_cambio
```

Ese snapshot vive en el mismo pool que el volumen. Para que sea un backup tienes que sacarlo de ahí, con `rbd export` o, mejor para la mayoría, con `pg_basebackup` a otro sitio. Y hasta que no lo hayas restaurado una vez, no cuentes con él.

## Dos cosas que confunden al montar

Ceph replica bloques, no bases de datos. Si el nodo de PostgreSQL muere, los datos siguen ahí, pero alguien tiene que mapear la imagen en otra máquina y arrancar el servicio, asegurándose antes de que la primera está apagada de verdad.

Y muchos ajustes de RBD que circulan por ahí (la caché, los límites de QoS con `rbd config`) son de librbd, la librería que usan las máquinas virtuales. Si mapeas el volumen en Linux con `rbd map`, manda el cliente del kernel y no se aplican.

Al nodo de la base de datos dale además un usuario de Ceph que solo pueda usar sus pools. La clave `client.admin` no pinta nada ahí.

## Para seguir

- [PostgreSQL sobre Ceph, paso a paso](https://docs.frikiteam.es/doc/storage/postgresql_ceph/), con el pool, el usuario, la imagen y el script de copia
- [PostgreSQL en alta disponibilidad](../databases/postgresql_ha.md), si lo que buscas es que otro nodo tome el relevo

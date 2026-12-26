---
title: "Ceph en HEALTH_WARN: por dónde mirar antes de tocar nada"
description: "Un OSD caído, un clúster que se llena u operaciones lentas. Cómo saber cuál es, qué hacer en cada caso y qué no hacer con prisas."
updated: 2026-12-26
---

Entras a mirar el almacenamiento por otra cosa y ahí está: `HEALTH_WARN`. Las máquinas siguen funcionando, de momento, y la tentación es reiniciar lo que salga en rojo a ver si se pasa.

Antes de tocar nada, lee qué está diciendo exactamente:

```bash
ceph -s
ceph health detail
ceph osd tree
```

`ceph -s` es el titular y `ceph health detail` la noticia: qué comprobación ha saltado, en qué OSD y con cuántos grupos de colocación (PG) afectados. Un PG es el paquete en el que Ceph reparte y replica los datos. Si están `active` pero `degraded`, se sigue leyendo y escribiendo con menos copias de las debidas. Si alguno no está `active`, hay clientes esperando y eso pasa a ser lo primero.

Casi todo lo que te vas a encontrar cae en uno de estos tres casos.

## Un OSD caído

```bash
ceph osd tree down
cephadm ls                      # en el nodo del OSD: qué demonios hay
cephadm logs --name osd.5       # en ese nodo: por qué ha muerto
smartctl -a /dev/sdb
```

Aquí hay que separar tres situaciones. Si el demonio se cayó y el disco está sano, `ceph orch daemon restart osd.5` y vigila que no vuelva a caer. Si caen a la vez todos los OSD de un nodo, no mires discos: mira ese nodo y su red. Y si SMART muestra sectores reasignados o pendientes, el disco se cambia.

Para cambiarlo, el orden importa:

```bash
ceph osd out 5
while ! ceph osd safe-to-destroy osd.5; do sleep 60; done
ceph orch osd rm 5 --replace    # conserva el ID para el disco nuevo
ceph orch osd rm status         # espera a que termine antes de sacar el disco
```

El bucle con `safe-to-destroy` es lo que evita perder datos: no sigues hasta que Ceph confirma que lo que había en ese OSD ya está copiado en otros. Purgar un OSD nada más marcarlo como `out` es apostar a que ningún otro disco falle mientras tanto. El procedimiento completo, con el alta del disco nuevo, está en la [documentación de cephadm](https://docs.ceph.com/en/latest/cephadm/services/osd/#replacing-an-osd).

Si lo que vas a hacer es apagar un nodo un rato para mantenimiento, `ceph osd set noout` evita que Ceph se ponga a mover datos, y `ceph osd unset noout` lo deja como estaba. No se te olvide lo segundo.

## Se está llenando

```bash
ceph osd df tree
ceph df
ceph balancer status
```

Un aviso `nearfull` es eso, un aviso. El problema serio llega con `full`: el clúster [deja de aceptar escrituras](https://docs.ceph.com/en/latest/rados/operations/health-checks/#osd-full). Basta con que un solo OSD llegue al límite, así que mira la columna de uso por OSD y no solo el total.

Si unos van mucho más llenos que otros, revisa que el balanceador esté activo. Si van todos llenos, toca borrar (los snapshots viejos suelen ser buenos candidatos) o añadir discos. Subir los umbrales con `ceph osd set-full-ratio` sirve para recuperar la escritura el tiempo justo de hacer una de las dos cosas, y yo no lo usaría para otra.

## Operaciones lentas

```bash
ceph osd perf
ceph daemon osd.5 dump_historic_slow_ops
```

El segundo comando se ejecuta en el nodo donde vive ese OSD (dentro de `cephadm shell` o entrando en su contenedor). Si las operaciones lentas señalan siempre al mismo OSD, sospecha de su disco. Si están repartidas y coinciden entre nodos, mira la red con `iperf3` y si hay una recuperación o un scrub en marcha compitiendo con los clientes.

## Lo que no haría con prisas

Borrar un pool, usar `--force` o tocar el monmap porque has perdido el quórum. Ninguna de las tres tiene vuelta atrás fácil, y la última pide copiar antes el almacén del monitor y leer despacio. Cambia una cosa, espera a ver qué dice `ceph -s` y apunta lo que has hecho.

Sin probar sobre un clúster averiado: el procedimiento está contrastado con la documentación de Ceph y asume una instalación con cephadm.

## Para seguir

- [Diagnóstico de Ceph en la documentación](https://docs.frikiteam.es/doc/storage/ceph/troubleshooting_ceph/), con PG atascados, pools, imágenes RBD y monitores
- [Ceph: optimización y capacidad](ceph_tuning.md), para no volver a llenarlo

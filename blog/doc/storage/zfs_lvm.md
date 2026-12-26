---
title: "ZFS o LVM en tu nodo: cuál elegir y qué vigilar para no perder las VMs"
description: "La decisión que te pide el instalador de Proxmox, con lo que cada opción te da, cómo se rompe y los comandos para enterarte a tiempo."
updated: 2026-12-26
---

Estás instalando Proxmox, llegas a la pantalla del disco y te piden elegir: ext4, XFS, ZFS. Si aceptas lo que viene, acabas con un `local-lvm` que no recuerdas haber creado. Si marcas ZFS, aparece un `ashift` del que nunca habías oído hablar.

Merece la pena pararse cinco minutos, porque cambiar de idea después significa vaciar el disco.

## Qué te da cada uno

LVM junta discos en un grupo y reparte de él volúmenes que puedes agrandar en caliente. El instalador con ext4 crea además un *thin pool*: cada disco de VM ocupa solo lo que ha escrito, y los snapshots son rápidos y baratos.

ZFS hace de gestor de volúmenes y de sistema de ficheros a la vez, y añade algo que LVM con ext4 no tiene: guarda un checksum de los datos y lo verifica al leer. Con dos discos en espejo, si uno devuelve basura, ZFS la detecta y la repara con la copia del otro. El precio es RAM, porque usa una parte como caché.

Si tienes dos discos iguales y memoria de sobra, yo elegiría ZFS en espejo. Con un solo disco, poca RAM o una controladora RAID por hardware, LVM-thin. Encima de una controladora RAID no pondría ZFS, que necesita ver los discos de uno en uno para poder reparar.

En ninguno de los dos casos los snapshots son copias de seguridad. Viven en el mismo disco que los datos y se van con él.

## Si vas con LVM, vigila el pool

El thin pool permite prometer más espacio del que hay. Dos discos virtuales de 300 GB caben en un pool de 500 GB hasta que las máquinas escriben de verdad.

Cuando se llena, no recibes un aviso amable. Las VMs empiezan a dar errores de entrada y salida y algún sistema de ficheros puede corromperse. Además del espacio de datos hay uno de metadatos que también se agota, así que mira los dos:

```bash
lvs -a -o lv_name,lv_size,data_percent,metadata_percent
```

Pon una alerta antes del 80 %. Y ten presente que borrar ficheros dentro de una VM no devuelve espacio al pool si no se envían descartes: `fstrim -a` de vez en cuando lo resuelve.

## Si vas con ZFS, tres decisiones

La primera es `ashift`, el tamaño de sector que ZFS da por hecho. `12` significa 4 KiB, acierta en casi todos los discos actuales y no se puede cambiar después.

La segunda es crear el pool con las rutas de `/dev/disk/by-id/`, porque los nombres `/dev/sda` pueden cambiar de un arranque a otro:

```bash
zpool create -o ashift=12 tank mirror \
  /dev/disk/by-id/ata-DISK_A /dev/disk/by-id/ata-DISK_B
zfs set compression=lz4 tank
```

La tercera es la memoria. La caché de ZFS, el ARC, ocupa lo que le dejan y luego `free` parece decir que no queda nada. La va soltando cuando hace falta, pero en un nodo con VMs conviene ponerle techo. El valor va en bytes; este son 4 GiB:

```bash
echo "options zfs zfs_arc_max=4294967296" > /etc/modprobe.d/zfs.conf
update-initramfs -u -k all   # si la raíz está en ZFS
```

Se aplica al reiniciar. No hay una cifra buena para todos: mira con `arc_summary` cuánto tienes y cuánto aciertas.

Ojo también al ampliar. Añadir otro espejo con `zpool add` es sencillo. Agrandar un raidz disco a disco solo se puede desde [OpenZFS 2.3](https://github.com/openzfs/zfs/releases/tag/zfs-2.3.0), así que comprueba `zfs version` antes de contar con ello. Y si `zpool add` protesta al añadir un disco suelto a un espejo, no lo fuerces con `-f`: todo el pool quedaría colgando de ese disco.

## Enterarte a tiempo

Estas dos órdenes, en un cron o en tu monitorización, cubren casi todos los sustos:

```bash
zpool status -x
smartctl -H /dev/sda
```

La primera dice que los pools están sanos o enseña cuál no lo está. Además conviene un `zpool scrub` periódico, que relee todo y repara lo que haya degradado antes de que lo necesites.

Si aparece `DEGRADED`, todavía tienes tus datos, pero sin red. Identifica el disco en `zpool status`, cámbialo y ejecuta `zpool replace` con el pool, el disco viejo y el nuevo.

## Sacar la copia fuera

Lo mejor de ZFS para dormir tranquilo es `send`. Toma un snapshot y lo reconstruye en otra máquina. La `-r` y la `-R` incluyen los datasets y discos que cuelgan dentro, que es donde suelen estar tus VMs:

```bash
zfs snapshot -r tank/vms@lunes
zfs send -R tank/vms@lunes | ssh nas zfs receive reserva/vms
```

Con LVM esa copia la tienes que montar aparte, por ejemplo con [Proxmox Backup Server](../backups/pbs.md).

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

La [página de ZFS y LVM en la documentación](https://docs.frikiteam.es/doc/storage/zfs_lvm/) tiene los comandos de ambos al completo, el envío incremental, el cifrado y la tabla de averías. Para decidir cuántas copias y dónde, la [estrategia 3-2-1](../backups/strategy_321.md).

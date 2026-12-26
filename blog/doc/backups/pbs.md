---
title: "Proxmox Backup Server: copias de tus VMs que no caen con el nodo"
description: "Montar PBS en una máquina aparte, conectarlo a Proxmox VE con permisos mínimos, limpiar bien y comprobar que restaura."
updated: 2026-12-26
---

Haces copia de tus máquinas virtuales con el `vzdump` de Proxmox y cada noche escribe un fichero entero por máquina, aunque dentro apenas haya cambiado nada. El disco se llena, recortas la retención a tres días y el día que necesitas la versión de la semana pasada ya no existe.

Proxmox Backup Server resuelve eso troceando las copias y guardando cada trozo una sola vez. Después de la primera, de una máquina solo viaja lo que ha cambiado. Además verifica lo guardado, puede replicarse a otro servidor y te deja sacar un fichero suelto de dentro de una VM.

## Dónde instalarlo

En otra máquina. Si el PBS es una VM dentro del nodo que protege, el día que muera el nodo pierdes a la vez el original y la copia. Un mini PC o un equipo viejo con disco propio vale.

Lo más sencillo es su ISO. Sobre Debian 13 también se puede, añadiendo [el repositorio de Proxmox](https://pbs.proxmox.com/docs/installation.html) e instalando `proxmox-backup-server`. La interfaz web queda en el puerto 8007.

Para el disco, piensa en SSD. PBS maneja una enorme cantidad de ficheros pequeños, y en discos mecánicos la verificación y la limpieza se hacen eternas. Con ZFS:

```bash
zfs create tank/pbs
proxmox-backup-manager datastore create main /tank/pbs
```

## Que el nodo no pueda borrar sus copias

No conectes Proxmox VE con `root`. Si alguien toma el nodo, no quieres que se lleve por delante también las copias. Crea un usuario, un token para él y dales el rol `DatastoreBackup`, que permite copiar y restaurar lo propio pero no borrarlo:

```bash
proxmox-backup-manager user create pve-backup@pbs
proxmox-backup-manager user generate-token pve-backup@pbs pve
proxmox-backup-manager acl update /datastore/main DatastoreBackup --auth-id pve-backup@pbs
proxmox-backup-manager acl update /datastore/main DatastoreBackup --auth-id 'pve-backup@pbs!pve'
```

El secreto del token se muestra una sola vez, así que cópialo. Las dos líneas de permisos hacen falta: un token nunca puede más que su usuario y, además, necesita los suyos.

En Proxmox VE, añade el almacenamiento en Datacenter → Storage → Add → Proxmox Backup Server con el usuario `pve-backup@pbs!pve`, ese secreto, el datastore `main` y la huella del certificado, que obtienes en el PBS con `proxmox-backup-manager cert info`. Después, un job en Datacenter → Backup.

Ahí mismo puedes activar el cifrado en el cliente. Es muy recomendable si el PBS está fuera de tu control, con una condición: guarda la clave fuera de Proxmox y del PBS. Sin ella, las copias no se recuperan.

## Limpiar son dos pasos

Aquí es donde se llena el disco de quien creía tener retención. El *prune* decide qué copias sobran y las quita de la lista. El espacio no se libera hasta que pasa la [recolección de basura](https://pbs.proxmox.com/docs/maintenance.html), que borra los trozos que ya no usa nadie.

Como el nodo no tiene permiso para borrar, los dos se programan en el PBS:

```bash
proxmox-backup-manager prune-job create diario --store main --schedule daily \
  --keep-daily 7 --keep-weekly 4 --keep-monthly 6
proxmox-backup-manager datastore update main --gc-schedule 'sun 05:00'
proxmox-backup-manager verify-job create semanal --store main --schedule 'sat 03:00'
```

Si ya tenías retención configurada en el job de Proxmox VE, quítala de allí. Y no te extrañes de que el espacio no baje justo después de limpiar: PBS deja un margen de seguridad antes de borrar un trozo.

La tercera línea es la verificación. Relee lo guardado y avisa de los datos que el disco ha corrompido sin decir nada.

## Restaura una

Coge una máquina que no importe y restáurala desde Proxmox VE con un ID nuevo, para no pisar la original. Arráncala sin red, o tendrás dos equipos con la misma IP. Si arranca y están sus datos, tienes copia. Desde la misma pantalla, *File Restore* te saca ficheros sueltos sin restaurar nada más.

Con esto todo sigue bajo el mismo techo. El siguiente paso es un segundo PBS en otro sitio que *tire* de las copias con un sync job, de modo que el principal no tenga credenciales para borrarlo.

Comandos contrastados con la documentación de PBS 4, sin ejecutar.

## Para seguir

La [página completa de Proxmox Backup Server](https://docs.frikiteam.es/doc/backups/pbs/) incluye el sync job, el cliente para servidores Linux y la tabla de errores. La regla general de cuántas copias y dónde está en [la estrategia 3-2-1](strategy_321.md), y para ficheros fuera de Proxmox tienes [restic y Borg](restic_borg.md).

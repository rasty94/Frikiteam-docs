---
title: "La regla 3-2-1: comprueba si tu backup aguantaría un mal día"
description: "Qué cuenta como copia, por qué RAID y sincronizar no bastan, y cómo montar una copia que nadie pueda borrar y que sepas restaurar."
updated: 2026-12-26
---

Tienes un disco USB colgado del servidor y un `rsync` que cada noche lleva todo al NAS. Parece que estás cubierto. Ahora imagina una subida de tensión, que se lleva servidor y disco, o un ransomware, que cifra una carpeta y deja que el `rsync` la replique fielmente al otro lado.

La regla 3-2-1 sirve para encontrar esos puntos únicos de fallo antes de que te encuentren ellos: tres copias de los datos, contando los de producción, en dos medios o dominios de fallo distintos, y una fuera de casa.

## Lo que no cuenta

Copia es algo que puedes restaurar aunque el original desaparezca, y que no cambia cuando cambia el original. Con esa vara se caen varias cosas.

Un RAID o un mirror de ZFS protege de un disco roto. Un `rm -rf` se aplica a todos los discos a la vez. Un snapshot en el mismo pool es comodísimo para deshacer, y muere con el pool. Nextcloud, Dropbox o `rsync --delete` sincronizan: si borras algo y tardas dos días en darte cuenta, ya está borrado en todas partes.

La diferencia es el historial. Un backup sabe cómo estaban tus ficheros la semana pasada.

## Fuera de casa, y fuera del alcance

El disco en casa de un familiar vale, cifrado. Un segundo servidor de backup en otra casa, por [WireGuard](../linux/wireguard.md), también. El almacenamiento de objetos es lo más cómodo, con un coste que aparece al restaurar si el proveedor cobra la descarga.

Pero la distancia no basta. Si el servidor de producción tiene una clave que puede borrar la copia remota, quien entre en producción borra las dos. Hay dos salidas. Que la copia remota sea la que tira de los datos, sin que producción tenga credenciales sobre ella. O un destino que solo permita añadir, como [`rest-server` en modo *append-only*](https://restic.readthedocs.io/en/stable/060_forget.html), un *object lock* o, lo más simple, un disco desconectado en un cajón.

## Cuánto puedes perder

Antes de elegir herramienta, decide por tipo de dato cuánto puedes perder y cuánto puedes estar sin él. Las fotos familiares aguantan un día de pérdida; una base de datos que usas a diario, quizá una hora. El primer número fija cada cuánto copias. El segundo, qué copias: si necesitas volver en minutos, quieres una imagen de la VM lista para arrancar, como las de [Proxmox Backup Server](pbs.md), no un montón de ficheros sobre un sistema por reinstalar.

Y lo que puedes volver a descargar no lo respaldes. Apunta de dónde sacarlo y ahorra el disco para lo irreemplazable.

## Un montaje modesto con restic

Para ficheros, [restic](restic_borg.md) cifra y deduplica. La retención se escribe en una línea:

```bash
restic backup /srv/datos /etc
restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune
```

El `forget` necesita permiso de borrado. Si el destino es *append-only*, ejecútalo desde otra máquina de confianza y con `--keep-within`, [por lo que explica la documentación](https://restic.readthedocs.io/en/stable/060_forget.html) sobre clientes comprometidos.

Lánzalo con un timer de systemd y `Persistent=true`, para que se ejecute al encender si la máquina estaba apagada a su hora. Y añade un aviso de ausencia. Un backup que falla se nota; uno que dejó de ejecutarse hace un mes, no. Basta con que cada ejecución correcta mande un ping a [Uptime Kuma](../monitoring/uptime_kuma.md) y que avise si no llega.

## El cero del final

Hay una versión más exigente, 3-2-1-1-0: una copia que no se pueda modificar y cero errores al verificar. Lo segundo es lo que casi nadie hace.

```bash
restic check --read-data-subset=1/10
restic restore latest --target /tmp/prueba --include /srv/datos/critico
```

La primera línea lee una décima parte del repositorio; cambiando el número cada semana [acabas leyéndolo entero](https://restic.readthedocs.io/en/stable/045_working_with_repos.html). La segunda restaura de verdad. Hazlo una vez al mes, compara con el original y cronometra: ese es tu tiempo real de recuperación.

Guarda la contraseña del repositorio en un gestor y en papel, fuera del servidor. Sin ella, todo lo anterior son bytes ilegibles.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

Si lo tuyo es un clúster, el [backup de Kubernetes](kubernetes_backup.md) tiene sus propias trampas. Las tablas de qué cuenta como copia y el diagnóstico de fallos están en la [página completa de la estrategia 3-2-1](https://docs.frikiteam.es/doc/backups/strategy_321/).

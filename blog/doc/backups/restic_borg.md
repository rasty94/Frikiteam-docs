---
title: "Copias con restic que puedas restaurar el día que hagan falta"
description: "Del rsync nocturno a copias cifradas, con histórico y fuera de la máquina: repositorio, retención, systemd y la restauración de prueba."
updated: 2026-12-26
---

Borras sin querer una carpeta un martes y te das cuenta el viernes. Vas al NAS, tan tranquilo, y la carpeta tampoco está: el `rsync` de cada noche ha copiado el borrado con la misma diligencia que todo lo demás.

Una copia que solo refleja el estado de ayer sirve de poco. Lo que quieres es poder volver a la semana pasada, que lo guardado vaya cifrado y saber que se puede leer. Para ficheros en un Linux, eso lo hacen bien [restic](https://restic.readthedocs.io/) y [Borg](https://borgbackup.readthedocs.io/).

## Cuál de los dos

Los dos trocean los ficheros, guardan cada trozo una sola vez, cifran y conservan cada copia como una foto independiente. Treinta copias diarias no ocupan treinta veces lo mismo.

Yo empezaría por restic. Es un solo binario, al destino le basta con SFTP y también habla S3. Borg tiene sentido si el destino es un servidor Linux tuyo en el que puedes instalar `borg`, y quieres afinar la compresión. Aquí sigo con restic.

## El repositorio

El sitio donde viven las copias se llama repositorio, y tiene que estar en otra máquina. Guarda sus datos en un fichero que solo pueda leer root, con `chmod 600`:

```bash
# /root/.restic-env
RESTIC_REPOSITORY=sftp:backup@nas.lan:/srv/restic/servidor-web
RESTIC_PASSWORD_FILE=/root/.restic-pass
```

Van sin `export` a propósito, porque el mismo fichero lo leerá systemd, que solo entiende `CLAVE=valor`. En tu terminal se carga así:

```bash
set -a; . /root/.restic-env; set +a
restic init
```

Antes de seguir, copia esa contraseña a tu gestor de contraseñas. Si se pierde junto con la máquina, las copias quedan cifradas para siempre y no hay recuperación posible.

## La primera copia

```bash
restic backup /etc /home /srv/app \
    --one-file-system \
    --exclude='/home/*/.cache' \
    --exclude=node_modules
```

`--one-file-system` evita que un montaje olvidado, como un NFS, acabe dentro de la copia.

Fíjate en cómo termina. Si devuelve el [código 3](https://restic.readthedocs.io/en/stable/075_scripting.html), la copia se ha creado pero algún fichero no se pudo leer. Es la forma más tonta de pasar meses sin copiar un directorio.

Con las bases de datos no copies los ficheros en caliente. Haz un volcado y deja que restic lance el comando, así una copia no se da por buena si el volcado falla:

```bash
restic backup --stdin-filename mi_base.dump \
    --stdin-from-command -- pg_dump -Fc -Z 0 mi_base
```

El `-Z 0` quita la compresión de `pg_dump`: comprimido, cada volcado parece nuevo entero y se pierde la deduplicación. Ya comprime restic. Esto necesita restic 0.17 o posterior, y el usuario que lo ejecute tiene que poder entrar en la base.

## Que se haga solo

Un timer de systemd deja el registro en el journal y, con `Persistent=true`, recupera la copia si la máquina estaba apagada a esa hora.

```ini
# /etc/systemd/system/restic-backup.service
[Unit]
Description=Backup con restic
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
EnvironmentFile=/root/.restic-env
ExecStart=/usr/bin/restic backup /etc /home /srv/app --one-file-system --exclude=/home/*/.cache --exclude=node_modules
ExecStart=/usr/bin/restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune
```

```ini
# /etc/systemd/system/restic-backup.timer
[Unit]
Description=Backup diario con restic

[Timer]
OnCalendar=*-*-* 03:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
systemctl daemon-reload
systemctl enable --now restic-backup.timer
systemctl start restic-backup.service
journalctl -u restic-backup.service -n 50
```

La segunda línea `ExecStart` es la retención: siete diarias, cuatro semanales y doce mensuales. Sin ella el destino se llena sin avisar. Antes de dejarla puesta, lanza ese `forget` a mano con `--dry-run` y mira qué borraría. Las dos unidades están sin probar en una máquina; el `systemctl start` sirve para eso.

Ten presente un límite. Con SFTP, quien entre en tu servidor puede borrar también las copias. Si eso te preocupa, y con ransomware debería, mira [`rest-server`](https://github.com/restic/rest-server) con `--append-only`: el cliente añade copias pero no puede borrarlas, y la retención se ejecuta desde el otro lado.

## Ahora restaura

```bash
restic snapshots
restic restore latest --target /tmp/restore --include /etc
```

Abre un par de ficheros y compáralos con los originales. Hasta que no hayas hecho esto no sabes si tienes copia. Repítelo de vez en cuando, y añade una verificación periódica que lea datos de verdad:

```bash
restic check --read-data-subset=5%
```

`check` a secas revisa la estructura del repositorio. Con ese parámetro, además, descarga una parte y comprueba que se descifra bien.

## Para seguir

La [página completa de restic y Borg](https://docs.frikiteam.es/doc/backups/restic_borg/) cubre los comandos de Borg, S3 y los errores habituales. Para decidir cuántas copias y dónde, [la estrategia 3-2-1](strategy_321.md). Si lo que copias son máquinas virtuales de Proxmox, la herramienta es [Proxmox Backup Server](pbs.md).

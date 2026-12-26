---
title: "Si tu servidor puede borrar sus backups, el atacante también"
description: "Cómo quitarle a producción el permiso de borrar las copias con borg, restic y S3 Object Lock, y cómo comprobar que de verdad se restauran"
updated: 2026-12-26
---

Cada noche un cron lanza restic o borg y manda la copia a otro sitio. Funciona desde hace meses. Ahora imagina que alguien consigue ejecutar código en ese servidor: lee el fichero con las credenciales del repositorio, lo borra todo y después cifra el disco. La copia estaba «fuera», pero las llaves estaban dentro.

El arreglo se resume en una frase: el servidor de producción no debe poder destruir sus propios backups. El cifrado, que es lo primero en lo que se piensa, no ayuda aquí. restic cifra siempre y borg lo hace con `repokey` o `keyfile`, pero un repositorio cifrado se borra igual de bien.

## Quitar el permiso de borrado

Si usas borg por SSH, la restricción se pone en el servidor de backup, en el `authorized_keys` de la clave del cliente:

```text
command="borg serve --append-only --restrict-to-path /srv/backups/web01",restrict ssh-ed25519 AAAAC3Nza... web01-backup
```

El cliente puede añadir, y sus borrados quedan anotados sin aplicarse. Hay una letra pequeña importante: en cuanto ejecutes `borg prune` o `borg compact` en el servidor, sin ese modo, [los borrados pendientes se hacen definitivos](https://borgbackup.readthedocs.io/en/stable/usage/notes.html). Si un atacante marcó todo como borrado y tu cron de limpieza pasa por encima, lo has terminado tú. Mira que los archives sigan ahí antes de limpiar.

El cliente de restic no tiene ese modo. Lo pone el servidor, con [rest-server y `--append-only`](https://github.com/restic/rest-server), o el almacenamiento. En S3 es una política IAM que deja leer y escribir, permite borrar solo los ficheros de `locks/` (restic los crea y elimina en cada ejecución) y niega el resto de borrados, además de tocar el versionado y el Object Lock. La política entera está en la [página completa](https://docs.frikiteam.es/doc/cybersecurity/backup_seguro/).

## Y que tampoco pueda quien tiene permisos

Contra una cuenta de administrador robada hace falta que el almacenamiento se niegue. Eso es [Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) en modo compliance: durante el plazo de retención nadie borra esa versión del objeto, ni el usuario raíz de la cuenta.

```bash
aws s3api create-bucket \
  --bucket backups-inmutables-acme \
  --region eu-west-1 \
  --create-bucket-configuration LocationConstraint=eu-west-1 \
  --object-lock-enabled-for-bucket

aws s3api put-object-lock-configuration \
  --bucket backups-inmutables-acme \
  --object-lock-configuration '{"ObjectLockEnabled":"Enabled",
    "Rule":{"DefaultRetention":{"Mode":"COMPLIANCE","Days":1}}}'
```

He puesto `Days: 1` a propósito. En compliance no puedes acortar el plazo ni borrar antes, y pagas el almacenamiento hasta que venza, así que un cero de más es una factura larga. Prueba con un día en un bucket de pruebas y sube después.

La limpieza de copias antiguas pasa a ejecutarse desde otra máquina, con otra identidad. Y si puedes elegir, mejor que sea el servidor de backup el que entre en producción a tirar de los datos: así producción no tiene ninguna credencial del repositorio.

## Restaura, o no sabes si tienes backup

`restic check` mira la estructura del repositorio; con `--read-data` lee además todos los datos. Ninguno de los dos te dice que tu aplicación arranque con lo que hay dentro. Para eso hay que restaurar:

```bash
restic -r "$RESTIC_REPOSITORY" restore latest \
  --target /tmp/verify \
  --include /etc/nginx/nginx.conf
```

Yo haría dos ejercicios. Uno pequeño y automático cada semana, que recupere unos ficheros conocidos y compruebe que el último snapshot es reciente. Si guardas un volcado de PostgreSQL, léelo entero con `pg_restore -f /dev/null volcado.dump`: `--list` solo enseña el índice y un fichero cortado puede pasar.

El otro, cada trimestre: levantar la aplicación en una máquina limpia sin tocar la original. Ahí aparece lo que no estaba en la copia, el orden en que hay que arrancar las cosas y si alguien sabe dónde está la passphrase. Cronométralo, porque ese tiempo es tu RTO real. Lo demás es una suposición.

Y vigila el silencio. El script que falla avisa; el cron que dejó de ejecutarse no dice nada. Haz que la verificación llame a un servicio de monitorización cuando termine bien y que salte la alarma si esa llamada no llega.

## La passphrase

Sin ella el repositorio son bytes aleatorios, y no hay soporte al que llamar. Guárdala en un gestor de secretos que no viva en el mismo servidor, y además en papel o en un medio desconectado, con al menos dos personas que sepan llegar. En restic puedes [añadir una segunda clave](https://restic.readthedocs.io/) con `restic key add` para esa custodia. En borg, exporta la clave con `borg key export`.

Queda una decisión que se toma mirando el disco y conviene tomar mirando el calendario: cuánto conservas. Si alguien entra en enero y lo descubres en marzo, con 30 días de retención todas tus copias llevan ya lo que dejó dentro. Guarda más de lo que tardarías en darte cuenta, y prueba cualquier política nueva con `--dry-run` antes de aplicarla.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

- [La guía completa: política IAM, script de verificación y checklist](https://docs.frikiteam.es/doc/cybersecurity/backup_seguro/)
- [Cómo usar restic y borg](../backups/restic_borg.md)
- [La regla 3-2-1](../backups/strategy_321.md)

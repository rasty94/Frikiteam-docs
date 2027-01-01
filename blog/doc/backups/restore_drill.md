---
title: "Tu backup corre cada noche: restáuralo en otra máquina y cronométralo"
description: "Un ensayo de restauración de un servicio Docker con PostgreSQL: dónde hacerlo, qué comprobar, cuánto se tarda de verdad y qué apuntar."
updated: 2027-01-01
---

El timer se ejecuta cada noche, el log dice que ha terminado bien y el repositorio crece lo que tiene que crecer. Ahora imagina que mañana muere el disco. ¿La contraseña del repositorio está en algún sitio que no sea ese servidor? ¿El `.env` entraba en la copia? ¿El volcado está entero? ¿Cuánto vas a tardar?

No lo sabes hasta que lo haces. Un simulacro de restauración es hacer en frío, en otra máquina y con reloj, lo mismo que harías en un desastre. Aquí se ensaya un servicio Docker con PostgreSQL copiado con restic, que es donde suelen aparecer las sorpresas.

## Antes de empezar, dos números

Escribe cuántos datos aceptas perder (RPO) y cuánto tiempo aceptas estar sin el servicio (RTO). Con un backup diario, lo primero son casi 24 horas en el peor caso. Lo segundo depende también de cosas poco glamurosas: bajar 800 GB por una línea de 100 Mbit/s son horas, pongas lo que pongas en el papel.

## La máquina

Restaura en una VM recién instalada, un portátil viejo o lo que tengas, pero nunca encima del original ni en el mismo servidor. Allí siguen los paquetes, las claves y los ficheros que nunca entraron en la copia, y el ensayo te mentiría.

Mira también el espacio. A mí me ha fallado alguna restauración y ha tocado redimensionar un NFS o un disco para poder terminarla. Vigilar el espacio con tu monitorización lo evita.

Aíslala de producción. Un servicio restaurado puede ponerse a mandar correos o a escribir en los mismos sitios que el de verdad. Déjale salida solo hacia el repositorio y para descargar las imágenes, y saca las credenciales de donde las tendrías ese día: el gestor de contraseñas o un papel guardado.

Si a mitad del ensayo entras en producción a copiar un fichero, has encontrado el resultado más valioso de la tarde. Apúntalo.

## Comprobar el repositorio

```bash
restic check --read-data-subset=5%
```

[`restic check` a secas revisa la estructura sin leer los datos](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency). Con esa opción lee además una parte al azar.

## Restaurar el servicio

Supón que `/srv/app` tiene el `docker-compose.yml`, el `.env` y, en `dumps/`, los volcados nocturnos hechos con `pg_dump -Fc` y `pg_dumpall --globals-only`, como se explica en [PostgreSQL en Docker](../databases/postgres.md).

```bash
mkdir -p /srv/simulacro && cd /srv/simulacro
restic restore latest --target /srv/simulacro --include /srv/app

cd /srv/simulacro/srv/app
pg_restore -f /dev/null dumps/app.dump
```

Esto lee el volcado entero sin tocar ninguna base: si el fichero está truncado, falla. No basta con `--list`, que solo lee el índice y da por bueno un volcado cortado por la mitad. Necesita el cliente de PostgreSQL en la máquina.

Ahora solo la base, con un volumen vacío, y luego los roles y los datos:

```bash
docker compose up -d --wait db
docker compose exec -T db psql -U myuser -d postgres < dumps/globals.sql
docker compose exec -T db createdb -U myuser app
docker compose exec -T db pg_restore -U myuser -d app --exit-on-error --no-owner < dumps/app.dump
```

`--wait` espera a que el contenedor esté sano si el compose define un `healthcheck`; si no lo tiene, comprueba tú que la base ya acepta conexiones. `--exit-on-error` evita quedarte con una base a medias que parece buena.

Si en lugar de volcados copias el directorio de datos con la base en marcha y sin un snapshot atómico, para aquí. [PostgreSQL no garantiza que esa copia sirva](https://www.postgresql.org/docs/current/backup-file.html). Pasa a volcados y repite.

## Comprobar como un usuario

```bash
docker compose up -d
docker compose ps
curl -fsS http://localhost:8080/ > /dev/null && echo "responde"
```

Que los contenedores estén arriba no basta. Entra en la aplicación y busca un dato que sepas que existe, o el último registro creado. La fecha de ese registro es tu RPO real.

## Mirar el reloj

Cuenta desde que decides restaurar, no desde que lanzas `restic`. Incluye preparar la máquina, buscar la contraseña, leer tus propias notas y descargar una imagen que ya no tenías. Apunta las fases por separado y sabrás cuál acortar.

Deja escrito qué restauraste, desde qué snapshot, los dos tiempos y cada cosa que faltó, con la acción para arreglarla. Después destruye la máquina: una copia con datos reales olvidada en una VM de pruebas es otro problema.

La próxima vez elige otro servicio, el que más te dolería perder de los que quedan.

## Para seguir

La [página completa del simulacro](https://docs.frikiteam.es/doc/backups/restore_drill/) cubre Borg, máquinas enteras desde PBS y un timer que verifica cada semana. Para avisarte si esa verificación deja de ejecutarse, sirve un monitor push de [Uptime Kuma](../monitoring/uptime_kuma.md).

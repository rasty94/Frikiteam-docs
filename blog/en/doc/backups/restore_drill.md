---
title: "Your backup runs every night: restore it on another machine and time it"
description: "A restore rehearsal for a Docker service with PostgreSQL: where to do it, what to check, how long it really takes and what to write down."
updated: 2027-01-01
---

The timer runs every night, the log says it finished fine and the repository grows as much as it should. Now imagine the disk dies tomorrow. Is the repository password anywhere other than that server? Was the `.env` in the backup? Is the dump complete? How long will it take you?

You do not know until you do it. A restore drill is doing calmly, on another machine and with a clock, what you would do in a disaster. Here the rehearsal is a Docker service with PostgreSQL backed up with restic, which is where surprises usually show up.

## Two numbers before you start

Write down how much data you accept losing (RPO) and how long you accept being without the service (RTO). With a daily backup, the first is almost 24 hours in the worst case. The second also depends on unglamorous things: downloading 800 GB over a 100 Mbit/s line takes hours, whatever you put on paper.

## The machine

Restore onto a freshly installed VM, an old laptop or whatever you have, but never on top of the original nor on the same server. The packages, keys and files that never made it into the backup are still there, and the rehearsal would lie to you.

Check the space too. Some of my restores have failed, and I had to resize an NFS share or a disk to finish them. Watching free space with your monitoring avoids that.

Isolate it from production. A restored service can start sending email or writing to the same places as the real one. Let it reach only the repository and whatever it needs to pull the images, and take the credentials from where you would have them that day: the password manager or a piece of paper stored away.

If halfway through you log into production to copy a file, you have found the most valuable result of the afternoon. Write it down.

## Check the repository

```bash
restic check --read-data-subset=5%
```

[A plain `restic check` reviews the structure without reading the data](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency). With that option it also reads a random part.

## Restore the service

Say `/srv/app` holds the `docker-compose.yml`, the `.env` and, in `dumps/`, the nightly dumps made with `pg_dump -Fc` and `pg_dumpall --globals-only`, as explained in [PostgreSQL on Docker](../databases/postgres.md).

```bash
mkdir -p /srv/simulacro && cd /srv/simulacro
restic restore latest --target /srv/simulacro --include /srv/app

cd /srv/simulacro/srv/app
pg_restore -f /dev/null dumps/app.dump
```

This reads the whole dump without touching any database: if the file is truncated, it fails. `--list` is not enough, as it only reads the table of contents and accepts a dump cut in half. It needs the PostgreSQL client on the machine.

Now only the database, with an empty volume, and then the roles and the data:

```bash
docker compose up -d --wait db
docker compose exec -T db psql -U myuser -d postgres < dumps/globals.sql
docker compose exec -T db createdb -U myuser app
docker compose exec -T db pg_restore -U myuser -d app --exit-on-error --no-owner < dumps/app.dump
```

`--wait` waits for the container to be healthy if the compose file defines a `healthcheck`; if it does not, check yourself that the database already accepts connections. `--exit-on-error` keeps you from ending up with a half-loaded database that looks fine.

If instead of dumps you copy the data directory with the database running and without an atomic snapshot, stop here. [PostgreSQL does not guarantee that such a copy works](https://www.postgresql.org/docs/current/backup-file.html). Switch to dumps and repeat.

## Check it like a user

```bash
docker compose up -d
docker compose ps
curl -fsS http://localhost:8080/ > /dev/null && echo "it answers"
```

Containers being up is not enough. Log into the application and look for a piece of data you know exists, or the last record created. The date of that record is your real RPO.

## Look at the clock

Count from the moment you decide to restore, not from when you launch `restic`. Include preparing the machine, finding the password, reading your own notes and pulling an image you no longer had. Note the phases separately and you will know which one to shorten.

Leave in writing what you restored, from which snapshot, the two times and everything that was missing, with the action to fix it. Then destroy the machine: a copy with real data forgotten on a test VM is another problem.

Next time pick another service, the one that would hurt most to lose among those left.

## Where to go next

The [full restore drill page](https://docs.frikiteam.es/en/doc/backups/restore_drill/) covers Borg, whole machines from PBS and a timer that verifies every week. To be warned if that verification stops running, a push monitor in [Uptime Kuma](../monitoring/uptime_kuma.md) does the job.

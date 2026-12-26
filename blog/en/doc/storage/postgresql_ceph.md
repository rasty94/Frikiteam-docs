---
title: "PostgreSQL on Ceph RBD: measure fsync before you move the database"
description: "Every commit waits for the WAL to reach disk, and on Ceph that disk is across the network. How to measure it, what you can relax and how to avoid a useless snapshot."
updated: 2026-12-26
---

You have a working Ceph cluster, someone suggests putting the database on it, and the idea sounds good: a volume that survives a dead disk or a dead node. The catch shows up later, when small inserts run slower than on the old server with its local SSD.

The cause is usually the commit. PostgreSQL does not consider a transaction done until its WAL is safely written, and on Ceph that means sending the write over the network and waiting for the replicas. The size of the cluster does not matter: a session that commits one at a time moves at the pace of that round trip.

## The number first

PostgreSQL ships a tool for this, [`pg_test_fsync`](https://www.postgresql.org/docs/current/pgtestfsync.html), which tells you how long each flush to disk takes. Mount a test RBD volume, run it there, and run it again on the disk you use today. On Debian and derivatives it sits with the rest of the server binaries:

```bash
# Change 17 to your version. It writes a test file at the path you give it.
sudo -u postgres /usr/lib/postgresql/17/bin/pg_test_fsync -f /ruta/en/el/volumen/prueba
```

Look at the microseconds per operation for `fdatasync`, the usual method on Linux. I will not give you a "good" figure: it depends on your disks and your network. What matters is the gap with what you have now and whether your application can afford it.

If the gap is large and the workload is many tiny transactions in series, I would stay with local disks and [PostgreSQL replication](../databases/postgresql_ha.md). Ceph pays off when what you want is to start the database on another node with its data, and the latency fits.

## What you can relax and what you cannot

There is one honest setting for more speed: [`synchronous_commit = off`](https://www.postgresql.org/docs/current/wal-async-commit.html). The commit returns before the WAL is on disk. If the server crashes you lose the last confirmed transactions, but the database stays consistent. You can set it only in the sessions that tolerate it, such as metrics ingestion, and leave payments as they were:

```sql
SET synchronous_commit TO OFF;
```

`fsync = off` is a different story. There you are risking the whole database. Leave it alone.

## Data and WAL in the same image

It is tempting to create one RBD image for data and another, in a faster pool, for the WAL. The problem comes with copies: an RBD snapshot is atomic within one image, and two snapshots taken one after the other are not a picture of the same instant. The [PostgreSQL documentation](https://www.postgresql.org/docs/current/backup-file.html) itself warns that with data and WAL on separate volumes a snapshot may not be usable.

With everything in one image, the snapshot is like pulling the plug: on restore, PostgreSQL replays the WAL and starts. These commands have not been tested on a machine; they come from the documentation:

```bash
# The CHECKPOINT beforehand shortens recovery on restore
sudo -u postgres psql -c "CHECKPOINT;"
rbd snap create pg_data/postgres_data@antes_del_cambio
```

That snapshot lives in the same pool as the volume. To make it a backup you have to get it out of there, with `rbd export` or, better for most people, with `pg_basebackup` to somewhere else. And until you have restored it once, do not count on it.

## Two things that confuse people

Ceph replicates blocks, not databases. If the PostgreSQL node dies the data is still there, but someone has to map the image on another machine and start the service, after making sure the first one is really off.

And many RBD settings that circulate online (the cache, the QoS limits with `rbd config`) belong to librbd, the library virtual machines use. If you map the volume on Linux with `rbd map`, the kernel client is in charge and they do not apply.

Also give the database node a Ceph user that can only use its own pools. The `client.admin` key has no business there.

## Where to go next

- [PostgreSQL on Ceph, step by step](https://docs.frikiteam.es/en/doc/storage/postgresql_ceph/), with the pool, the user, the image and the backup script
- [PostgreSQL high availability](../databases/postgresql_ha.md), if what you want is another node taking over

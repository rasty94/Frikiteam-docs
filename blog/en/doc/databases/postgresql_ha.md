---
title: "PostgreSQL high availability: what happens when the primary dies"
description: "Patroni, etcd and HAProxy explained by what they have to do when a node goes down, and the tests that tell you whether your cluster really fails over."
updated: 2026-12-31
---

You have a PostgreSQL with its replica and you feel covered. One night the primary stops answering. The replica has the data, but it is still read-only, the application is still pointing at the dead node's IP and someone has to decide at four in the morning whether it is really dead.

Having a replica is having a copy. High availability means three things happen on their own: a new primary is chosen, clients find out and the old node does not come back writing by itself. The third one is what causes disasters. I have been through real failovers: they worked, although some were troublesome.

## Who decides

[Patroni](https://patroni.readthedocs.io/) runs next to each PostgreSQL and does not decide on its own who is in charge. It uses a consensus store, usually etcd, as referee. The primary keeps a key there that expires; while it renews it, it is the leader. If it stops, the key expires and a replica takes it.

With three etcd nodes, only the side of the network that sees two can elect a leader. The node left isolated cannot renew its key and demotes itself. That is why etcd runs on an odd number of nodes and, if you can, on machines other than the PostgreSQL ones.

The piece of `patroni.yml` that sets the behaviour is small:

```yaml
bootstrap:
  dcs:
    ttl: 30
    loop_wait: 10
    retry_timeout: 10
    maximum_lag_on_failover: 1048576
    synchronous_mode: true
    postgresql:
      use_pg_rewind: true
      parameters:
        max_slot_wal_keep_size: 64GB
        wal_log_hints: "on"

watchdog:
  mode: required
  device: /dev/watchdog
```

The first three set how long it takes to notice, and it pays to respect the rule in the [documentation](https://patroni.readthedocs.io/en/latest/dynamic_configuration.html): `loop_wait + 2 * retry_timeout <= ttl`. Lowering them speeds up failover and also false alarms. `maximum_lag_on_failover` is how much data you accept losing, in bytes of WAL: a replica further behind cannot be promoted.

The `bootstrap.dcs` block is only read when the cluster is created. After that you change it with `patronictl edit-config`.

## The data you cannot lose

With asynchronous replication, the primary confirms the `COMMIT` without waiting for anyone, and whatever has not reached the replica is lost if it dies. With `synchronous_mode`, Patroni makes it wait for a replica. You pay a network round trip on every write, and how much that hurts depends on your network, so measure it with `pgbench`. If no healthy replica is left, Patroni goes back to asynchronous rather than blocking writes, unless you turn on strict mode.

`max_slot_wal_keep_size` prevents another disaster: a downed replica can make the primary keep WAL until the disk is full. With the limit, you sacrifice the replica and save the primary.

The watchdog covers the worst case, a hung Patroni with PostgreSQL still accepting writes. The device reboots the machine. With `required`, a node without a watchdog cannot become leader. If you use `softdog`, remember it is software: a locked-up kernel does not run it.

## Letting the application know

If your connection string holds a node's IP, none of the above helps. Put HAProxy in front and ask Patroni's API, which answers 200 on `/primary` only on the leader:

```haproxy
listen postgres_write
    bind *:5432
    mode tcp
    option httpchk GET /primary
    http-check expect status 200
    default-server inter 3s fall 3 rise 2 on-marked-down shutdown-sessions
    server node1 10.0.0.11:5432 check port 8008
    server node2 10.0.0.12:5432 check port 8008
    server node3 10.0.0.13:5432 check port 8008
```

Do not remove `on-marked-down shutdown-sessions`. Without it, connections open against the old primary stay alive after failover. And HAProxy cannot be single either: two instances with a virtual IP, or your provider's load balancer.

If you are already on Kubernetes, look at [CloudNativePG](https://cloudnative-pg.io/documentation/) before building all this. It uses the cluster API as referee and gives you a Service that always points at the primary.

## Breaking it on purpose

Until you have seen it fail over, all you have is a configuration. Do this in pre-production, from mildest to harshest. First a planned change:

```bash
patronictl -c /etc/patroni/patroni.yml switchover pg-production
```

Then kill Patroni with PostgreSQL alive and check that the watchdog reboots the node:

```bash
# Without --kill-whom=main the signal also reaches PostgreSQL (on systemd older than 252, --kill-who)
sudo systemctl kill --kill-whom=main -s SIGKILL patroni
```

And finally isolate the primary from the network without powering it off. If at any moment two nodes answer 200 on `/primary`, you have two databases diverging and it has to be fixed before production.

Time it from the moment you break things until the application writes again. That figure, retries and pool included, is your real downtime.

One last thing. Before any maintenance that restarts PostgreSQL, `patronictl pause`, and `resume` when you finish. And none of this is a backup: a `DELETE` without `WHERE` replicates to all three nodes as faithfully as everything else.

## To go further

The full configuration, PgBouncer, the monitoring queries and the test ladder are in the [full documentation page](https://docs.frikiteam.es/en/doc/databases/postgresql_ha/). For what HA does not cover, [Secure Backup](../cybersecurity/backup_seguro.md).

Rehearse the configuration with the tests above before trusting it.

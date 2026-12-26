---
title: "Redis on your server: don't lose data, don't eat the RAM, don't leave it open"
description: "Volume, persistence, memory limit, password and port: what to decide before you leave a Redis running."
updated: 2026-12-26
---

One `docker run redis` and the application flies. Weeks later you restart the container and all your users' sessions are gone. Or the process dies one night because it ran out of memory. Or you find that port 6379 answers anyone.

All three are avoided with a handful of lines. The point is knowing what you are asking Redis to do, because almost everything else follows from that.

## Cache or data

If it only holds results you can compute again, you can afford to lose them all. If it holds sessions or a task queue, you can't. Decide now, because it changes two settings.

The first is persistence. Redis lives in memory and can write to disk in two ways: RDB takes a snapshot every so often, and AOF records every write and, in its usual mode, loses at most the last second. For data that matters, turn on AOF. For a cache you can switch both off and start empty.

The second is what to do when it fills up. With `allkeys-lru`, Redis throws out what has gone unused the longest, which is what you want in a cache. With `noeviction` it rejects new writes and gives you an error, which is far better than losing a queued job without noticing.

## The compose file

This one is meant for sessions or queues:

```yaml
services:
  redis:
    image: redis:8.2-alpine
    restart: unless-stopped
    command:
      - redis-server
      - --appendonly
      - "yes"
      - --maxmemory
      - 512mb
      - --maxmemory-policy
      - noeviction
      - --requirepass
      - ${REDIS_PASSWORD:?REDIS_PASSWORD is missing}
    environment:
      REDISCLI_AUTH: ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD-SHELL", "redis-cli ping | grep PONG"]
      interval: 10s

volumes:
  redis_data:
```

The password goes in a `.env` next to the file, with `600` permissions. `REDISCLI_AUTH` makes `redis-cli` use it without you typing it in each command, where it would stay in the history.

`maxmemory` has to sit comfortably below the RAM you have. To save in the background Redis duplicates part of the memory, and if there is no room, the kernel kills it. On the host it is also worth setting `vm.overcommit_memory=1`.

Notice what is missing: there is no `ports`. If your application is in the same compose file, it reaches Redis by the name `redis` and nothing needs publishing. If it lives on another machine, publish only on the private IP, such as `"10.0.0.5:6379:6379"`. Careful, because a port published by Docker [skips the host firewall's usual rules](https://docs.docker.com/engine/network/packet-filtering-firewalls/). And traffic is not encrypted: across networks you don't control, add TLS or a VPN.

## One user per application

The single password opens everything, including wiping the whole database. With ACLs you can give each application only what is its own:

```bash
docker compose exec redis redis-cli \
  ACL SETUSER app on '>otra-clave-larga' '~app:*' +@read +@write +@connection -@dangerous
```

That user reads and writes the keys starting with `app:` and cannot run `FLUSHALL`, `CONFIG` or `KEYS`. Created this way, it disappears on restart; to keep it you have to declare it in the configuration file or in an [`aclfile`](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/).

## Persisting is not a backup

AOF protects you from a restart. It does not protect you from a deletion or a broken disk. For that, ask for a snapshot and get it off the machine:

```bash
docker compose exec redis redis-cli BGSAVE
docker compose exec redis redis-cli LASTSAVE
docker compose cp redis:/data/dump.rdb ./redis-$(date +%F).rdb
```

`BGSAVE` works in the background, so wait for the `LASTSAVE` number to change before copying.

Restoring has a trap. With AOF enabled, Redis loads the AOF and ignores the `dump.rdb` you just put in place, and you may start with an empty database. To restore, set `appendonly` to `"no"` in the compose file, start, check the data is there and enable it with `CONFIG SET appendonly yes`. Then put the file back to `"yes"`.

## If the license worries you

Redis has changed license more than once and since version 8 [offers AGPLv3 among its options](https://redis.io/legal/licenses/). If you want a BSD license, the alternative is Valkey, which speaks the same protocol. Choose before you have data: Valkey [cannot read the files of Redis 7.4 or later](https://valkey.io/topics/migration/), so switching later means migrating the data some other way.

The compose file is checked against the documentation and has not been brought up; before trusting it with anything, restart it and see that your keys are still there.

## Where to go next

The [full Redis page](https://docs.frikiteam.es/en/doc/databases/redis/) has the diagnostic commands, the eviction policies and the Quadlet version. To encrypt backups and get them off site, see [secure backup](../cybersecurity/backup_seguro.md).

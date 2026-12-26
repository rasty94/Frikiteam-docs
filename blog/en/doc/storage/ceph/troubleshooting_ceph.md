---
title: "Ceph in HEALTH_WARN: where to look before touching anything"
description: "A down OSD, a cluster filling up or slow operations. How to tell which it is, what to do in each case and what not to do in a hurry."
updated: 2026-12-26
---

You go to look at the storage for something else and there it is: `HEALTH_WARN`. The machines are still running, for now, and the temptation is to restart whatever shows up in red and see if it goes away.

Before touching anything, read what it's actually saying:

```bash
ceph -s
ceph health detail
ceph osd tree
```

`ceph -s` is the headline and `ceph health detail` the story: which check fired, on which OSD and with how many placement groups (PGs) affected. A PG is the bundle in which Ceph distributes and replicates data. If they're `active` but `degraded`, reads and writes carry on with fewer copies than there should be. If any isn't `active`, clients are waiting and that goes first.

Nearly everything you'll run into falls into one of these three cases.

## A down OSD

```bash
ceph osd tree down
cephadm ls                      # on the OSD node: which daemons there are
cephadm logs --name osd.5       # on that node: why it died
smartctl -a /dev/sdb
```

Three situations need telling apart here. If the daemon crashed and the disk is healthy, `ceph orch daemon restart osd.5` and watch that it doesn't go down again. If all the OSDs on a node drop at once, don't look at disks: look at that node and its network. And if SMART shows reallocated or pending sectors, the disk gets replaced.

To replace it, order matters:

```bash
ceph osd out 5
while ! ceph osd safe-to-destroy osd.5; do sleep 60; done
ceph orch osd rm 5 --replace    # keeps the ID for the new disk
ceph orch osd rm status         # wait for it to finish before pulling the disk
```

The `safe-to-destroy` loop is what keeps you from losing data: you don't go on until Ceph confirms that what was on that OSD is already copied elsewhere. Purging an OSD right after marking it `out` is betting that no other disk fails in the meantime. The full procedure, including adding the new disk, is in the [cephadm documentation](https://docs.ceph.com/en/latest/cephadm/services/osd/#replacing-an-osd).

If what you're going to do is power off a node for a while for maintenance, `ceph osd set noout` stops Ceph from starting to move data, and `ceph osd unset noout` puts things back. Don't forget the second one.

## It's filling up

```bash
ceph osd df tree
ceph df
ceph balancer status
```

A `nearfull` warning is just that, a warning. The serious problem arrives with `full`: the cluster [stops accepting writes](https://docs.ceph.com/en/latest/rados/operations/health-checks/#osd-full). A single OSD reaching the limit is enough, so look at the per-OSD usage column and not just the total.

If some are much fuller than others, check the balancer is on. If they're all full, it's time to delete (old snapshots are usually good candidates) or add disks. Raising the thresholds with `ceph osd set-full-ratio` is good for getting writes back just long enough to do one of the two, and I wouldn't use it for anything else.

## Slow operations

```bash
ceph osd perf
ceph daemon osd.5 dump_historic_slow_ops
```

The second command runs on the node where that OSD lives (inside `cephadm shell` or by entering its container). If the slow operations always point to the same OSD, suspect its disk. If they're spread out and coincide across nodes, check the network with `iperf3` and whether a recovery or a scrub is running and competing with clients.

## What I wouldn't do in a hurry

Delete a pool, use `--force` or touch the monmap because you've lost quorum. None of the three is easy to undo, and the last one calls for copying the monitor store first and reading slowly. Change one thing, wait to see what `ceph -s` says and write down what you did.

Not tested on a broken cluster: the procedure is checked against the Ceph documentation and assumes a cephadm installation.

## Keep going

- [Ceph troubleshooting in the docs](https://docs.frikiteam.es/en/doc/storage/ceph/troubleshooting_ceph/), with stuck PGs, pools, RBD images and monitors
- [Ceph: tuning and capacity](ceph_tuning.md), so you don't fill it up again

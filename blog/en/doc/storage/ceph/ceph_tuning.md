---
title: "How full a Ceph cluster can get before it stops writing"
description: "Usable capacity is not the sum of the disks divided by three. The nearfull and full thresholds, room to rebuild a node, and the OSD that fills up before the rest."
updated: 2026-12-26
---

You add up the disks, divide by three replicas and promise that capacity. Months later the cluster is at 80% on average, one OSD crosses the threshold and writes stop, with terabytes free on the others.

Ceph deliberately does not let a disk fill to the end, because an OSD with no space left is very hard to recover. It has [three warnings](https://docs.ceph.com/en/latest/rados/operations/health-checks/), by default at 85, 90 and 95%. At `nearfull` it warns. At `backfillfull` it stops moving data onto that OSD, rebuilding included. At `full` it blocks writes.

## The fullest OSD is in charge

The thresholds are measured disk by disk, not on the average. So the first thing I would look at, before the total, is the distribution:

```bash
ceph osd df tree        # %USE and VAR columns: find the outlier
ceph balancer status    # the balancer should be active
ceph df                 # what is left per pool
```

The balancer evens out usage by moving placement groups (PGs). With disks of very different sizes or too few PGs the spread is worse, and that leading OSD is your real capacity.

## Leave room for what is going to break

When a disk or a node dies, Ceph rebuilds the lost copies in the space that remains. That space has to be free beforehand.

Do the sums with your design. With four equal nodes, three copies and PGs spread by node, when one goes down the other three absorb its share: usage is multiplied by 4/3. To stay below 85% afterwards you cannot be above 64% before. With five nodes, 68%. These are sums on a perfect spread, so stay under them.

With three nodes and three copies it is different. If a node goes down there is no fourth place for the third copy, and the cluster stays degraded until it comes back. But if what dies is a single disk, its data goes to the other disks **in the same node**. With two disks per machine, the survivor has to take twice as much. With more, smaller disks, the blow spreads better.

## When it is already almost full

The good way out is adding disks or deleting data. Careful with the second: on an RBD image, deleting files inside the machine does not give space back unless the `discard` gets through, so enable discard and run `fstrim`.

```bash
rbd du <pool>/<imagen>   # what it really uses
sudo fstrim -v /punto/de/montaje   # inside the client
```

Raising the `full` ratio exists as an emergency move so you can delete things, very carefully and putting it back afterwards. As a way of gaining capacity it is asking for disaster with a smaller margin.

Going down from three replicas to two also frees space, and you pay for it with the chance that a second failure during rebuild takes data with it. I would not do it with anything that matters.

Adding capacity means rebalancing, which competes with your clients for disk and network. Add in batches and during quiet hours.

## What I would set up from day one

An alert of your own well before 85%, worked out with the sums above. `nearfull` arrives when the room to rebuild may already be gone.

The commands in this article have not been tested on a machine: they are checked against the documentation, and the reserve percentages are arithmetic on the default values. Check your cluster's with `ceph osd dump | grep ratio`.

## Where to go next

- [Ceph: tuning and capacity](https://docs.frikiteam.es/en/doc/storage/ceph/ceph_tuning/), with pools, BlueStore, network and fio tests
- [Where to look on a HEALTH_WARN](troubleshooting_ceph.md)

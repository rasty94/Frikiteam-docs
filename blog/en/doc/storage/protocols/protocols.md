---
title: "iSCSI, NFS, SMB, RBD or S3: choosing without looking only at capacity"
description: "Which storage protocol fits each workload and how to measure it with fio before deciding, without trusting averages."
updated: 2026-12-26
---

The volume has plenty of space and the price per terabyte added up. Then the database arrives, every write takes longer than it should and the nightly backups fill the link. Capacity was the easiest figure to compare and the one that said the least.

Before picking a protocol you need to know two things: what your application expects to find on the other end, and which number will hurt first.

## Block, files or objects

With **iSCSI** and with **RBD**, Ceph's native block device, the machine gets a disk. It puts the filesystem on it and controls the queues. It's what I would choose for virtual machines and databases. iSCSI fits if you already have an array, ideally reached through two paths (multipath). RBD fits if you already run a Ceph cluster; building one just for this is a lot of work.

With **NFS** and **SMB** you get shared files that several machines can open at once. For Linux applications, or containers that need to write to the same volume, NFS 4.1. For Windows desktops, user profiles or anything that relies on Windows permissions (ACLs), SMB, with whatever signing or encryption your policy asks for.

**S3** is not a disk. You store and read whole objects over HTTP, which is why it works well for backups and unstructured data, and badly for anything that keeps rewriting small pieces of a file.

In Kubernetes the split is the same: [a block volume](../kubernetes_csi.md) for the pod that writes alone, such as a database, and NFS or SMB when several pods share.

## Three numbers that say different things

IOPS count operations per second. Throughput is megabytes per second. Latency is how long each operation takes. A backup lives on throughput; a database, on the latency of many small operations.

For latency, look at percentiles. A comfortable average can hide that one request in a hundred (p99) takes far longer, and those are the ones your user notices.

## Measure before deciding

`fio` generates whatever load you describe. Run it from a client, against the mounted volume, which is where the application will live. This profile mixes random 4 KB reads and writes:

```bash
cd /mnt/test-volume
fio --name=randrw --ioengine=libaio --direct=1 --rw=randrw --bs=4k --size=1G \
  --numjobs=4 --runtime=60 --time_based --iodepth=32 --group_reporting
```

And this one, sequential reads in 1 MB blocks, to see how much bandwidth there is:

```bash
fio --name=seqread --ioengine=libaio --direct=1 --rw=read --bs=1M --size=10G \
  --numjobs=1 --runtime=60 --time_based --group_reporting
```

> Run them like this, in an empty directory. If you point `--filename` at a block device and the test writes, you erase whatever was on it.

The first one keeps 128 operations in flight (4 processes times an [`iodepth`](https://fio.readthedocs.io/en/latest/fio_doc.html) of 32). It shows how far the system goes, but the latency you get is that of a system under pressure. To see how long a single operation takes, run it again with `--numjobs=1 --iodepth=1`. The gap between the two measurements tells you a lot about how it will behave when clients pile up.

## What skews the test

One client doesn't represent ten. Run the test from several at once if production will have several. Watch the network while it runs, and measure its ceiling separately with `iperf`: a slow NFS is sometimes a saturated link or a wrong MTU. And keep an eye on client and server CPU, which can be the bottleneck too.

Once you have the numbers, leave headroom. 30% above your IOPS and bandwidth peak is a reasonable starting point, not a law. If several workloads share an array or cluster, a QoS limit keeps the nightly backup from eating the database.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Read next

The `fio` profiles explained one by one are in [the fio example](examples/fio_example.md). NFS versions, the job file and Kubernetes tuning are on the [full documentation page](https://docs.frikiteam.es/en/doc/storage/protocols/protocols/).

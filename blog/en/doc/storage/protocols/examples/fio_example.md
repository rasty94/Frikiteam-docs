---
title: "How fast your disk really is: two fio tests and how to read them"
description: "Why the dd number misleads, a fio file to measure database and backup workloads, and what to check in the output before you believe it."
updated: 2026-12-26
---

Someone asks how fast the disk on that server is, and out comes a `dd`:

```bash
dd if=/dev/zero of=/mnt/datos/test bs=1M count=1024
```

The result is usually great. It is also nearly useless: without further options, `dd` can return while the data is still in system memory and not on the disk. And even if you fix that with `oflag=direct`, you are measuring a single thing, a sequential write with one request at a time. Your database does not work like that.

[fio](https://fio.readthedocs.io/en/latest/fio_doc.html) lets you describe the workload you care about and measure it with latency statistics.

## First, do not break anything

fio really writes. If you point `filename=` at a device such as `/dev/sdb`, you destroy whatever is on it. Use a file inside a file system where you have space to spare, and read the path twice before pressing Enter.

## The job file

Two tests answer the two usual questions: how a database will do reading small scattered blocks, and how fast you can dump a backup. Save this as `disco.fio`:

```ini
[global]
ioengine=libaio
direct=1
time_based=1
group_reporting=1
filename=/mnt/pruebas/fio.dat
size=16G

[randread-4k]
rw=randread
bs=4k
iodepth=32
numjobs=4
runtime=120
ramp_time=15

[seqwrite-1M]
rw=write
bs=1M
iodepth=16
runtime=60
ramp_time=10
```

Run them separately, because together they compete for the same disk and neither measures what it claims:

```bash
fio --section=randread-4k disco.fio
fio --section=seqwrite-1M disco.fio
```

Three lines hold everything else up. `direct=1` avoids the system cache; without it you are measuring RAM. `libaio` lets you keep several requests in flight, but on Linux it only works that way with `direct=1`. And `iodepth` multiplied by `numjobs` is the real queue: here, 128 requests at once in the first test. If you compare two machines, that figure has to be the same on both.

`ramp_time` discards the first few seconds so that start-up does not dirty the average.

## What to look at in the output

Before the figures, find `err=` on the first line of each test. If it is not 0, the result is worthless even though fio still prints statistics.

After that, it depends on the test. With 4k blocks what matters is IOPS, operations per second. With 1M blocks what matters is bandwidth. And in both, the `clat` percentiles, the time each request takes to complete.

The 99th percentile deserves more attention than the average. It means one operation in a hundred takes that long or longer, and a web page doing twenty reads to render will often run into one of them. If p99 is far from p50, something stalls now and then: the SSD's garbage collection, the network if the disk is remote, another load on the machine.

If what you want is the clean latency of the device, repeat the read with `iodepth=1` and `numjobs=1`. With a deep queue you are also measuring the wait you created yourself.

## When the number is too good

Be suspicious of two cases. The first is a freshly created thin-provisioned volume: blocks that have never been written return zeros without touching the disk, so fill it with a write before measuring reads. The second is an SSD with a fast cache: a minute of writing can fit entirely inside it. For sustained random writes, which is the hard test, extend `runtime` to five minutes.

Repeat each measurement three times and note the spread. Keep the `disco.fio` file next to the results, with the fio and kernel versions. In six months you will want to repeat exactly the same test, and that is the only comparison that means anything. Vendor figures are measured with a different queue and a different method.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## To go further

The four full profiles, JSON output and the NFS versus iSCSI comparison are in the [full documentation page](https://docs.frikiteam.es/en/doc/storage/protocols/examples/fio_example/). If the disk reaches you over the network, review [storage protocols and metrics](../protocols.md) first.

---
title: "Volumes in Kubernetes: Rook, Longhorn or OpenEBS depending on who replicates the data"
description: "Before installing a CSI driver, check whether your application already replicates, whether you need RWX and whether there is a Ceph or an array around. That nearly makes the choice for you."
updated: 2026-12-26
---

A pod dies, Kubernetes brings it up on another node and the database starts empty, or does not start because its disk stayed on the previous machine. For the volume to follow the pod you need storage behind a CSI driver, and when you look for one you find twenty-row tables comparing Rook, Longhorn and OpenEBS.

I would start with other questions, because they rule options out before you look at any benchmark.

## Do you already have storage?

If there is an array or a Ceph cluster running outside Kubernetes, use it with its driver: the vendor's or `ceph-csi`. Adding another replication layer on top of an array is paying twice for the same thing.

## Does the application already replicate?

A PostgreSQL with replicas, Kafka or Elasticsearch already keep several copies. That is where a **local** volume without replication fits, such as [OpenEBS LocalPV LVM](https://github.com/openebs/lvm-localpv): your disk's latency and no network in between. The price is clear: if the node dies that volume goes with it, and it is the application that recovers from another replica.

With local volumes the StorageClass needs `WaitForFirstConsumer`. Without it the volume may be created on one node while the pod lands on another, and it stays `Pending`:

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: openebs-lvm-local
provisioner: local.csi.openebs.io
parameters:
  storage: "lvm"
  volgroup: vg-data
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
```

Not tested on a cluster; it follows the driver's documentation. The `vg-data` volume group has to exist on every node.

## If it does not replicate, the storage does

For an application that knows nothing about copies, you need the volume to exist on several nodes.

**Longhorn** is what I would put on a small cluster: it installs with Helm, has a UI and built-in backups to S3 or NFS. It needs `open-iscsi` on every node.

**Rook with Ceph** makes sense if you also need a real shared file system or S3 objects, or the cluster is going to be large. You end up with a Ceph that someone has to know how to run, with its [capacity thresholds](ceph/ceph_tuning.md) and its warnings.

**OpenEBS Mayastor** aims at low latency with NVMe and a fast network, and requires hugepages on the nodes. Without that clear requirement, I would not pick it.

RWX, several nodes writing at once, narrows the list further: CephFS gives it natively and Longhorn through NFS. And beware of the name `ReadWriteOnce`: it means one node, not one pod. If you want a single pod, there is `ReadWriteOncePod`.

## What none of them solves alone

The volume snapshot lives in the same storage as the volume. You need a copy elsewhere, for instance with [Velero moving the data to a bucket](../backups/kubernetes_backup.md). If you go that way with LocalPV LVM, read the small print first: the driver does not restore from a snapshot on thick volumes.

A node failure also has to be rehearsed. Kubernetes does not know whether the machine is dead or just unreachable, and the volume can stay attached. Do not force-delete pods without confirming the node is powered off, or two processes may end up writing to the same disk.

## My short rule

Whatever already exists, first. If the application replicates, a local volume. If not, Longhorn unless you need something only Ceph gives you. Then measure with `fio` inside a pod on the volume you are going to use; other people's figures come from other hardware.

## Where to go next

- [Kubernetes storage: the full comparison](https://docs.frikiteam.es/en/doc/storage/kubernetes_csi/), with StorageClasses, snapshots and troubleshooting
- [Kubernetes backup with Velero and etcd](../backups/kubernetes_backup.md)

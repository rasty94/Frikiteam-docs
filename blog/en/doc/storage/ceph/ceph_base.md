---
title: "Your first Ceph cluster: three servers, cephadm and what each piece does"
description: "What MON, OSD and MGR are, what Ceph asks of the machines, and how to bring up a cluster with cephadm without it grabbing a disk you did not mean to give it."
updated: 2026-12-26
---

You have three servers with spare disks and you want them to work as one storage system, where losing a disk or a whole machine does not mean losing data. Ceph does that, and serves it as a block device, as a file system or as S3-style objects.

In return it asks you to understand who does what. There are only a few pieces and it helps to know them before typing anything, because the error messages talk about them.

## The pieces

Each data disk is managed by an **OSD** daemon, which stores data, replicates it and rebuilds it when something fails. The **monitors** (MON) keep the cluster map and agree on it among themselves; that is why you deploy an odd number and need several alive to have a majority. The **manager** (MGR) handles metrics, the dashboard and orchestration. And if you are going to use CephFS, you also need a metadata server, the **MDS**.

Data lives in pools, and for each pool you decide how many copies you want. The usual is three, on three different machines: out of every 3 TB raw you get at most 1 TB usable.

## Before installing

The [cephadm guide](https://docs.ceph.com/en/latest/cephadm/install/) asks for Python 3.9 or later (for Umbrella), Podman or Docker, LVM2, synchronized time and empty disks. Three machines at least, so the three copies have somewhere to go.

As of 26 December 2026 the supported series are Umbrella (21.2) and Tentacle (20.2). If you are following a tutorial that installs Reef, bear in mind that [it went end of life in March](https://docs.ceph.com/en/latest/releases/).

## Bringing up the cluster

The commands follow the official documentation and have not been tested on a machine. On the first node:

```bash
curl --fail --silent --show-error --remote-name --location https://download.ceph.com/rpm-21.2.2/el9/noarch/cephadm
chmod +x cephadm
sudo ./cephadm bootstrap --mon-ip <IP_DEL_PRIMER_NODO>
```

The path says `el9`, but that file also works on other distributions. `bootstrap` leaves one monitor and one manager running.

The other two nodes are added afterwards. Ceph drives them over SSH, so first you copy the cluster's public key to them:

```bash
ssh-copy-id -f -i /etc/ceph/ceph.pub root@nodo2
sudo ./cephadm shell          # the ceph commands are available inside
ceph orch host add nodo2 <IP_DE_NODO2>
```

Repeat it for the third one.

## The step that deserves a pause

What is left is turning the disks into OSDs. One command takes all of them, and before running it, ask what it would do:

```bash
ceph orch apply osd --all-available-devices --dry-run
```

Read the list. If there is a disk you were keeping for something else, stop. And remember that without `--dry-run` the command is not a one-off: it leaves a service active that will also take any empty disk you plug in later.

```bash
ceph orch apply osd --all-available-devices
ceph -s
```

In `ceph -s` look for `HEALTH_OK`, the three monitors in quorum and as many OSDs `up` and `in` as disks you handed over. If you see something else, [where to look on a HEALTH_WARN](troubleshooting_ceph.md) saves you from guessing.

Before putting data that matters on it, power off a node and watch what happens. With three machines the cluster should keep serving, but it has nowhere to rebuild the third copy until the node comes back. Better to find that out this way than on a Tuesday night.

## Where to go next

- [Ceph: basic guide](https://docs.frikiteam.es/en/doc/storage/ceph/ceph_base/), with the architecture and the steps
- [How full a Ceph cluster can get](ceph_tuning.md), before handing capacity to anyone

---
title: "ZFS or LVM on your node: which to pick and what to watch so you keep your VMs"
description: "The decision the Proxmox installer asks of you, with what each option gives, how it breaks and the commands to find out in time."
updated: 2026-12-26
---

You are installing Proxmox, you reach the disk screen and it asks you to choose: ext4, XFS, ZFS. If you accept the default, you end up with a `local-lvm` you do not remember creating. If you pick ZFS, up comes an `ashift` you had never heard of.

It is worth stopping for five minutes, because changing your mind later means wiping the disk.

## What each one gives you

LVM gathers disks into a group and hands out volumes from it that you can grow while in use. The installer with ext4 also creates a *thin pool*: each VM disk takes only what it has written, and snapshots are fast and cheap.

ZFS is a volume manager and a file system at once, and adds something LVM with ext4 lacks: it stores a checksum of the data and verifies it on read. With two mirrored disks, if one returns garbage, ZFS detects it and repairs it from the other copy. The price is RAM, because it uses some as a cache.

If you have two identical disks and memory to spare, I would pick a ZFS mirror. With a single disk, little RAM or a hardware RAID controller, LVM-thin. I would not put ZFS on top of a RAID controller, since it needs to see the disks one by one to be able to repair.

In neither case are snapshots backups. They live on the same disk as the data and go with it.

## With LVM, watch the pool

The thin pool lets you promise more space than there is. Two 300 GB virtual disks fit in a 500 GB pool until the machines actually write.

When it fills up, you do not get a friendly warning. The VMs start throwing I/O errors and some file system may get corrupted. Besides the data space there is a metadata space that can also run out, so look at both:

```bash
lvs -a -o lv_name,lv_size,data_percent,metadata_percent
```

Set an alert before 80 %. And bear in mind that deleting files inside a VM does not return space to the pool unless discards are sent: an occasional `fstrim -a` sorts it out.

## With ZFS, three decisions

The first is `ashift`, the sector size ZFS assumes. `12` means 4 KiB, it is right for almost every current disk and it cannot be changed later.

The second is to create the pool with the paths under `/dev/disk/by-id/`, because `/dev/sda` names can change from one boot to the next:

```bash
zpool create -o ashift=12 tank mirror \
  /dev/disk/by-id/ata-DISK_A /dev/disk/by-id/ata-DISK_B
zfs set compression=lz4 tank
```

The third is memory. The ZFS cache, the ARC, takes what it is given and then `free` seems to say nothing is left. It lets go when needed, but on a node with VMs it is wise to cap it. The value is in bytes; this one is 4 GiB:

```bash
echo "options zfs zfs_arc_max=4294967296" > /etc/modprobe.d/zfs.conf
update-initramfs -u -k all   # if root is on ZFS
```

It applies on reboot. There is no figure that suits everyone: check with `arc_summary` how much you have and how often it hits.

Take care when expanding too. Adding another mirror with `zpool add` is easy. Growing a raidz one disk at a time is only possible from [OpenZFS 2.3](https://github.com/openzfs/zfs/releases/tag/zfs-2.3.0), so check `zfs version` before counting on it. And if `zpool add` complains when you add a lone disk next to a mirror, do not force it with `-f`: the whole pool would end up hanging on that disk.

## Finding out in time

These two commands, in cron or in your monitoring, cover almost every scare:

```bash
zpool status -x
smartctl -H /dev/sda
```

The first says the pools are healthy or shows which one is not. A periodic `zpool scrub` is also worthwhile: it rereads everything and repairs what has degraded before you need it.

If `DEGRADED` shows up, you still have your data, but with no safety net. Identify the disk in `zpool status`, swap it and run `zpool replace` with the pool, the old disk and the new one.

## Getting the copy off the box

The best thing ZFS does for a good night's sleep is `send`. It takes a snapshot and rebuilds it on another machine. The `-r` and `-R` include the datasets and disks hanging underneath, which is usually where your VMs are:

```bash
zfs snapshot -r tank/vms@monday
zfs send -R tank/vms@monday | ssh nas zfs receive reserva/vms
```

With LVM you have to build that copy separately, for example with [Proxmox Backup Server](../backups/pbs.md).

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Where to go next

The [ZFS and LVM page in the documentation](https://docs.frikiteam.es/en/doc/storage/zfs_lvm/) has the full set of commands for both, incremental send, encryption and the failure table. To decide how many copies and where, see the [3-2-1 strategy](../backups/strategy_321.md).

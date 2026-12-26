---
title: "Before migrating a VM to Proxmox: what to check while the source is still on"
description: "Virtio drivers, CPU type, LXC containers and rollback: what decides whether the machine boots on the other side."
updated: 2026-12-26
---

You copy the disk, create the VM in Proxmox, hit start and Windows answers with an `INACCESSIBLE_BOOT_DEVICE` blue screen. The source is already off and the maintenance window is running.

A migration looks like a file copy and is really a hardware change. Almost everything that can go wrong can be seen beforehand, while the original machine is still serving.

## Making sure it finds its disk

Windows does not ship the virtio drivers, which are the devices Proxmox offers so that disk and network perform well. Install them on the original VM, before shutting it down, with the `virtio-win-guest-tools` installer from the [driver ISO](https://pve.proxmox.com/wiki/Windows_VirtIO_Drivers). Windows keeps them even though there is no virtio hardware yet.

If you already shut it down, there is a way out. Boot it in Proxmox with the system disk on SATA and add a second small disk on SCSI so Windows loads the driver. Then shut down, move the system disk to `scsi0` and you are done.

```bash
qm set 140 --sata0 local-lvm:vm-140-disk-0 --boot order=sata0
qm set 140 --scsihw virtio-scsi-single --scsi1 local-lvm:1
```

On Linux the risk is the initramfs: without the virtio modules it cannot find the root filesystem. Regenerate it before migrating.

```bash
# Debian/Ubuntu
update-initramfs -u -k all
# RHEL/Rocky/Alma
dracut --regenerate-all --force
```

Also look at two things that only show up on first boot. If `/etc/fstab` mounts by `/dev/sda1`, switch to UUIDs. And the network interface may be renamed (from `ens192` to `ens18`, for instance), leaving the static IP orphaned. Keep the Proxmox console at hand.

## Coming from VMware

Proxmox has an [ESXi importer](https://pve.proxmox.com/wiki/Migrate_to_Proxmox_VE) in its own interface, added as one more storage. That is where I would start. It does not import encrypted disks and is considerably slower with snapshots, so consolidate and decrypt first.

You can also do it by hand. Copy the VMDK descriptor along with its `-flat.vmdk`, create the VM without a disk and import it:

```bash
mkdir -p /var/lib/vz/import
scp 'user@esxi:/vmfs/volumes/datastore1/vm/vm*.vmdk' /var/lib/vz/import/
qm create 120 --name migrated-app --memory 8192 --cores 4 \
  --net0 virtio,bridge=vmbr0 --scsihw virtio-scsi-single --ostype l26
qm disk import 120 /var/lib/vz/import/vm.vmdk local-lvm
qm set 120 --scsi0 local-lvm:vm-120-disk-0 --boot order=scsi0
```

That example is for Linux. If you come from Hyper-V and the machine is Generation 2, it boots via UEFI: create it with `--bios ovmf` and an EFI disk, or you will see a black screen with no further explanation.

## Between nodes of the same cluster

This is easier, with two traps. The first is the CPU. A VM with `cpu: host` sees the physical CPU as it is, and if the target node does not offer the same instructions, a live migration can end with a dead VM. In a cluster with different machines, set a [common model](https://pve.proxmox.com/pve-docs/qm.1.html):

```bash
qm config 100 | grep -E '^cpu'
qm set 100 --cpu x86-64-v2-AES
```

The change requires powering the VM off and on again, so do it on a quiet day and not on the day you need to drain the node.

The second trap is containers. A running LXC cannot be moved live: Proxmox shuts it down, copies it and starts it on the target. Plan for that outage.

```bash
qm migrate 100 pve2 --online    # VM, keeps serving
pct migrate 200 pve2 --restart  # container, gets restarted
```

If the disks are local, add `--with-local-disks` for the VM and work out the time first: 500 GB over a 1 GbE network is more than an hour in the best case. With ZFS you can [replicate](https://pve.proxmox.com/pve-docs/chapter-pvesr.html) ahead of time so that only the difference travels on the day. And if you can, keep migration traffic off the corosync network, because a big copy there can cost you quorum.

Check `pvecm status` before you start. Without quorum, `/etc/pve` goes read-only and nothing migrates.

## Rollback

It is a single rule: do not destroy the source. Take a backup first, shut down cleanly and leave the old machine untouched for days. Failures tend to show up with the nightly job, with the backup or on Monday. Disable its autostart, because two machines up with the same IP are worse than a failed migration.

If the service changes IP, lower the DNS TTL a few days before. And decide in advance at what time you roll back if it does not work. Without that time written down, there is always "a bit more" to try.

The best use of a free afternoon is to import a copy and boot it on an isolated network. Missing drivers show up there, with nobody waiting. When the real switch comes, check services, clock and mounts inside the guest, and outside it that backup and monitoring point at the new machine.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Where to go next

The [migration page in the documentation](https://docs.frikiteam.es/en/doc/proxmox/migration_guide/) has the requirements in detail and a table of symptoms and fixes. If you are still setting Proxmox up, start with [Proxmox VE](proxmox_base.md).

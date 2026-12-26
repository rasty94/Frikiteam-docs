---
title: "Fresh Proxmox VE install: your first VM, a container and a backup you can restore"
description: "First steps on Proxmox VE 9 with just the commands you need: update repository, virtual machine, LXC container and backup"
updated: 2026-12-26
---

You installed Proxmox VE on that spare machine, you open `https://SERVER-IP:8006`, log in as `root` and find a tree on the left, a pile of tabs and no machines. Where do you start?

I would go in this order: updates, one virtual machine, one container and one restored backup. With that you know whether the box works for you, and everything else can wait. The commands are for the 9 series, which [is at 9.3 today](https://pve.proxmox.com/wiki/Roadmap), on Debian 13.

## Before creating anything: the repository

Proxmox VE ships with the `enterprise` repository enabled, which [requires a subscription](https://pve.proxmox.com/pve-docs/pve-admin-guide.html). Without one, updates will fail. On the node, go to Updates, Repositories, disable the enterprise one and add `No-Subscription`. Proxmox warns that this repository is less tested and does not recommend it for production, so in a company, pay for the subscription. In a home lab it is the usual choice.

Then update from the same screen and reboot if a new kernel came in.

## VM or container

A virtual machine boots its own kernel. An LXC container shares the host's, uses less and starts sooner, in exchange for weaker isolation and only running Linux. For a small service of your own, a container. If you need another operating system, your own kernel modules or you are going to run something you do not trust, a VM.

## The first VM

Upload an ISO from the interface (`local` storage, ISO Images) and create the machine. The "Create VM" wizard is fine the first time. From the terminal it looks like this:

```bash
qm create 100 --name ubuntu --memory 2048 --cores 2 \
  --scsihw virtio-scsi-single --net0 virtio,bridge=vmbr0
qm set 100 --scsi0 local-lvm:32
qm set 100 --ide2 local:iso/<your-image.iso>,media=cdrom
qm set 100 --boot order='scsi0;ide2'
qm start 100
```

`100` is the ID, unique across the whole cluster. `vmbr0` is the bridge the installer creates: machines attached to it show up on your network like any other host. You follow the guest installer from the Console tab.

## The first container

Containers are not installed from an ISO, they start from a template. First update the catalogue and download one:

```bash
pveam update
pveam available --section system
pveam download local <template>
```

Copy the exact name from the list and create the container:

```bash
pct create 200 local:vztmpl/<template> \
  --hostname web --memory 512 --cores 1 \
  --rootfs local-lvm:8 \
  --net0 name=eth0,bridge=vmbr0,ip=dhcp \
  --ssh-public-keys /root/my-key.pub \
  --unprivileged 1
pct start 200
pct enter 200
```

Keep `--unprivileged 1`, which is the default on creation: `root` inside is not `root` on the host.

## The backup, before trusting anything

Snapshots are handy before touching something (`qm snapshot 100 before-upgrade`), but they live on the same disk as the machine. If the disk dies, both go. A real copy goes somewhere else: a NAS over NFS, another disk or a [Proxmox Backup Server](../backups/pbs.md).

Scheduled jobs are created in Datacenter, Backup, where you pick machines, destination, schedule and how many copies to keep. To run one by hand you use `vzdump`, the same for VMs and containers:

```bash
vzdump 100 --storage local --mode snapshot --compress zstd
```

And now restore it, which is the part almost always left for later. Use a free ID so you do not overwrite the original:

```bash
qmrestore /var/lib/vz/dump/vzdump-qemu-100-<date>.vma.zst 110
```

For a container the command is `pct restore` and the arguments go the other way round, ID first and then the file. Before starting the copy, disconnect its network or shut down the original: both have the same configuration inside.

## What I would leave for later

Clustering and high availability need [at least three nodes, or two with a QDevice](https://pve.proxmox.com/pve-docs/pve-admin-guide.html) providing the third vote. Ceph asks for even more hardware. With a single machine you need neither.

The firewall does deserve some time early on, but carefully: before enabling it at datacenter level, check that your management network still reaches ports 8006 and 22.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Keep going

- [The full guide: installation, networking, Ceph, certificates and tools](https://docs.frikiteam.es/en/doc/proxmox/proxmox_base/)
- [Upgrading Proxmox VE 8 to 9](../curiosidades/upgrade_pve8_a_pve9.md)

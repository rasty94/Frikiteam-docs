---
title: "Leaving VMware: when Proxmox and when OpenStack"
description: "VMware is now sold only as a subscription. How to choose between Proxmox VE and OpenStack depending on your team, and what to check before moving the first machine."
updated: 2026-12-26
---

The VMware renewal arrives and the quote looks nothing like last year's. Since [December 2023](https://blogs.vmware.com/cloud-foundation/2024/01/22/vmware-end-of-availability-of-perpetual-licensing-and-saas-services/), now under Broadcom, perpetual licences are no longer sold: it's subscription or nothing. I have been through both, the renewal and the migration, and I find the current situation with VMware awful.

As soon as you look for alternatives two names come up, Proxmox and OpenStack, almost always in the same table. It's a misleading comparison, because they don't solve the same problem.

## They are not two versions of the same thing

**Proxmox VE** is the closest thing to what you already have: a few servers, a web interface, virtual machines, high availability and backups. Someone who administers vSphere finds their way quickly.

**OpenStack** is a cloud. Your users request machines, networks and disks through an API, each inside their own project and with their own quota. Underneath there is a good handful of services to install, monitor and upgrade.

So the useful question is who is going to request the machines. If your systems team creates them, Proxmox. If other teams or customers are going to request them on their own, and you have people dedicated to maintaining the platform, OpenStack starts to pay off.

If you are torn between the two, it is almost certainly Proxmox. You don't choose OpenStack because it is free: what you save on licences you pay in hours of people who know how to run it.

## How much it costs

The software is free in both cases. With Proxmox you can pay a subscription per CPU socket, which gives access to the stable repository and, from the Basic plan up, to support. As of 26 December 2026, [their prices](https://www.proxmox.com/en/products/proxmox-virtual-environment/pricing) range from €120 per year per socket for the Community plan to €1,100 for Premium.

I give no figures for VMware: they depend on your contract, and any number you read on a blog will be somebody else's. Ask for your renewal in writing and compare it with the Proxmox subscription plus the weeks of migration work. That second part is the one people tend to forget.

## Moving a machine to Proxmox

Since Proxmox VE 8 there is an importer in the web interface itself. You add the ESXi as storage in Datacenter → Storage → Add → ESXi, pick the machine and tell it which disk and which network it goes to. The [official guide](https://pve.proxmox.com/wiki/Migrate_to_Proxmox_VE) explains it step by step.

Before clicking "Import", check this:

- Connect to the ESXi directly. Going through vCenter works, but is much slower.
- Consolidate the snapshots, which also slow it down.
- If the disks are on vSAN, move them to another datastore first. You can't import from vSAN.
- The contents of a vTPM are not migrated. If the machine uses BitLocker, have the recovery key at hand.
- On Windows, install the VirtIO drivers before moving anything. Without them it may not boot.

The machine has to be powered off at the source. There is a live import option that boots it on Proxmox while the data is copied and shortens the downtime, though it doesn't remove it.

## Moving a machine to OpenStack

Here the tool is [`virt-v2v`](https://libguestfs.org/virt-v2v-output-openstack.1.html), which converts the machine and leaves its disks as Cinder volumes. It has a quirk worth knowing early: it has to run inside a virtual machine that is already in the OpenStack itself.

And converting disks is the easy part. In a cloud, networks, security groups and addresses are defined differently, and much of what you had done by hand in vSphere will have to be redone.

## Where I would start

With a machine nobody cares about. Import it, boot it, back it up and restore it. If the restore works, you already know more about your migration than from any comparison.

Keep the old environment powered on until you have restored, not just copied, something important on the new one.

## Keep going

- [Install Proxmox VE 9 on Debian 13](proxmox_en_debian13.md), to build the lab
- [OpenStack: platform guide](../openstack/openstack_base.md), if you got this far thinking about the cloud

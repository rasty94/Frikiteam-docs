---
title: "Neutron, NSX or ACI: what you already run picks the network"
description: "What each one solves, what it makes you buy or operate, and when I would choose each SDN."
updated: 2026-12-26
---

Every new project asks for its network, its rules and its isolation, and the network team is still creating VLANs by hand. When you start looking at software-defined networking, three names appear in the same table: OpenStack Neutron, VMware NSX and Cisco ACI.

All three separate tenants and apply policy in software. What differs a lot is where they live and who operates them, and that usually decides before any feature list does.

## Neutron, if your platform is OpenStack

Neutron is OpenStack's networking service. Each project creates its networks, subnets, routers and security groups through the API, without asking anyone for a VLAN. Underneath it works with different mechanisms; today I would look first at [OVN](https://docs.openstack.org/neutron/latest/install/ovn/manual_install.html), which builds overlay networks with Geneve. If you have an old deployment on Linux Bridge, watch out: that driver [was removed in release 2025.1](https://docs.openstack.org/releasenotes/neutron/2025.1.html) and you have to migrate before upgrading.

It is free software and runs on ordinary hardware. The bill arrives in hours: someone has to understand OVS or OVN when a packet does not get through. Outside OpenStack there is little point in considering it, so the prior decision is whether you want a cloud. That is what [leaving VMware](../curiosidades/proxmox_vmware_openstack_migration.md) is about.

## NSX, if you live in vSphere

NSX puts networking and firewalling inside the hypervisor. Its appeal is micro-segmentation: the [distributed firewall](https://techdocs.broadcom.com/us/en/vmware-cis/nsx.html) filters next to each virtual machine, so two servers on the same subnet can be forbidden to talk without going through a central firewall.

The constraint is commercial. Since Broadcom [moved VMware to subscriptions](https://blogs.vmware.com/cloud-foundation/2024/01/22/vmware-end-of-availability-of-perpetual-licensing-and-saas-services/), NSX is sold within VMware Cloud Foundation and VMware Firewall. Before designing anything, ask for the price of what you would really have to buy. And if you are thinking of leaving VMware, adding NSX now ties you in further.

## ACI, if the network is Cisco and physical

ACI sits somewhere else: it is the Nexus switch fabric itself, in a spine and leaf topology, governed by a controller called APIC. You define endpoint groups and contracts that say what may talk to what, and the switches enforce it.

It works for physical and virtual machines alike, which is its strong point. In exchange it needs that hardware and a network team willing to change how it works. Translating the usual VLANs into a contract model takes more design than it seems.

## How I would choose

If the answer to "which compute platform do you have" is OpenStack, Neutron with OVN. If it is vSphere, you are staying on it and you need to isolate machines from each other, NSX. If what you have is a data centre with lots of physical servers and a Cisco team runs the network, ACI.

And the answer may be none of them. With a handful of servers and networks that change twice a year, well-documented VLANs and a good firewall are less work. On a Proxmox cluster, its own [SDN](../proxmox/sdn.md) covers the basics.

Be wary of tables with stars and of performance figures with no method, hardware or version. If throughput or latency will decide your purchase, ask for a proof of concept and measure it with your traffic.

## Next

The [full comparison in the documentation](https://docs.frikiteam.es/en/doc/networking/sdn_enterprise_comparison/) goes into architecture, configuration examples and diagnostics. If your path leads to the cloud, [the OpenStack guide](../openstack/openstack_base.md).

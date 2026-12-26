---
title: "pfSense in a virtual machine: filtering properly from day one"
description: "How much machine pfSense asks for, which network cards to give it, the setting Proxmox needs and how to keep rules in order."
updated: 2026-12-26
---

You want to separate, inside your hypervisor, what faces the Internet from what does not, or move the database off the same network as the laptops. You do not fancy buying a firewall or writing rules by hand on a console. That is where pfSense fits: a firewall and router managed from the browser, with years of history behind it.

If your aim is to keep the whole configuration as code, look at [VyOS](vrouter_vyos.md) first. pfSense is meant for people who will work in the web interface.

## What machine to give it

The [Netgate minimum requirements](https://docs.netgate.com/pfsense/en/latest/hardware/minimum-requirements.html) are modest: a 64-bit x86 processor, 1 GB of RAM and 8 GB of disk. For something that will actually serve traffic, I would start with 2 vCPU, 4 GB and a 16 GB disk, then adjust by watching usage.

It needs at least two network cards: one for the WAN, facing out, and one for the LAN. A third for a DMZ makes sense as soon as you publish any service, because then a compromised server does not sit next to your machines.

The download is done with the [Netgate Installer](https://docs.netgate.com/pfsense/en/latest/install/download-installer-image.html), which asks for a Netgate Store account even if you are going to use the Community edition. It needs Internet access during installation, so have the WAN connected.

## The setting people forget on Proxmox

With VirtIO cards you have to disable hardware checksum offload. It is under System > Advanced, Networking tab, option "Disable hardware checksum offload", followed by a reboot. The [Netgate guide for Proxmox](https://docs.netgate.com/pfsense/en/latest/recipes/virtualize-proxmox-ve.html) says so, and also walks through creating the machine and the network bridges.

## The first five minutes

Change the `admin` password in the [setup wizard](https://docs.netgate.com/pfsense/en/latest/config/setup-wizard.html). The factory one is public.

The same wizard has a checkbox that blocks private networks on the WAN. With the WAN connected to the Internet, leave it on. In a lab where the WAN hangs off your home network, with 192.168.x.x addresses, that rule will cut the very traffic you are trying to test.

Do not expose the management interface to the Internet. Get in from the LAN or over a VPN.

## Keeping the rules in order

pfSense [drops anything no rule allows](https://docs.netgate.com/pfsense/en/latest/firewall/rule-methodology.html), so on the WAN you already start closed. Add only the port forwards you really need.

Where things go wrong over time is the LAN and the DMZ. Two habits help a lot. The first is using aliases: instead of typing individual addresses into each rule, you create an alias such as `web_servers` and change the list in one place. The second is writing in each rule's description what it is for and who asked for it.

"Temporary" rules to get out of a jam are the ones nobody dares delete a year later. If you add one, note the date in the description.

Think about the DMZ the other way round from the LAN. Normally it can go out for updates and very little else, and it certainly should not open connections towards your machines.

## Before you trust it

Download a copy of the configuration from Diagnostics > Backup & Restore and restore it on a test machine. A backup you have never restored is a guess. And decide what you will do if the virtual machine does not boot, because the whole network behind it goes down with it.

## Next

The reference sheet, with the operational checklist, is on the [pfSense page in the documentation](https://docs.frikiteam.es/en/doc/networking/vrouter_pfsense/). If you are torn between pfSense and [OPNsense](vrouter_opnsense.md), or want to know how yours performs, there is the [performance test template](vrouter_benchmark_template.md).

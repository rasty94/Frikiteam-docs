---
title: "Installing OPNsense in a virtual machine and reaching its panel the first time"
description: "Installing OPNsense on Proxmox or KVM: which interface is which, default credentials, VirtIO, VLANs, second factor and backups."
updated: 2026-12-26
---

A hand-written `nftables` firewall works very well until there are ten VLANs, two VPNs and more than one person touching rules. OPNsense, based on FreeBSD, puts all of that behind a web interface and ships two major versions a year.

Virtualizing it is convenient. It is also easy to end up locked out in the first ten minutes, so let us go in order.

## The machine

For normal use, the [official "reasonable" specification](https://docs.opnsense.org/manual/hardware.html) is two cores, 4 GB of RAM and a 40 GB SSD. The installer needs at least 3 GB of memory. If you plan to enable intrusion detection, go to 8 GB.

Give it two `virtio` interfaces, one for the WAN and one for the LAN, and install on ZFS. That way every upgrade can have a boot environment to go back to.

## Which one is the WAN

The installer assumes the first interface is the LAN and the second the WAN, [exactly the opposite](https://docs.opnsense.org/manual/install.html) of how many people create them in the hypervisor. You can reassign them from the console. Compare the MAC addresses with the ones Proxmox shows and do not take it for granted.

Out of the box, the web interface is at `https://192.168.1.1`, with user `root` and password `opnsense`. Change it first.

There is a common clash in home labs: if the WAN hangs off your router and your home also uses `192.168.1.0/24`, you will have the same network on both sides. Change the LAN one. And in that case do not block private networks on the WAN either, because your WAN is one of them. With a public WAN, do: block private networks and bogons.

## The VirtIO detail

With virtual NICs, offloading checksum calculation to the card often gives you hanging connections or packets lost for no apparent reason. Under Interfaces → Settings, the boxes that disable checksum, TSO and LRO offload [come ticked](https://docs.opnsense.org/manual/interfaces_settings.html). Check that they still are, especially if you imported a configuration, and reboot if you change anything.

## Segmenting

For VLANs, give the LAN interface of the machine a port on a VLAN-aware Proxmox bridge with no fixed tag, so they all get through. Then create them in OPNsense, under Interfaces → Other Types → VLAN.

Start with servers, users and guests, and write rules by port and destination. An `any any` rule between segments turns your VLANs into decoration. Aliases help the rules make sense six months later.

The *anti-lockout* rule on the LAN is there so you do not shut the door on yourself. Leave it until you have another access path you have tested.

## Second factor, with a safety net

TOTP login takes [several steps](https://docs.opnsense.org/manual/how-tos/two_factor.html) and order matters. You add a TOTP server under System → Access → Servers, generate the seed on your user, and test it under System → Access → Tester. Only when the test works do you change the authentication server under System → Settings → Administration.

Watch out when logging in: the password field takes the code and the password together.

Keep the hypervisor console open while you make this change. It is your way out if something goes wrong.

## Backups and upgrades

The whole configuration lives in a single file, `config.xml`, which you download from System → Configuration → Backups. Keep it off the firewall itself and treat it as a secret, because it is one.

Before a major version, download that file and take a snapshot of the machine. After upgrading, check that the WAN gets out, the VPNs come up and the plugins are still there.

If the firewall cannot stop, you run two with CARP virtual addresses, state synchronization over a dedicated interface and configuration replication from the first to the second. I would not start there. First I want a backup I know how to restore and rules I understand.

The steps come from the official documentation and have not been walked through on a fresh install.

## Keep going

- [The full OPNsense page](https://docs.frikiteam.es/en/doc/networking/vrouter_opnsense/), with common risks and a checklist
- [MikroTik CHR](vrouter_mikrotik_chr.md), if you are more into routing than filtering

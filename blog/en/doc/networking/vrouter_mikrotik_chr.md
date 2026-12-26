---
title: "A virtual MikroTik router without leaving management open to the internet"
description: "What MikroTik CHR gives you, what it costs once 1 Mbit/s falls short, and a RouterOS v7 base configuration for one WAN and one LAN."
updated: 2026-12-26
---

You need a virtual router that speaks BGP or OSPF, with WireGuard tunnels and little more than half a gig of RAM. MikroTik Cloud Hosted Router (CHR) is RouterOS built to run on a hypervisor or in the cloud, with the same network features as their physical hardware.

If what you want is an office firewall that is comfortable to manage from the web, I would look at [OPNsense](vrouter_opnsense.md) first. CHR shines when routing is what matters and the console does not scare you.

## The detail that looks like a fault

CHR starts free and with no expiry date, but at that level each interface [sends at most 1 Mbit/s](https://manual.mikrotik.com/docs/getting-started/routeros-licensing/chr/chr-licensing/). Receiving is not limited. It is easy to end up blaming the hypervisor.

For learning or a BGP lab that is plenty. For real traffic there are three perpetual licenses, which on 26 December 2026 cost 45 dollars (P1, up to 1 Gbit/s), 95 (P10, up to 10 Gbit/s) and 250 (P-Unlimited). There is also a 60-day trial. If it runs out without a purchase, the router keeps working, but you can no longer upgrade RouterOS.

## The machine

There is no installer: you download the disk image, attach it to a virtual machine and boot. With `virtio` interfaces and 512 MB of RAM you have more than enough to start; full BGP tables ask for several gigs.

## One WAN, one LAN and everything else closed

Do this from the hypervisor console. The initial user is `admin` with no password, and if you are connected over the WAN, these rules are going to throw you out. The example uses `ether1` as WAN and `ether2` as LAN; if your provider hands out the IP through DHCP, skip the WAN address and route.

```text
/system/identity/set name=chr-edge-01
/user/set admin password="CHANGE-THIS-LONG-PASSWORD"

/ip/address/add address=203.0.113.10/24 interface=ether1 comment="WAN"
/ip/address/add address=10.10.20.1/24 interface=ether2 comment="LAN"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1

/ip/service/disable telnet,ftp,www,api,api-ssl
/ip/service/set ssh address=10.10.20.0/24
/ip/service/set winbox address=10.10.20.0/24

/ip/firewall/filter/add chain=input connection-state=established,related action=accept
/ip/firewall/filter/add chain=input in-interface=ether2 action=accept comment="Management from LAN"
/ip/firewall/filter/add chain=input action=drop comment="Everything else to the router"

/ip/firewall/filter/add chain=forward connection-state=established,related action=accept
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop
/ip/firewall/filter/add chain=forward in-interface=ether2 out-interface=ether1 action=accept
/ip/firewall/filter/add chain=forward action=drop comment="Everything else in forward"

/ip/firewall/nat/add chain=srcnat out-interface=ether1 action=masquerade
```

Order matters: rules are evaluated top to bottom, and the final `drop` of each chain has to stay last. `input` protects the router itself; `forward`, whatever goes through it.

## Two doors this firewall does not close

These rules only filter IPv4. If you use IPv6, you need the equivalents in `/ipv6/firewall/filter`.

On top of that, MAC access (MAC-Telnet and MAC-WinBox) works below IP, so the firewall does not stop it. The [MikroTik security guide](https://manual.mikrotik.com/docs/getting-started/securing-your-router/) disables it like this, along with neighbor announcements:

```text
/tool/mac-server/set allowed-interface-list=none
/tool/mac-server/mac-winbox/set allowed-interface-list=none
/ip/neighbor/discovery-settings/set discover-interface-list=none
```

## Before you touch anything remotely

Once you manage the router over the network, enter Safe Mode with Ctrl+X before changing rules. If the session drops, RouterOS [undoes the changes](https://manual.mikrotik.com/docs/getting-started/configuration-management/), although it can take about a quarter of an hour to notice. Once you have checked that you are still in, press Ctrl+X again to keep them. This comes from someone who has put the odd firewall rule in the wrong place on a MikroTik.

Also keep two different copies:

```text
/export file=chr-edge-01-base
/system/backup/save name=chr-edge-01-bin
```

The first is readable text, handy for Git and for seeing what changed. It does not include users or their passwords, and it leaves secrets out. The second is binary and is best restored on the same RouterOS version. Both stay inside the router until you download them, so download them.

Before jumping to a new version, also take a snapshot of the machine in the hypervisor. And if you plan to enable FastTrack to gain speed, remember that it skips simple queues, IPsec and part of packet marking.

Try the configuration on a lab CHR before putting it in front of anything that matters.

## Keep going

- [The full MikroTik CHR page](https://docs.frikiteam.es/en/doc/networking/vrouter_mikrotik_chr/), with the operational checklist
- [OPNsense as a virtual firewall](vrouter_opnsense.md)

---
title: "Which private range to use so your VPN does not collide"
description: "192.168.1.0/24 works until you connect from another network just like it. How to pick a private block, avoid Docker's and tell whether you are behind CGNAT."
updated: 2026-12-26
---

You are away from home, bring up the VPN and want to get into the NAS, which is at `192.168.1.20`. You cannot reach it. The hotel network is also `192.168.1.0/24`, so your laptop thinks the NAS is right there, in the room next door.

With private addresses every network is free to use the same ones, and a great many use whatever the router shipped with. To avoid this, choosing well once is enough.

## The three blocks you can use

[RFC 1918](https://www.rfc-editor.org/rfc/rfc1918) reserves three for internal networks, and you do not need to ask anyone for them:

- `10.0.0.0/8`
- `172.16.0.0/12`, which runs from `172.16.0.0` to `172.31.255.255`
- `192.168.0.0/16`

I would pick a not-so-obvious `/24` inside `10.0.0.0/8`, with a second and third number that are not 0 or 1: something like `10.73.20.0/24`. There is no guarantee you will never clash, but the odds drop a lot. If you are going to have several sites or VLANs, set aside a larger block from the start (`10.73.0.0/16`) and carve from it.

## Before deciding, see what is already taken

```bash
ip route
```

If you have Docker on the machine, you will see networks you did not configure. [By default it hands out subnets](https://docs.docker.com/engine/network/) from `172.17.0.0/16` to `172.31.0.0/16` and, when those run out, slices of `192.168.0.0/16`. If your office or your VPN uses one of them, the container wins and the remote network vanishes.

You can limit where it takes them from in `/etc/docker/daemon.json`:

```json
{
  "default-address-pools": [
    { "base": "10.200.0.0/16", "size": 24 }
  ]
}
```

If the file already exists, add the key without deleting the rest. Docker has to be restarted, which may stop your containers, and networks already created keep their range until you recreate them.

To know which way a particular packet would leave, ask the system:

```bash
ip route get 10.73.20.10
```

## The ones that look private and are not yours

If the IP on your router's WAN interface is between `100.64.0.0` and `100.127.255.255`, your ISP has you behind CGNAT, a NAT shared with other customers. Opening ports on your router will do nothing, because there is another NAT in front that you do not control. The ways out are asking for a public IP or using a VPN that needs no open ports. That `100.64.0.0/10` is reserved for operators by [RFC 6598](https://www.rfc-editor.org/rfc/rfc6598), and [Tailscale also hands out addresses from it](https://tailscale.com/kb/1015/100.x-addresses), so do not use it on your LAN.

A `169.254.x.x` on a machine means it asked for an address over DHCP and nobody answered. You fix that in DHCP, not by adding routes.

And for writing documentation or examples there are `192.0.2.0/24`, `198.51.100.0/24` and `203.0.113.0/24`. Use them there instead of a real IP.

In IPv6 the equivalent of private addresses is ULA, which in practice starts with `fd`. Generate the next 40 bits at random, as [RFC 4193](https://www.rfc-editor.org/rfc/rfc4193) asks, and you will avoid the `fd00::/48` anyone would pick.

The Docker configuration in this article is untested on a machine.

## Where to go next

If you have to slice up your block, continue with [VLSM](vlsm_profundidad.md). The list of reserved ranges, with their RFCs and the setup on Cisco, netplan and Windows, is on the [full reserved ranges page](https://docs.frikiteam.es/en/doc/networking/reserved_ip_ranges/).

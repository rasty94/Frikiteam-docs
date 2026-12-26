---
title: "Reaching your home machine without opening ports, with ZeroTier"
description: "Two machines behind their routers on the same virtual network: install, authorize, ping and limit what can talk to what."
updated: 2026-12-26
---

You have a mini PC at home and want to SSH into it from outside. You can open a port on the router and hope nobody else knocks, or you may not even have a public IP to open.

ZeroTier solves this by putting both machines on a virtual network. Each gets a private IP on that network and they talk encrypted, directly when they can. When there is no direct path, traffic goes through ZeroTier's root servers, more slowly.

## Create the network and join the machines

First you need the network. You create it at [central.zerotier.com](https://central.zerotier.com), or at `my.zerotier.com` if your account is an older one, and it gives you a 16-character identifier. That console is the controller: it decides who gets in. Check the [plans](https://www.zerotier.com/pricing) first to know how many devices fit.

On each Linux machine, installing is one line:

```bash
curl -s https://install.zerotier.com | sudo bash
```

It is a remote script run as root. If that does not sit well with you, the [download page](https://www.zerotier.com/download/) offers a variant that verifies the GPG signature before running.

Then join with the identifier:

```bash
sudo zerotier-cli join <NETWORK_ID>
sudo zerotier-cli listnetworks
```

You will see `ACCESS_DENIED`. That is expected: the machine has asked to join and nobody has said yes. Go back to the console, find the member and authorize it. Shortly after, a `zt…` interface appears with its IP.

```bash
ip -br a | grep zt
ping <other_machine_ip>
```

If it answers, you can now run `ssh user@<other_machine_ip>` from anywhere, without touching the router. To survive a reboot, `sudo systemctl enable --now zerotier-one`. If something fails, `journalctl -u zerotier-one -f`.

## Not everything should talk to everything

A fresh network is like plugging every machine into the same switch. With two machines of your own it does not matter. As soon as someone else's laptop joins, it does.

Flow rules are edited in the console. This example lets through ping and new connections to port 22 only:

```text
# IPv4, ARP and IPv6 only
drop not ethertype ipv4 and not ethertype arp and not ethertype ipv6;
accept ethertype arp;
accept ipprotocol icmp4;
accept ipprotocol icmp6;
# New connections to port 22 only
accept ipprotocol tcp and dport 22;
drop chr tcp_syn and not chr tcp_ack;
# Replies and already open connections
accept ipprotocol tcp;
drop;
```

The odd part has a reason. The [rules engine](https://docs.zerotier.com/rules/) keeps no state, so it does not know that a packet is the reply to your SSH. If you only accept destination port 22, the way back is lost. That is why only new connection attempts are cut and the rest of TCP goes through. UDP is left out, DNS included; add it if you need it.

This rule set is untested on a real network: check it with your own machines before relying on it.

## If yours are containers

You can give the network to one particular container without installing anything on the host. The [official image](https://hub.docker.com/r/zerotier/zerotier) shares your application's network:

```bash
docker run -d --name zerotier \
  --cap-add NET_ADMIN --device /dev/net/tun \
  -v zt_state:/var/lib/zerotier-one \
  --network container:myapp \
  zerotier/zerotier:latest <NETWORK_ID>
```

The volume keeps the node identity. Without it, every new container is a new member you have to authorize again.

## When I would pick something else

ZeroTier behaves like an Ethernet network, and that is what sets it apart: if you need a protocol to see the other machines as on a LAN, it fits. If all you want is SSH and a couple of services between your machines, [Tailscale](tailscale.md) or [NetBird](netbird.md) deserve a try, because their permissions are written in terms of users and services rather than packets.

One more thing to watch: if you use managed routes to reach your home network, keep its addresses from overlapping with those of the network you connect from.

## Where to go next

The [ZeroTier page in the documentation](https://docs.frikiteam.es/en/doc/networking/zerotier/) has the startup settings and notes. To choose among the three, there is the [overlay VPN comparison](vpn_overlay_comparison.md).

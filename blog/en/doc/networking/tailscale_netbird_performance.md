---
title: "Tailscale or NetBird: before comparing speed, check which way the traffic goes"
description: "How to measure Tailscale and NetBird on your own machines without fooling yourself: direct or relayed, one VPN at a time and just the commands you need"
updated: 2026-12-26
---

You have two machines, one at home and one on a VPS, and you want to join them with a mesh. You have narrowed it down to Tailscale and NetBird, and the question comes by itself: which one is faster?

I am not going to give you a table. A figure measured between two machines that are not yours depends on their hardware, their kernel and the path between them that day. What you can do in an afternoon is measure it on yours, and there are a couple of traps worth knowing first.

## Both use WireGuard, but not in the same way

Since the encryption underneath is WireGuard in both, it is tempting to expect identical results. On Linux there is a difference from the start: Tailscale uses [`wireguard-go`](https://tailscale.com/blog/more-throughput), the userspace implementation, while NetBird [uses the kernel module](https://github.com/netbirdio/netbird/blob/main/client/iface/iface_new_linux.go) if it is available and falls back to userspace if it is not.

Do not conclude who wins from that. Tailscale has put work into optimising its userspace path, and the linked article explains how it got past the kernel module on the hardware they tested. Your hardware may tell a different story.

## The first trap: the relay

When the two machines manage to talk directly, traffic goes from one to the other. When a NAT or a firewall prevents it, it goes through a middleman: in Tailscale, a [peer relay or a DERP server](https://tailscale.com/kb/1232/derp-servers); in NetBird, its [Relay service](https://docs.netbird.io/about-netbird/how-netbird-works), which since version 0.29.0 runs over WebSocket and replaces the earlier TURN.

A hop through a relay adds distance and shares bandwidth. If you measure one tool direct and the other relayed, you are measuring your network. Check that before anything else:

```bash
tailscale ping <peer>      # shows whether it answers directly or through a relay
netbird status -d          # "Connection type: P2P" or "Relayed"
```

If either one comes out relayed, that is the problem that deserves your time. Fixing the direct connection (outbound UDP rules, the router's NAT) usually matters more than the choice of tool.

## The second trap: running both at once

Installing both on the same machine to compare them looks like the easy way. The catch is that both hand out addresses from the `100.64.0.0/10` range, and on Linux Tailscale [drops traffic from that range](https://tailscale.com/kb/1105/other-vpns) that does not come in through its own interface. You can end up with NetBird apparently broken, or measuring a path that is not the one you think.

Install both if you like, but connect one, measure, disconnect it (`tailscale down` or `netbird down`) and connect the other.

## What to measure

I would stick to three things: latency, throughput and CPU. Leave `iperf3 -s` listening on the other end and run this here:

```bash
ping -c 20 <peer-ip>              # latency
iperf3 -c <peer-ip> -t 30         # TCP, one stream
iperf3 -c <peer-ip> -t 30 -P 10   # TCP, ten streams
iperf3 -c <peer-ip> -t 30 -R      # reverse direction
```

While it runs, open `mpstat -P ALL 1` (it ships in the `sysstat` package) on both ends. On a small VPS or a Raspberry Pi a single saturated core can easily be the limit before the link is, and you only see that by looking at CPUs one by one.

Repeat the round several times, at similar hours, and write down each client version, the kernel and whether the connection was direct. With that next to it, the number is still useful six months from now.

## Then decide

If both give you the latency and throughput your use needs, performance stops being a criterion. Other questions weigh in: who you want running the control plane, which identity provider people sign in with and what the access rules let you express.

If having the control plane at home is a requirement, I would start with NetBird, because the project itself ships its servers. With Tailscale that road goes through Headscale, an independent project. If you do not want to administer anything and just want to reach your machines, the managed service of either one will do, and the afternoon test will tell you whether there is any difference on your network.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Keep going

- [Scripts and full methodology](https://docs.frikiteam.es/en/doc/networking/tailscale_netbird_performance/)
- [Tailscale, NetBird and ZeroTier compared](vpn_overlay_comparison.md)

---
title: "No reply to ping: check the neighbor table first"
description: "ARP in IPv4 and NDP in IPv6 decide whether two machines on the same network can talk at all. How to read what they know and why blocking all ICMP is a bad idea."
updated: 2026-12-26
---

You have just added a machine, it is plugged into the same network as yours, and ping gets no answer. It is tempting to start reviewing routes and firewalls. There is a more basic question first: does your computer know which network card to hand the packet to?

Inside a local network you do not send to an IP, you send to a MAC address. Finding out which MAC belongs to each IP is the job of ARP in IPv4 and NDP in IPv6, and the result is written down in a table you can read.

## What the table says

Run the ping and, right after it, look:

```bash
ip neigh show      # IPv4 and IPv6
ip -6 neigh show   # IPv6 only
```

Each line ends with a state. `REACHABLE` or `STALE` mean a MAC has been learned (`STALE` only says it has not been confirmed for a while, which is normal). If you see `INCOMPLETE` or `FAILED`, your computer asked and nobody answered. The states are described in [ip-neighbour(8)](https://man7.org/linux/man-pages/man8/ip-neighbour.8.html).

With `FAILED`, leave the firewall for later and look further down the stack: that the other machine is on, that the IP is the one you think, that both are in the same VLAN and the same subnet. With a learned MAC and no ping reply, on the other hand, the local network works and the suspect is a firewall on the destination.

There is an awkward third case: the MAC shown is not the one of the machine you expect. Usually it is another one with the same IP. If you cannot find any and it is the gateway whose MAC has changed, think of ARP spoofing, where someone answers pretending to be someone else. You can watch the questions and answers go by with:

```bash
sudo tcpdump -n -i eth0 arp
```

On a network you manage, that is stopped at the switch, with DHCP snooping and Dynamic ARP Inspection.

## ARP asks everyone, NDP narrows it down

ARP sends a broadcast ("who has this IP?") that every machine on the segment receives. NDP does the same with ICMPv6 messages sent to a multicast group derived from the address being looked for, so hardly anyone else has to handle them.

NDP also does things ARP does not. Routers use it to announce the network prefix so that hosts configure themselves, and before an address is used it is checked that nobody else already has it.

## Do not block ICMP wholesale

"Closing ping" often ends in a rule that drops all ICMP. In IPv4 that already hurts, because ICMP carries the destination unreachable messages and the "this packet does not fit" one, without which some [connections just hang](mtu_mss_values.md). In IPv6 it is worse: drop ICMPv6 and you take NDP with it, and your machines stop finding each other. [RFC 4890](https://www.rfc-editor.org/rfc/rfc4890) lists which types should never be filtered.

If what you want is to limit pings, limit only that, the *echo request*.

## Ping and traceroute, with caveats

A ping with no reply does not prove the machine is off, only that it does not answer that kind of message. And Linux `traceroute` uses UDP by default; if you want it to probe with ICMP, like `tracert` on Windows, ask for it:

```bash
sudo traceroute -I 192.0.2.10
```

When the two methods show different paths, there is usually a filter treating UDP and ICMP differently.

The commands here are untested on a machine. Change `eth0` and the addresses to yours.

## Where to go next

If the `fe80::` addresses in the table are what puzzles you, start with [IPv6 addressing](ipv6_addressing.md). ICMP types and codes, Wireshark filters and the ARP versus NDP comparison are on the [full ICMP, ARP and NDP page](https://docs.frikiteam.es/en/doc/networking/protocolos_icmp_arp_ndp/).

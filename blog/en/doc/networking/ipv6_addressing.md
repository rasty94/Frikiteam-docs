---
title: "Your server already has IPv6: how to read its addresses and what to check"
description: "What the fe80, fd and global addresses in ip addr are, and why with IPv6 the firewall is the first thing worth looking at."
updated: 2026-12-26
---

You run `ip addr` on a server looking for its IPv4 and underneath there are two or three very long addresses you never set. The usual thing is to ignore them. The trouble is that one of them may be reachable from the internet even though you have never thought about it.

```bash
ip -6 addr show
```

## Reading them

They are 128 bits written as eight hexadecimal groups, with two shortcuts to keep it bearable: leading zeros in each group are dropped, and a run of zero groups is replaced by `::`, only once per address.

```text
2001:0db8:85a3:0000:0000:8a2e:0370:7334
2001:db8:85a3::8a2e:370:7334
```

The beginning of each one tells you what it is. `::1` is the machine itself. Those starting with `fe80:` are link-local: they are created on their own and only work within the same network segment. Those starting with `fd` are private, similar to a 192.168. And those starting with `2` or `3` are global, routable on the internet. Those are the ones that matter today.

The `2001:db8::` in the examples is [reserved for documentation](https://www.rfc-editor.org/rfc/rfc3849): don't copy it as is onto a server.

Link-local addresses need to be told which interface to use, because all interfaces share the same prefix:

```bash
ping -6 fe80::1%eth0
```

## Why there are so many

An interface can have several at once, and that is normal. Routers advertise the network prefix and each host fills in the rest of the address by itself (this is called SLAAC). The first 64 bits are the network and the last 64, the host. Some systems also add [temporary addresses](https://www.rfc-editor.org/rfc/rfc8981) that keep changing, so you cannot be tracked by the same address.

For a server you want a fixed one, because it is what goes into DNS, in an AAAA record.

```bash
ip addr add 2001:db8::10/64 dev eth0
ip -6 route add default via 2001:db8::1 dev eth0
```

That is lost on reboot. To make it permanent, put it in your distribution's network configuration. Many providers show the prefix and gateway in their panel; use theirs.

## What to check

In IPv4, your home NAT hides your machines even though nobody designed it as a firewall. With IPv6 each machine usually has its own global address, so the only thing between it and the internet is a filter. See what is listening:

```bash
ss -tln
```

Everything you see on `[::]` or `*` accepts connections over IPv6. Then check that your firewall has rules for IPv6 and not just for IPv4. In nftables, a table in the `inet` family covers both; one in the `ip` family, only IPv4.

Watch Docker too: publishing a port with `-p 80:80` opens it on [all the machine's addresses](https://docs.docker.com/engine/network/port-publishing/), IPv6 included.

And a mistake that breaks things: blocking ICMPv6 altogether, the way people did with ping. IPv6 uses it to discover neighbours and routers and to adjust packet size. [RFC 4890](https://www.rfc-editor.org/rfc/rfc4890) details which types can be filtered and which cannot.

## What I would do

I would not disable IPv6 just because it is awkward. I would write the same rules for both protocols, test the ports from outside over IPv6 and publish the AAAA record last, once the rest is done. If your network has no IPv6 and won't any time soon, it is enough to understand the `fe80` ones and not be alarmed when you see them.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Where to go next

Address types, multicast and the transition mechanisms are on the [full documentation page](https://docs.frikiteam.es/en/doc/networking/ipv6_addressing/). To see how neighbours find each other without ARP, look at [ICMP, ARP and NDP](protocolos_icmp_arp_ndp.md).

---
title: "It connects, then hangs: find the MTU that is cutting you off"
description: "Ping answers, SSH logs in and the large transfer goes nowhere. How to measure the real MTU of a path and fix it by clamping the TCP MSS."
updated: 2026-12-26
---

You set up a VPN, or a new router behind a PPPoE line, and everything looks fine. Ping answers and SSH logs you in. Then you `cat` a long file or copy something of a gigabyte and it just sits there, with no error and no progress. I have seen it in the public cloud, with clients.

When small things get through and big ones do not, suspect the MTU: the largest packet a link accepts. On Ethernet it is 1500 bytes. PPPoE keeps 8 for its headers and leaves 1492, and an IPsec tunnel usually drops to somewhere between 1380 and 1420.

A smaller hop in the middle should not break anything. The router that cannot forward the packet tells the sender over ICMP, and the sender switches to smaller packets. Trouble starts when a firewall swallows that message: the sender never finds out and keeps resending the same oversized packet.

## Measure before you touch anything

Ask `ping` to send a packet of a given size and forbid fragmentation. The `-s` number is data only, so subtract 28 bytes from the MTU (20 for IP and 8 for ICMP):

```bash
ping -M do -s 1472 -c 3 192.0.2.10   # tests an MTU of 1500
ping -M do -s 1464 -c 3 192.0.2.10   # tests an MTU of 1492
```

Replace `192.0.2.10` with the machine on the other side. If the first one fails and the second one works, you have your number. If not, keep going down until it answers and add 28. Keep in mind that if the destination filters ping, every size will fail.

`tracepath` does the search for you and also tells you at which hop it changes:

```bash
tracepath example.com
```

## Clamp the MSS on the router

You could lower the MTU on every machine in the network. There is a better shortcut for TCP, which is almost everything that will get stuck on you.

When a connection opens, each end announces its MSS: how many bytes of data it accepts in each segment. In IPv4 it is the MTU minus 40; in IPv6, minus 60. A router in the middle can rewrite that announcement so both ends send segments that fit. On a Linux router:

```bash
sudo iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN \
  -j TCPMSS --clamp-mss-to-pmtu
```

[`--clamp-mss-to-pmtu`](https://man7.org/linux/man-pages/man8/iptables-extensions.8.html) works the value out from the path MTU, so you do not have to type numbers. Its manual warns that with asymmetric routes, with a different MTU in each direction, it may not do what you expect. In that case set the figure with `--set-mss` (1452 for a PPPoE link at 1492).

The rule is lost on reboot, so once you see it works, save it with whatever your distribution uses. On a Cisco the equivalent is `ip tcp adjust-mss 1452` inside the interface. `ip tcp mss` looks very similar, but it only affects the router's own connections.

This does not help UDP. If what fails runs over UDP, lower the MTU of the tunnel interface or of the sending machine:

```bash
sudo ip link set dev eth0 mtu 1420
```

Change the interface and the figure to yours. This setting is temporary too.

## What about jumbo frames

The opposite temptation is going up to 9000. It makes sense on a storage or Ceph network you control end to end, because a single switch, bridge or VLAN left at 1500 in the middle reproduces exactly the symptom above. You check it the same way:

```bash
ping -M do -s 8972 -c 3 192.0.2.10
```

On the network where your clients live, stay at 1500. And if you are after performance, measure before and after with `iperf3`, because current network cards already group packets in hardware and the gain may be smaller than you expect.

Before applying the commands remotely, make sure you have another way in.

## Where to go next

If that ICMP message means nothing to you, see [what ICMP, ARP and NDP do](protocolos_icmp_arp_ndp.md). The MTU and MSS tables per technology, and the setup on Windows, Cisco and Juniper, are on the [full MTU and MSS page](https://docs.frikiteam.es/en/doc/networking/mtu_mss_values/).

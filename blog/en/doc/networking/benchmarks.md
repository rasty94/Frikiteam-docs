---
title: "The copy is slow: find out what is holding it back before swapping cables"
description: "With ethtool, iperf3 and mtr you separate the link, the CPU and packet loss. In that order."
updated: 2026-12-26
---

You copy a large file between two machines and it goes much slower than the cable promises. The culprit can be the port, the disk, the CPU, a hop that drops packets or the encryption, and changing things at random rarely reveals which.

You rule things out layer by layer, from the bottom up. Write down every result, because you are going to compare them with each other.

## First, what the card negotiated

On both machines:

```bash
ethtool eth0 | grep -E 'Speed|Duplex'
ip -s link show eth0
```

Replace `eth0` with your interface (`ip -br link` lists them). A gigabit port that negotiates `100Mb/s` is usually a bad cable or port, and until you fix it there is no point measuring anything else. In the second command, error or drop counters that keep rising point to the same place.

## Next, the network without the disk

`iperf3` sends data from memory to memory, so it leaves out disks and copy protocols. On one end:

```bash
iperf3 -s
```

And on the other, with the first one's IP:

```bash
iperf3 -c 192.0.2.10 -t 30          # one stream
iperf3 -c 192.0.2.10 -t 30 -P 4     # four streams
iperf3 -c 192.0.2.10 -t 30 -R       # reverse direction
```

If `iperf3` gives what you expect and the copy doesn't, leave the network alone: look at the disk and the tool you copy with.

If one stream performs poorly and four add up to much more, the link holds and what falls short is each connection, because of the TCP window, latency or a core that has nothing more to give. Bear in mind that since [iperf 3.16](https://github.com/esnet/iperf/releases/tag/3.16) each stream uses its own thread, while in earlier versions they all share one. Use the same version on both ends.

To know whether it is the CPU, keep `mpstat -P ALL 1` (package `sysstat`) open during the test. The average misleads: one core at 100% with the rest idle is enough.

## If the network falls short, look for loss

```bash
mtr -rwn -c 100 192.0.2.10
```

Reading it has a well-known trap. Loss at an intermediate hop with 0% at the destination is almost always a router giving low priority to answering ICMP, and nothing is wrong with your traffic. Worry when loss starts at one hop and carries on to the end.

While `iperf3` runs, `ss -ti dst 192.0.2.10` shows what the kernel sees inside the connection. Lots of retransmissions on a link that looked healthy point to loss or to a buffer overflowing along the way.

That leaves the odd case: ping is fine and large transfers stall. That smells of MTU, and you check it with a ping that forbids fragmentation:

```bash
ping -M do -s 1472 -c 3 192.0.2.10
```

1472 bytes of payload plus 28 of headers make the usual 1500. If that one fails and a smaller one gets through, the path has a lower MTU, which is normal inside tunnels and VPNs. The numbers for each case are in [MTU and MSS](mtu_mss_values.md).

## So the figure still means something in a month

Repeat each test several times, with no backups or downloads running, and change only one thing between rounds. If you are going to measure a VPN, first measure the same path without it: its cost is the difference. Along with the number, keep the kernel and `iperf3` versions, the MTU and how many streams you used.

These commands were not run for this article; they come from each tool's documentation.

## Where to go next

- [Full methodology and symptom table](https://docs.frikiteam.es/en/doc/networking/benchmarks/)
- [Comparing Tailscale and NetBird without fooling yourself](tailscale_netbird_performance.md)

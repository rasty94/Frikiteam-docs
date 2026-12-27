---
title: "Measure your home network with iperf3 and find where it chokes"
description: "How to tell whether the slowness is in the cable, the Wi-Fi, the CPU or the VPN, with a few iperf3 tests and without leaving a server open."
updated: 2026-12-27
---

You copy a film to the NAS and the bar moves at a fraction of what the router box promises. Before changing anything, it is worth knowing whether the problem is in the network or elsewhere, because a file copy mixes disk, protocol, processor and link. `iperf3` sends data generated in memory from one machine to another and counts how much arrives, so it leaves the network almost on its own.

You need two machines with it installed (`apt`, `dnf` or `brew install iperf3`). Use as server one that is wired to the router. If both are on Wi-Fi you will measure two radio links at once and will not know which one is slow.

```bash
iperf3 -s                        # on the server
iperf3 -c 192.168.1.10           # on the client: upload
iperf3 -c 192.168.1.10 -R        # download
```

By default the client sends; `-R` turns it around without moving the server. Look at both, because on Wi-Fi it is normal for them to differ. At the end you will see a `sender` line and a `receiver` one: keep the second, which is what arrived. And watch the units. Throughput is given in bits per second and your file manager usually talks in bytes, so divide by 8 to compare.

With that first figure, the next test is opening several streams:

```bash
iperf3 -c 192.168.1.10 -P 4
```

If the `[SUM]` line rises noticeably over a single stream, the link was not full. A lone TCP connection was falling short, because of loss, window size or a saturated CPU core. If the total does not change, that is the ceiling.

## If the suspect is Wi-Fi

The speed your system shows in the connection properties is the one negotiated with the access point, not the one your data will get. The air is shared, including with the neighbour on your channel, every transmission carries its acknowledgements and the modulation changes with the signal. Run the test right next to the access point and repeat it where you actually use the device. The difference between the two tells you how much coverage is costing you.

To know whether the Wi-Fi drops or stutters, which is what you notice on a video call, a UDP test at the rate you need is more useful:

```bash
iperf3 -c 192.168.1.10 -u -b 50M
```

Look at loss and jitter. Do not forget `-b`: without it, UDP sends at 1 Mbit/s and the result says nothing.

## If the suspect is the processor

On an old NAS, an ARM board or a fast link, what you are measuring may be the CPU. Add `-V` so that the summary includes its usage on both ends, and check with `htop` whether one core is at 100% while the others rest. Versions before 3.16 use a single thread, so in them `-P 4` does not spread the work across cores. Debian 12 ships 3.12.

Do not put the server inside the router either. Generating the traffic costs it CPU, and that is not what it does when your packets merely pass through it.

## Over a VPN

Point at the IP the server has inside the VPN and compare, if you can, with the same test without the tunnel. The difference is the cost of encrypting and encapsulating, plus the detour if traffic goes through a relay instead of going direct. If ping works but transfers hang, suspect the [MTU](mtu_mss_values.md).

## When you finish, close it

A forgotten `iperf3 -s` lets anyone who reaches port 5201 fill your link. Never forward it from the router. For a single test, let it close itself:

```bash
iperf3 -s -1 --idle-timeout 300 -B 192.168.1.10
```

It serves one test and exits, gives up after 5 minutes if nobody shows up and only listens on the IP you give it. Next to each result, write down which machine was the server, the direction and whether you were on cable or air; a figure without that is no use for comparing a month later.

## Keep going

- The [full iperf3 page](https://docs.frikiteam.es/en/doc/networking/iperf3/) has authentication, server limits and the failure table.
- For a method with latency and loss, the [performance comparison](benchmarks.md).

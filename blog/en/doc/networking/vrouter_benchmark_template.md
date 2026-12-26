---
title: "How much can your virtual router take? Measure it before production"
description: "A test bench with two machines, iperf3 and ping, and a record sheet so today's numbers are still useful in six months."
updated: 2026-12-26
---

You have built a virtual router, it works, and someone asks whether it will cope with the office line and the VPN to the other site. The figures you find around belong to another hypervisor, another CPU and another configuration. The answer for yours comes from an afternoon of testing.

## The setup

You need two machines, one on each side of the router. The traffic has to go through it: if you run `iperf3` against the router itself, you measure how well it generates and receives packets, which is a different thing.

Before you start, shut down or move away anything that could compete for the hypervisor's CPU, and check that the MTU is the same at both ends. Write down everything that defines the scenario:

```text
Router and version:
Hypervisor:
vCPU / RAM:
Virtual NIC type (virtio, vmxnet3, e1000...):
Encryption (none, IPsec, WireGuard...):
Date:
```

It looks like bureaucracy until you upgrade, performance changes and you cannot remember which card you measured with last time.

## The measurements

On the machine on the far side, start the server:

```bash
iperf3 -s
```

From the first one, TCP with four streams for half a minute, in one direction and in the other:

```bash
iperf3 -c <server_ip> -P 4 -t 30
iperf3 -c <server_ip> -P 4 -t 30 -R
```

Run each three times. If the three do not look alike, do not average them yet: something is interfering, often another machine on the same host.

For loss and jitter you use UDP, stating the bitrate. Without `-b`, [iperf3 sends UDP at just 1 Mbit/s](https://software.es.net/iperf/invoking.html) and everything will look perfect.

```bash
iperf3 -c <server_ip> -u -b 300M -t 30
```

Latency is measured with `ping`:

```bash
ping -c 100 <server_ip>
```

Do it at rest and again while `iperf3` saturates the link. The second figure is what people will feel in a video call. To know how much the router adds, compare with both machines on the same segment, with no router in between.

Meanwhile, watch the CPU on the hypervisor. Throughput that falls short with one core at a hundred percent already tells you where the ceiling is.

If the router is going to terminate a VPN, repeat everything through the tunnel and record it separately. Mixing encrypted and unencrypted figures in the same column helps you decide nothing.

## Set the pass mark before measuring

With numbers in front of you, any result looks good enough. Write down beforehand what you need. For a small business, a reasonable starting point would be:

| Measure | Target |
| --- | --- |
| Unencrypted throughput | 1 Gbps or more |
| VPN throughput | 300 Mbps or more |
| Added latency | 5 ms or less |
| Loss | 0.5% or less |
| Average CPU | below 80% |

These are example targets, not results from any product. Start from what your line provides and what people are going to do with it.

## If you have high availability

Leave a continuous `ping` running, power off the active router and time how long traffic takes to come back. Also check whether open sessions, such as a download or an SSH connection, survive the switch. Do it three times, at an hour when a failure bothers nobody.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Next

The [full template](https://docs.frikiteam.es/en/doc/networking/vrouter_benchmark_template/) has the table for several runs, target profiles for home, small business and ISP, and a report model. If you are still choosing, there is the [round-up of virtual routers](vrouters.md).

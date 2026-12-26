---
title: "Tailscale vs NetBird: how to measure performance on your network"
description: "What differs between Tailscale and NetBird in the data path, and how to measure latency, throughput and CPU on your own machines"
tags: ['networking', 'vpn', 'benchmarks']
difficulty: intermediate
time: "45 minutes"
category: Networking
state: stable
prerequisites: [docker, linux-basics]
updated: 2026-12-26
last_reviewed: 2026-12-26
status: published
estimated_time: 4 min
---

# Tailscale vs NetBird: performance

Tailscale and NetBird both run on WireGuard, but that does not mean they perform the same on your network. This page **publishes no figures**: they depend on hardware, kernel, the path between your machines and whether the connection is direct or relayed. Here is what differs between them and how to measure it yourself.

## 🔍 What differs in the data path

| | Tailscale | NetBird |
|---|---|---|
| WireGuard on Linux | `wireguard-go`, in userspace | Kernel module if available, otherwise userspace |
| Without a direct connection | Peer relay or DERP servers | Relay service (WebSocket, since v0.29.0, replacing TURN) |
| Self-hosted control plane | With Headscale, an independent project | Yes, the project ships its servers |

Sources: [wireguard-go in Tailscale](https://tailscale.com/blog/more-throughput), [NetBird source code](https://github.com/netbirdio/netbird/blob/main/client/iface/iface_new_linux.go), [Tailscale relays](https://tailscale.com/kb/1232/derp-servers), [how NetBird works](https://docs.netbird.io/about-netbird/how-netbird-works).

## 🧪 Methodology

Measure both tools on the same pair of machines, at the same time of day and **one at a time**: both hand out addresses from the `100.64.0.0/10` range, and on Linux Tailscale drops traffic from that range that does not arrive on its own interface ([conflicts with other VPNs](https://tailscale.com/kb/1105/other-vpns)). Before measuring, check whether the connection is direct or relayed: comparing a direct one with a relayed one tells you nothing about the tool.

```bash
tailscale ping <peer>      # shows whether it answers directly or through a relay
netbird status -d          # "Connection type: P2P" or "Relayed"
```

## 🛠 Benchmark Scripts

### Environment Setup

```bash
#!/bin/bash
# setup_benchmark.sh

sudo apt update
sudo apt install -y iperf3 sysstat

# Install Tailscale and NetBird (do not connect both at once)
curl -fsSL https://tailscale.com/install.sh | sh
curl -fsSL https://pkgs.netbird.io/install.sh | sh
```

### Measurement Script

```bash
#!/bin/bash
# benchmark.sh <peer IP on the active VPN>
# The peer needs `iperf3 -s`
set -euo pipefail
target="$1"

ping -c 20 "$target"             # latency
iperf3 -c "$target" -t 30        # TCP, one stream
iperf3 -c "$target" -t 30 -P 10  # TCP, ten streams
iperf3 -c "$target" -t 30 -R     # reverse direction
```

While `iperf3` runs, watch CPU on both ends with `mpstat -P ALL 1`. Repeat several times and write down each client version, kernel, hardware and connection type; without that the result cannot be compared.

## 🎯 How to decide

If both give you the latency and throughput you need, decide on everything else: who runs the control plane, how it integrates with your identity provider and what its access policies allow.

## 🔗 References

- [Tailscale Documentation](https://tailscale.com/kb/)
- [NetBird Documentation](https://docs.netbird.io/)
- [WireGuard Performance](https://www.wireguard.com/performance/)
- [VPN Overlay Networks Comparison](https://docs.frikiteam.es/en/doc/networking/vpn_overlay_comparison/)

- [VPN Overlay Networks Comparison](https://docs.frikiteam.es/doc/networking/vpn_overlay_comparison/)
- [Tailscale: installation and basic configuration](tailscale.md)
- [NetBird: basic installation and configuration](netbird.md)
- [VPN Overlay Comparison: Tailscale vs NetBird vs ZeroTier](vpn_overlay_comparison.md)

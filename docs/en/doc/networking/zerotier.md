---
title: "ZeroTier: installation and basic configuration"
description: "Basic installation and configuration of ZeroTier: encrypted L2/L3 virtual networks to connect hosts and distributed labs."
tags: ['networking', 'vpn']
updated: 2026-12-26
difficulty: advanced
estimated_time: 5 min
category: Networking
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Basic DevOps knowledge"
  - "Networking fundamentals"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# ZeroTier: installation and basic configuration

> ZeroTier provides easy-to-deploy L2/L3 virtual networks between devices.

## ZeroTier architecture

There are two separate pieces. The root servers (the *planet*, run by ZeroTier) help nodes find each other and relay traffic when there is no direct path. The network controller, either ZeroTier's console or your own, decides who is a member, which IP it gets and which rules and routes apply. Once a direct path exists, traffic goes encrypted from node to node.

## Requirements

- Debian/Ubuntu or equivalent with `curl` and `sudo`
- Access to `https://central.zerotier.com` (or `my.zerotier.com` for older accounts) or your own controller

## Installation

```bash
curl -s https://install.zerotier.com | sudo bash
```

Check the service:

```bash
sudo zerotier-cli -v
sudo systemctl status zerotier-one
```

## Join a network

1. Create a network at `central.zerotier.com` (older accounts: `my.zerotier.com`; take note of the Network ID)
2. On the host, join the network using that ID:

```bash
sudo zerotier-cli join <NETWORK_ID>
```

3. Authorize the member from the web console (Members → Authorize)

4. Verify the interface and connectivity:

```bash
ip -br a | grep zt
ping <peer_ip>
```

## Autostart and logs

```bash
sudo systemctl enable --now zerotier-one
journalctl -u zerotier-one -f
```

## Hardening and useful config

- Managed routes: define subnets on the network so ZeroTier installs them automatically on authorized members.
- Basic flow rules to restrict traffic, minimal example (ping and SSH between members). The engine is stateless, so replies have to be allowed too:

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

- MTU: it is set in the network configuration, on the controller; the default is 2800.

### systemd override

```bash
sudo systemctl edit zerotier-one
```
Content:

```ini
[Unit]
After=network-online.target
Wants=network-online.target
```

Apply:

```bash
sudo systemctl daemon-reload
sudo systemctl restart zerotier-one
```

## Notes

- Configure managed routes and IP assignment from the web console
- Avoid subnet overlap with the local network

## Containerized examples (Docker)

### Connect your containers to the VPN

- Option 1 (host networking): ZeroTier with `--network host` creates a `zt*` interface on the host.
- Option 2 (sidecar): share the network namespace with your app:

```bash
docker run -d --name zerotier \
  --cap-add NET_ADMIN --device /dev/net/tun \
  -v zt_state:/var/lib/zerotier-one \
  --network container:myapp \
  zerotier/zerotier:latest <NETWORK_ID>
```

- Option 3 (router container): enable NAT inside the ZeroTier container so a Docker network can reach the VPN (iptables MASQUERADE).

## References

- [ZeroTier: documentation](https://docs.zerotier.com/)
- [VPN Overlay Comparison: Tailscale vs NetBird vs ZeroTier](vpn_overlay_comparison.md)
- [Quick comparison: NetBird vs Tailscale vs ZeroTier](compare.md)
- [Tailscale: installation and basic configuration](tailscale.md)
- [NetBird: basic installation and configuration](netbird.md)
- [Migration from Traditional VPN to Mesh Networking](vpn_to_mesh_migration.md)

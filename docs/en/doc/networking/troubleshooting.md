---
title: "Troubleshooting (Networking)"
description: "Methodology and key commands for Linux network troubleshooting: ip, ss, tcpdump, dig, mtr, and layer-by-layer checks."
tags: ['networking', 'troubleshooting', 'linux']
category: Networking
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: intermediate
status: published
estimated_time: 1 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Networking fundamentals"
---

# Troubleshooting (Networking)

## No connectivity between peers

- Ensure both peers are online and authorized
- Check local firewalls (ufw/nftables/iptables)
- Avoid concurrent VPNs competing for routes/WireGuard

Useful commands:

```bash
ip -br a
ip r
ping <peer_ip>
traceroute <peer_ip>
```

## MTU and fragmentation

- Symptoms: slow SSH, drops, large packets failing
- Tune MTU on the VPN interface and/or bridge

```bash
# 1280 is already the Tailscale default: go lower only if the path takes less
sudo ip link set dev tailscale0 mtu 1280 || true
sudo ip link set dev ztXXXXXX mtu 1400 || true
```

## DNS

- Confirm the active resolver is the expected one (`resolvectl status`)
- If using VPN-provided DNS, enable DNS management on the client

## Overlapping routes

- Avoid subnet overlap between LAN and VPN
- Review advertised routes and metrics priority

## systemd boot order

- Ensure dependency on `network-online.target` in the VPN service
- Use `systemctl edit <service>` and add:

```ini
[Unit]
After=network-online.target
Wants=network-online.target
```

## References

- [ping(8)](https://manpages.debian.org/stable/iputils-ping/ping.8.en.html)
- [mtr(8)](https://manpages.debian.org/stable/mtr/mtr.8.en.html)
- [dig(1)](https://manpages.debian.org/stable/bind9-dnsutils/dig.1.en.html)
- [ip-route(8)](https://manpages.debian.org/stable/iproute2/ip-route.8.en.html)
- [systemd: network online](https://systemd.io/NETWORK_ONLINE/)
- [ICMP/ARP/NDP Protocols](protocolos_icmp_arp_ndp.md)

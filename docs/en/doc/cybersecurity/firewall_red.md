---
title: "Firewall and Network Security"
description: "Configuring Linux firewalls (UFW, iptables, nftables) and intrusion detection with Suricata and Zeek on servers and containers."
tags: ['cybersecurity', 'firewall', 'networking', 'siem']

updated: 2027-01-02
last_reviewed: 2026-12-26
difficulty: intermediate
category: Cybersecurity
status: published
estimated_time: 15 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Intermediate Linux"
---

## The problem

Bringing up a service on a Linux server without filtering what comes in and goes out leaves admin ports, databases and daemons exposed to the outside — and once Docker enters the picture, its NAT rules can bypass the host firewall silently. Here we go through locking down the perimeter with UFW, iptables and nftables, and pairing it with intrusion detection (Suricata and Zeek) on servers and containers.

## Prerequisites

- Basic networking knowledge (TCP/IP, ports, protocols).
- Access to a Linux server (Ubuntu/Debian/CentOS).
- Familiarity with terminal commands.

## Firewalls on Linux

### UFW (Uncomplicated Firewall)

Simplified interface for iptables, recommended for beginners.

#### Installation and Basic Configuration

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install ufw

# Default policy and rules first
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Enable last: turning UFW on without allowing SSH locks you out
sudo ufw enable
```

#### Advanced Rules

```bash
# Allow port range
sudo ufw allow 3000:4000/tcp

# Allow from a specific IP
sudo ufw allow from 192.168.1.100 to any port 22

# Rate-limit SSH connections
sudo ufw limit ssh

# Show status
sudo ufw status verbose
```

### iptables

Classic tool for configuring the firewall in the Linux kernel.

#### Basic Syntax

```bash
# Show current rules
sudo iptables -L -n

# Allow loopback
sudo iptables -A INPUT -i lo -j ACCEPT

# Allow established connections
sudo iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Allow SSH
sudo iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# Default policy
sudo iptables -P INPUT DROP
sudo iptables -P FORWARD DROP
sudo iptables -P OUTPUT ACCEPT

# IPv6 is separate: without these rules, everything stays open over IPv6
sudo ip6tables -A INPUT -i lo -j ACCEPT
sudo ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo ip6tables -A INPUT -p ipv6-icmp -j ACCEPT   # without ICMPv6, IPv6 stops working
sudo ip6tables -A INPUT -p udp -s fe80::/10 --dport 546 -j ACCEPT   # DHCPv6
sudo ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT
sudo ip6tables -P INPUT DROP
sudo ip6tables -P FORWARD DROP
sudo ip6tables -P OUTPUT ACCEPT

# Save rules
# (iptables-persistent removes UFW: use one or the other)
sudo apt install iptables-persistent
sudo netfilter-persistent save
```

### nftables

Modern replacement for iptables, more efficient and readable.

#### Basic Example

```bash
# Create table
sudo nft add table inet filter

# Create chains
sudo nft add chain inet filter input { type filter hook input priority 0 \; }
sudo nft add chain inet filter output { type filter hook output priority 0 \; }

# Rules
sudo nft add rule inet filter input iif lo accept
sudo nft add rule inet filter input ct state established,related accept
sudo nft add rule inet filter input tcp dport 22 accept
# Without ICMPv6, IPv6 stops working
sudo nft add rule inet filter input meta l4proto { icmp, ipv6-icmp } accept
sudo nft add rule inet filter input drop

# Show rules
sudo nft list ruleset
```

## Intrusion Detection Tools (IDS)

### Suricata

Open-source IDS/IPS, similar to Snort but more modern.

#### Installation

```bash
# Ubuntu
sudo apt install suricata

# Configure interface
sudo suricata -c /etc/suricata/suricata.yaml -i eth0
```

#### Basic Configuration

```yaml
# /etc/suricata/suricata.yaml
vars:
  address-groups:
    HOME_NET: "[192.168.0.0/16,10.0.0.0/8,172.16.0.0/12]"

rule-files:
  - suricata.rules
  - custom.rules
```

#### Custom Rules

```text
# custom.rules file
alert tcp any any -> $HOME_NET 22 (msg:"SSH connection attempt"; sid:1000001; rev:1;)
```

#### Operating Modes

```bash
# IDS mode (detection only)
suricata -c suricata.yaml -i eth0

# IPS mode (prevention): traffic goes through NFQUEUE and only "drop" rules block.
# The rules go in a separate table evaluated AFTER the firewall.
# Do not use "iptables -I INPUT -j NFQUEUE": whatever Suricata accepts (or the bypass, when it
# is not running) skips the rest of the chain, default DROP included
sudo nft add table inet ips
sudo nft add chain inet ips input { type filter hook input priority 10 \; }
sudo nft add chain inet ips output { type filter hook output priority 10 \; }
sudo nft add rule inet ips input queue num 0 bypass
sudo nft add rule inet ips output queue num 0 bypass
sudo suricata -c /etc/suricata/suricata.yaml -q 0
```

### Zeek (formerly Bro)

Network analysis framework focused on security.

#### Installation and Usage

```bash
# Install from the project repository (Ubuntu 24.04 example)
echo 'deb https://download.opensuse.org/repositories/security:/zeek/xUbuntu_24.04/ /' | sudo tee /etc/apt/sources.list.d/security:zeek.list
curl -fsSL https://download.opensuse.org/repositories/security:zeek/xUbuntu_24.04/Release.key | gpg --dearmor | sudo tee /etc/apt/trusted.gpg.d/security_zeek.gpg > /dev/null
sudo apt update
sudo apt install zeek-8.0

# Run (logs are written to the current directory)
sudo /opt/zeek/bin/zeek -i eth0 local

# View logs
tail -f conn.log
```

## Use in Containers

### Docker

```bash
# Run container with host network (less secure)
docker run --network host nginx

# Better: use bridge networks and publish specific ports
docker run -p 8080:80 nginx

# Careful: ports published by Docker bypass UFW rules.
# Publish anything that must not be reachable from outside on localhost only
docker run -p 127.0.0.1:8080:80 nginx
```

### Kubernetes

```yaml
# Network Policy to restrict traffic
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-web
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: api
    ports:
    - protocol: TCP
      port: 80
```

## Best Practices

- **Least Privilege principle:** Allow only what is necessary.
- **Monitoring:** Firewall logs and alerts.
- **Updates:** Keep rules and IDS signatures up to date.
- **Testing:** Test rules before applying them in production.

## Troubleshooting

```bash
# View UFW logs
sudo tail -f /var/log/ufw.log

# View Suricata logs
sudo tail -f /var/log/suricata/fast.log

# View active connections
sudo ss -tuln
sudo netstat -tuln
```

## References

- [UFW Documentation](https://help.ubuntu.com/community/UFW)
- [iptables Tutorial](https://netfilter.org/documentation/)
- [nftables Wiki](https://wiki.nftables.org/)
- [Suricata User Guide](https://suricata.readthedocs.io/)
- [Zeek Documentation](https://docs.zeek.org/)
- [nftables + fail2ban — Wall and doorman](nftables_fail2ban.md)
- [OPNsense (virtual router/firewall)](../networking/vrouter_opnsense.md)
- [Zero Trust in Practice](zero_trust.md)
- [Common Port Tables](../networking/tablas_puertos_comunes.md)

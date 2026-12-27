---
title: "nmap to audit your own network"
description: "Using nmap defensively: device inventory, open ports, service versions, comparison with ndiff against an approved snapshot, scheduled runs and cross-checking with ss."
keywords: "nmap, ndiff, network inventory, open ports, versions, ss, audit, systemd timer, home network"
tags: ['cybersecurity', 'networking', 'hardening']
updated: 2026-12-27
difficulty: beginner
estimated_time: 15 min
category: Cybersecurity
status: published
last_reviewed: 2026-12-27
prerequisites:
  - "A network you own or written permission to scan it"
  - "A terminal with sudo"
  - "Basics of IP, TCP and UDP ports"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# nmap to audit your own network

## The problem

At home or in a small office, things pile up: a TV, a smart plug, a NAS, a test virtual machine, a container publishing a port. A year later nobody knows what is connected or what is listening. You cannot protect what you have not written down.

`nmap` answers three questions from the network: which devices are there, which ports they have open and what seems to be behind each one. With `ndiff` you answer the fourth, which is the useful one in the long run: what has changed.

!!! danger "Only your own networks or with permission"
    Scan only machines you administer or are expressly authorised to test. A building's shared network, your workplace without being asked, a hotel network or a stranger's IP on the internet are not. The legal consequences depend on the country; nmap covers them on its [legal issues page](https://nmap.org/book/legal-issues.html). A scan can also upset fragile embedded devices: the first time, do it when an outage would not hurt.

This page is about defensive use. The phases of a pentest and what comes after finding a service are in [Basic Pentesting](pentesting_basico.md).

## 📋 Table of Contents

- [Installation](#installation)
- [Device inventory](#device-inventory)
- [Open ports](#open-ports)
- [What each state means](#what-each-state-means)
- [Service versions](#service-versions)
- [Cross-checking with ss](#cross-checking-with-ss)
- [Comparing with ndiff](#comparing-with-ndiff)
- [Scheduling it](#scheduling-it)
- [Troubleshooting](#troubleshooting)
- [Good practices](#good-practices)
- [References](#references)

## Installation

```bash
sudo apt install nmap ndiff   # Debian and Ubuntu: ndiff has its own package
brew install nmap             # macOS with Homebrew
```

On other distributions the name of the `ndiff` package may differ; check with your package manager.

## Device inventory

First find out what your subnet is (`ip -br addr` on Linux, `ifconfig` on macOS). The examples use `192.168.1.0/24`: replace it with yours.

```bash
sudo nmap -sn 192.168.1.0/24
```

`-sn` discovers devices without scanning ports. Use `sudo`: on the local network, with privileges, nmap asks over ARP, which a device has to answer even if its firewall ignores pings, and you also get the MAC address and the associated vendor. Without privileges it only tries TCP connections to ports 80 and 443, and it misses devices.

ARP does not cross routers. Each VLAN or subnet is scanned separately, and from outside it you will not see MAC addresses.

With the result, make a list: IP, MAC, what it is and who looks after it. Whatever you cannot identify is the first job. Bear in mind that sleeping phones and laptops may not show up, and that many use a random MAC on each network.

## Open ports

```bash
sudo nmap -sS 192.168.1.10              # the 1000 most common TCP ports
sudo nmap -sS -p- 192.168.1.10          # all 65535
sudo nmap -sU --top-ports 100 192.168.1.10   # the 100 most common UDP ports
sudo nmap -sS -p 22,80,443 192.168.1.0/24    # specific ports across the network
```

`-sS` (SYN) does not complete the connection and needs privileges. Without `sudo`, nmap uses `-sT`, which does complete it.

The default scan **does not look at every port**. An admin panel on 8006 or 9443 may be left out, so every now and then run `-p-` against the machines that matter.

UDP is slow and ambiguous: a port that does not answer may be open or filtered. Stick to the common ones.

If your network has IPv6, a device may be listening there on things it does not listen on over IPv4, or have different firewall rules. It is scanned separately, address by address:

```bash
sudo nmap -6 -sS 2001:db8::10
```

## What each state means

| State | Meaning |
|---|---|
| `open` | An application is accepting connections |
| `closed` | The device answers, but nothing listens on that port |
| `filtered` | A filter prevents knowing whether it is open |
| `open\|filtered` | They cannot be told apart (typical with UDP) |

Add `--reason` to see which response nmap relies on, and `--open` to show only open ports.

The result depends on **where** you look from. A firewall may let your laptop through and block the guest network. Scan from the place you are worried about.

## Service versions

```bash
sudo nmap -sS -sV 192.168.1.10
```

`-sV` talks to each open port to identify the service. Without it, the name in the `SERVICE` column comes from a table of common ports and may have nothing to do with what is there.

The version is a clue, not a verdict. Distributions such as Debian or RHEL apply security patches without changing the visible version number, so an old number does not prove it is vulnerable. Check it on the machine with the package manager or with a [vulnerability scanner](escaneo_vulnerabilidades.md).

By default, version detection skips TCP port 9100, because some printers print whatever they receive there.

## Cross-checking with ss

`nmap` sees what is reachable from outside; `ss` sees what listens inside. Crossing the two is what uncovers mistakes. On the Linux machine you scanned:

```bash
sudo ss -tlnp    # TCP listening, with the process
sudo ss -ulnp    # UDP
```

Look at the local address column. `127.0.0.1` or `[::1]` is only reachable from the machine itself; `0.0.0.0`, `[::]` or `*` means all interfaces.

| `ss` | `nmap` from another machine | Reading |
|---|---|---|
| Listening on all | `open` | Exposed. Does it need to be? |
| Listening on all | `filtered` | The firewall covers it; if the firewall goes down, it is exposed |
| Listening on `127.0.0.1` | `closed` | Correct, local only |
| Nothing listening | `open` | Something forwards the port (container or firewall NAT), or it is not the machine you think |

Ports published by Docker deserve attention: they are handled with their own NAT rules and can bypass what you thought you had closed with `ufw`. See [Docker security](../docker/docker_security.md).

To close what is not needed, the best option is to stop the service or bind it to `127.0.0.1`. The firewall is the second layer: [nftables and fail2ban](nftables_fail2ban.md).

!!! note "Do not scan a machine from itself"
    The traffic does not go out through the network card and inbound rules are not evaluated the same way. Use another machine.

## Comparing with ndiff

Save a snapshot in XML and compare it with the next one, taken **with the same options and from the same machine**:

```bash
sudo nmap -sS -sV -oX base.xml 192.168.1.0/24
# days later
sudo nmap -sS -sV -oX hoy.xml 192.168.1.0/24
ndiff base.xml hoy.xml
```

Lines with `-` were in the first snapshot and not in the second; those with `+` are new. `ndiff` reports changes in hosts, ports, service versions and operating system detection. `-v` also includes what does not change and `--xml` gives output to process.

The exit code is useful for automation: 0 if there are no differences, 1 if there are, and 2 on an error, such as a file that does not exist.

`-oA prefix` saves the normal, XML and *grepable* formats at once, handy if you also want to read the result.

## Scheduling it

Comparing against the previous day's snapshot means a change is reported once and disappears. It is better to compare against an **approved snapshot**: the warning repeats until you review it.

```bash
#!/usr/bin/env bash
# /usr/local/sbin/foto-red.sh
set -euo pipefail

RED="${RED:-192.168.1.0/24}"            # your network
DIR="${DIR:-/var/lib/foto-red}"
OPCIONES="${OPCIONES:--sS -sV}"

mkdir -p "$DIR"
hoy="$DIR/$(date +%F_%H%M%S).xml"
# shellcheck disable=SC2086
nmap $OPCIONES -oX "$hoy" "$RED" > /dev/null

if [ ! -f "$DIR/base.xml" ]; then
    cp "$hoy" "$DIR/base.xml"
    echo "Baseline created at $DIR/base.xml. Review it."
    exit 0
fi

rc=0
cambios=$(ndiff "$DIR/base.xml" "$hoy") || rc=$?
case $rc in
    0) echo "No changes" ;;
    1) echo "Changes against the baseline (snapshot: $hoy)"; echo "$cambios" ;;
    *) echo "ndiff failed" >&2; exit "$rc" ;;
esac
```

It runs as root, because of ARP and the SYN scan, with a systemd timer:

```ini
# /etc/systemd/system/foto-red.service
[Unit]
Description=Compare the network with the approved snapshot
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/foto-red.sh
```

```ini
# /etc/systemd/system/foto-red.timer
[Unit]
Description=Weekly network snapshot

[Timer]
OnCalendar=weekly
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo chmod 700 /usr/local/sbin/foto-red.sh
sudo systemctl daemon-reload
sudo systemctl enable --now foto-red.timer
sudo systemctl start foto-red.service        # first run: creates the baseline
journalctl -u foto-red.service
```

The result stays in the journal, and nobody reads the journal for fun: send the output wherever you do look (email, Telegram, your monitoring). When a change is legitimate, copy the new snapshot over `base.xml`. The snapshots are a map of your network, so do not push them to a public repository. More on timers in [Systemd](../linux/systemd.md).

## Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| Devices missing with `-sn` | No `sudo`, another subnet or a sleeping device | Use `sudo`, scan each subnet and repeat |
| `Host seems down` on a machine that exists | It does not answer discovery probes | Add `-Pn` |
| Everything shows as `filtered` | A firewall drops the probes | Scan from another point and compare with `ss` |
| The scan never finishes | `-p-` or `-sU` against the whole network | Narrow ports and hosts |
| `ndiff` reports changes every time | Devices coming and going, DHCP addresses | Reserve IPs on the router or scan only fixed ones |
| `ndiff: command not found` | Separate package | Install `ndiff` |

## Good practices

- **Permission first.** If the network is not yours, in writing.
- **Same options in every snapshot**, or `ndiff` will compare different things.
- **An open port needs an owner.** If nobody knows what it is for, close it.
- **Approve the baseline carefully**: if it already contains something it should not, it will never warn.
- **Do not trust a single view**: nmap from outside and `ss` from inside.

## References

- [Nmap Reference Guide](https://nmap.org/book/man.html)
- [Host discovery](https://nmap.org/book/man-host-discovery.html) · [Port states](https://nmap.org/book/man-port-scanning-basics.html)
- [Version detection](https://nmap.org/book/man-version-detection.html)
- [ndiff manual](https://nmap.org/book/ndiff-man.html)
- [Basic Pentesting](pentesting_basico.md) · [Vulnerability scanning](escaneo_vulnerabilidades.md)
- [nftables and fail2ban](nftables_fail2ban.md) · [Systemd](../linux/systemd.md)

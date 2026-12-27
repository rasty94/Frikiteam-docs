---
title: "Know what is on your network and find out when it changes, with nmap"
description: "Device inventory, open ports and a scheduled ndiff comparison so that a new service does not go unnoticed."
updated: 2026-12-27
---

A TV, a couple of smart plugs, the NAS, a virtual machine you set up to try something, a container publishing a port. Could you say right now how many devices are on your network and what is listening on each one? With `nmap` you can answer that in an afternoon, and with a small script it tells you when the answer changes.

First of all: scan only networks you own or have express permission for. Your workplace's without being asked, a hotel's or a stranger's IP do not count. The legal implications depend on the country and nmap explains them on its [page about it](https://nmap.org/book/legal-issues.html).

## First, who is there

```bash
sudo nmap -sn 192.168.1.0/24    # replace with your subnet
```

It does not look at ports, it only discovers devices. The `sudo` matters: on your local network it lets nmap ask over ARP, which a device answers even if its firewall ignores pings, and it also gives you the MAC and vendor. Write down what each thing is. Whatever you cannot identify is the first thing to investigate, and remember that a sleeping phone may not show up.

## Then, what is listening

```bash
sudo nmap -sS -sV 192.168.1.10
```

`-sS` scans TCP ports and `-sV` asks each one what it is. By default these are only the 1000 most common ones, so against the machines you care about run `-p-` now and then, which walks through all of them. An admin panel on an odd port is exactly what slips through.

Do not take the version as a verdict. Debian or RHEL fix flaws without changing the number seen from outside, so an old number does not prove there is a vulnerability.

On Linux machines, compare with what the system itself says:

```bash
sudo ss -tlnp
```

If a service listens on `127.0.0.1`, it must not be visible from outside. If it listens on `0.0.0.0` and nmap marks it `filtered`, the firewall is covering it, and it is worth asking why it listens there. The case most worth looking at is the opposite one: nmap sees an open port and `ss` shows nothing. It is usually a NAT forward, from containers for instance; Docker publishes ports with its own rules that can bypass `ufw`.

## Finding out about changes

Today's inventory gets old. `ndiff` compares two scans saved as XML:

```bash
sudo nmap -sS -sV -oX base.xml 192.168.1.0/24
# a week later
sudo nmap -sS -sV -oX hoy.xml 192.168.1.0/24
ndiff base.xml hoy.xml
```

What appears with `+` is new and what carries `-` has disappeared. On Debian and Ubuntu `ndiff` is installed as a separate package.

To automate it, I would not compare each snapshot with the previous one, because the change is reported once and the next day it is already normal. Better a baseline you have reviewed: the warning repeats until you decide whether it is legitimate, and then you update the baseline. `ndiff` exits with code 0 if there are no differences, 1 if there are and 2 if it fails, which is enough for a short script run by a weekly systemd timer. The full script and units are in the documentation.

Two things will make noise. Devices that come and go, and those that change IP through DHCP. If you reserve addresses on the router for the fixed ones, or limit the scan to that range, the warning means something again. And send the output somewhere you read; a result buried in the journal is like having nothing.

The snapshots are a floor plan of your network: store them as such and out of public repositories.

If the review turns up a port nobody can justify, stop the service or bind it to `127.0.0.1`. The firewall comes afterwards, as a second barrier.

## Keep going

- The [full nmap page](https://docs.frikiteam.es/en/doc/cybersecurity/nmap/) includes the script, the timer and the port state table.
- If you want to see what is done with a service once found, in your lab, [Basic pentesting](pentesting_basico.md).

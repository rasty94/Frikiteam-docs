---
title: "Freshly installed Linux server: what to close before putting it to work"
description: "An order for hardening a new Linux box without breaking it: patches, access, firewall, listening services, kernel settings and an audit with Lynis."
updated: 2026-12-26
---

You have just installed the server and want to put on it what it came to do. If you leave hardening for later it never happens, and the eighty-item lists going around do not help either: applied all at once they break things and you do not know which one did it.

I would do it in this order, checking each step before the next. The examples are for Debian and Ubuntu, with the RHEL and Rocky differences where they matter.

## Patches, and keep them coming

```bash
sudo apt update && sudo apt upgrade
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

On RHEL and derivatives there is a trap. The `dnf-automatic.timer` found in many guides, [with the default configuration](https://dnf.readthedocs.io/en/latest/automatic.html), does not install the updates. This is the one that does:

```bash
sudo dnf install dnf-automatic
sudo systemctl enable --now dnf-automatic-install.timer
```

## One user and one door

Create a user with `sudo`, give it your SSH key and check you can log in with it. Then disable `root` access and passwords. The procedure, including how not to lock yourself out, is in [SSH security](../linux/ssh_security.md).

A warning about "strong cryptography" recipes: pinning `KexAlgorithms` by hand with a copied list can leave you worse off than touching nothing. OpenSSH 10.0 uses by default a key exchange [resistant to quantum computers](https://www.openssh.org/pq.html), and an old list removes it.

## The firewall

Everything closed inbound except what you are going to serve. Allow SSH **before** enabling it:

```bash
sudo apt install ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw limit 22/tcp comment 'SSH'
sudo ufw allow 443/tcp comment 'HTTPS'
sudo ufw enable
sudo ufw status verbose
```

`limit` allows the connection and slows down whoever opens many in a row. If your SSH is on another port, use that one. On the RHEL family the equivalent is `firewalld`. And if you use Docker, bear in mind that the ports it publishes [bypass ufw rules](https://docs.docker.com/engine/network/packet-filtering-firewalls/#docker-and-ufw).

## What is already listening

```bash
sudo ss -tulpn
systemctl list-units --type=service --state=running
```

This is the step that teaches you the most. For each port, ask yourself whether you need it. If not, remove it with `sudo systemctl disable --now name`. Whatever only the machine itself uses, such as a local database, should listen on `127.0.0.1`.

## A few kernel settings

In `/etc/sysctl.d/99-hardening.conf`:

```ini
net.ipv4.conf.all.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.tcp_syncookies = 1
fs.suid_dumpable = 0
```

Load them with `sudo sysctl --system`. Many lists add `net.ipv4.ip_forward = 0`. It is right on a server that routes nothing, but it breaks Docker networking, a VPN or a router. Check what your machine does before copying it.

On SELinux and AppArmor my advice is short: leave them on. When something fails because of them, adjust the policy for that service instead of switching them off for the whole system.

## Let a tool review it

```bash
sudo apt install lynis
sudo lynis audit system
```

[Lynis](https://cisofy.com/lynis/) walks through the system and returns suggestions, with the detail in `/var/log/lynis.log`. Do not apply them all: each one is a question about whether it makes sense on this server. The useful part is running it now, keeping the result and repeating it in a few months to see what has loosened.

If you have to comply with a specific standard, such as the CIS profiles, that is a job for OpenSCAP and for a document stating which exceptions you accept and why.

One thing is missing that no port audit shows: a backup you have restored at least once. No amount of hardening gives you the data back.

## Going further

- [The full hardening page](https://docs.frikiteam.es/en/doc/cybersecurity/hardening_linux/): auditd, AIDE, 2FA, firewalld and the Ansible playbook.
- [Your first Ansible playbook](../ansible/ansible_base.md), so you don't repeat this by hand on every server.
- [Unattended upgrades](../linux/unattended_upgrades.md), to fine-tune what installs itself.
- [nftables and fail2ban](nftables_fail2ban.md), if you want to write your own rules.

---
title: "Port knocking and SPA on Rocky Linux 10 and RHEL: firewalld and SELinux"
description: "Invisible SSH on Rocky Linux 10, RHEL 10 or AlmaLinux 10: a new port with SELinux, firewalld with ipsets that expire, knockd and fwknop from EPEL, and why fwknop's native firewalld mode opens nothing. Tested on Rocky Linux 10.3."
keywords: "port knocking, fwknop, spa, knockd, rocky linux, rhel, almalinux, firewalld, ipset, rich rule, selinux, semanage, epel, ssh, hardening"
tags: ['cybersecurity', 'firewall', 'hardening']
updated: 2026-12-13
difficulty: intermediate
estimated_time: 24 min
category: Cybersecurity
status: published
last_reviewed: 2026-12-13
prerequisites:
  - "A Rocky Linux 10, RHEL 10 or AlmaLinux 10 server with key-based SSH access and an alternative console (web, KVM or rescue)"
  - "[Automatic rollback](../linux/vuelta_atras_automatica.md)"
  - "[SSH Security](../linux/ssh_security.md)"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Port knocking and SPA on Rocky Linux 10 and RHEL: firewalld and SELinux

## The problem

You have a server running Rocky Linux, RHEL or AlmaLinux and you want its SSH to answer nobody except whoever knocks first. Maybe you have already read [how I set it up on Ubuntu](port_knocking.md) and saw that everything there is hand-written nftables and `ssh.socket`. On RHEL the idea is the same, but almost every piece changes: SELinux decides which ports `sshd` may listen on, the natural firewall is firewalld, knockd and fwknop come from EPEL, and the fwknop mode meant for firewalld opens nothing.

This page goes from start to finish on Rocky Linux 10: SSH on 65022, a firewalld that drops everything, port knocking with knockd and Single Packet Authorization (SPA) with fwknop. Why SPA and not just knocking, and which alternatives exist (the first one, not exposing SSH and getting in through a VPN), is covered on the [Ubuntu page](port_knocking.md#the-options-from-least-to-most).

!!! note "Where it was tested"
    Everything here was tested on 13 December 2026 on a freshly created instance with the official **Rocky Linux 10.3** cloud image: OpenSSH 9.9p1, firewalld 2.4.3, nftables 1.1.5, knock-server 0.8-11.el10_1 and fwknop 2.6.11-4.el10_1 (both from EPEL), selinux-policy 42.1.27 and SELinux in `Enforcing`, with a Mac as the client. The machine was an instance from [SOAX](https://airetech.es/cloud/publica/computacion/), the cloud provider I trust. It should apply equally to RHEL 10 and AlmaLinux 10, which share packages, SELinux and firewalld, but I only checked it on Rocky. The IPs are documentation addresses (`203.0.113.10` the server, `198.51.100.7` your home).

## 📋 Table of Contents

- [What changes compared to Ubuntu](#what-changes-compared-to-ubuntu)
- [Before touching anything: the rollback](#before-touching-anything-the-rollback)
- [Step 1: SSH on 65022, SELinux first](#step-1-ssh-on-65022-selinux-first)
- [Step 2: a firewalld that drops everything](#step-2-a-firewalld-that-drops-everything)
- [Step 3: knockd with firewalld](#step-3-knockd-with-firewalld)
- [Step 4: fwknop with firewalld](#step-4-fwknop-with-firewalld)
- [Reboot and one remaining detail](#reboot-and-one-remaining-detail)
- [Troubleshooting](#troubleshooting)
- [Best practices](#best-practices)
- [References](#references)

## What changes compared to Ubuntu

| | Ubuntu 26.04 | Rocky Linux 10.3 |
|---|---|---|
| How SSH starts | `ssh.socket` (systemd listens on the port) | `sshd.service` (`sshd` listens) |
| Changing the port | `daemon-reload` + `restart ssh.socket` | **SELinux**: `semanage port` + `restart sshd` |
| Firewall in the image | nftables installed, no rules | None (neither firewalld nor nftables) |
| The natural choice | nftables by hand | firewalld (nftables underneath) |
| knockd / fwknop | Ubuntu repositories | **EPEL**: `knock-server`, `fwknop` |
| fwknopd capture | No libpcap: UDP server | With libpcap: **no need to open the UDP port** |
| Opens the firewall with | iptables (useless here) | `firewall-cmd --direct` (does not work either, see below) |
| Extra to watch | — | Cockpit listening on 9090 |

If you only want the result, do steps 1, 2 and 4. knockd (step 3) is good for understanding the idea, but its sequence travels in the clear and anyone who sees it can replay it.

## Before touching anything: the rollback

Everything below changes SSH or the firewall on a machine you only reach over SSH. One mistake and you are locked out. Before you start:

1. **Check that you have an alternative console** (the provider's web console, KVM or rescue mode).
2. **Always test from a new connection**, never from the open session: firewalld accepts traffic from already established connections, so your session stays alive even after you have closed the door to everything else. It is the most common trap.
3. **Arm the rollback before every change**: a systemd timer that, unless you cancel it within 5 minutes, takes the machine back to the last good state.

On Rocky, saving the nftables rules is not enough: firewalld keeps its configuration in `/etc/firewalld` and reloads it when it restarts, and with SELinux the restored files must keep their context. That is why I use two scripts. `guardar-estado` takes the snapshot of the good state: `/etc/ssh/sshd_config.d`, `/etc/firewalld`, the rules currently loaded and which services were active. `restaurar-estado` puts it back: it loads the rules by hand, restores the files, runs `restorecon` on them, restarts `sshd` and leaves each service as it was. I explain both, line by line, in [Automatic rollback](../linux/vuelta_atras_automatica.md#rocky-linux-with-firewalld). They use `nft`: if `command -v nft` prints nothing, install it first with `sudo dnf install nftables`.

```bash
# Before every change: snapshot of the good state and rollback timer
sudo /usr/local/sbin/guardar-estado
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  /usr/local/sbin/restaurar-estado

# ...risky change, and test from ANOTHER terminal...

# If you get in: cancel it and save the new state as the good one
sudo systemctl stop vuelta-atras.timer
sudo /usr/local/sbin/guardar-estado
```

The scripts are called by their full path on purpose: RHEL's `sudo` does not look in `/usr/local/sbin`, because its `secure_path` does not include it.

## Step 1: SSH on 65022, SELinux first

With SELinux in `Enforcing`, `sshd` can only listen on ports of type `ssh_port_t`, which by default is only 22. I checked it on purpose, adding `Port 65022` and nothing else:

- `sshd -t` said the configuration was correct.
- `systemctl restart sshd` finished fine and the service stayed `active`.
- But 65022 was not listening. Only the journal told the story: `error: Bind to port 65022 on 0.0.0.0 failed: Permission denied.`

It is a silent trap: if you remove port 22 at that moment, you are locked out. The safe order is to label the port, listen on both at once and remove 22 only once you have got in through the new one. With the rollback armed:

```bash
sudo semanage port -a -t ssh_port_t -p tcp 65022
sudo semanage port -l | grep ^ssh_port_t      # ssh_port_t  tcp  65022, 22
printf 'Port 22\nPort 65022\n' | sudo tee /etc/ssh/sshd_config.d/10-puerto.conf
sudo sshd -t                        # validate the syntax before applying
sudo systemctl restart sshd
sudo ss -tlnp | grep -E ':(22|65022) '
```

`semanage` comes in `policycoreutils-python-utils`, already installed in the image. From another terminal, `ssh -p 65022 rocky@203.0.113.10`. Only once you get in, leave the file with the new port and nothing else:

```bash
printf 'Port 65022\n' | sudo tee /etc/ssh/sshd_config.d/10-puerto.conf
sudo sshd -t && sudo systemctl restart sshd
```

Test again from a new terminal, cancel the rollback and save the snapshot. Since the image has no firewall, at this point 65022 is open to the whole Internet: step 2 closes it.

## Step 2: a firewalld that drops everything

```bash
sudo dnf install firewalld
sudo systemctl enable --now firewalld
```

firewalld is installed with the `nftables` backend, and its `public` zone allows `ssh` (port 22), `dhcpv6-client` and `cockpit` by default. Start it with the rollback armed: your session stays alive because it is an established connection, but 65022 is not among the allowed ports and will not accept new connections until you finish this step. Cockpit, the web administration console, was already listening on 9090 with no firewall in front: check it on any RHEL image.

The equivalent of the nftables set with expiry is a **firewalld ipset with `timeout`**, and the rule that opens SSH is a *rich rule* that only accepts the IPs in the ipset:

```bash
F="sudo firewall-cmd --permanent"
$F --new-ipset=ssh_spa --type=hash:ip --option=timeout=30
$F --zone=public --add-rich-rule='rule family=ipv4 source ipset=ssh_spa port port=65022 protocol=tcp accept'
$F --zone=public --remove-service=ssh --remove-service=cockpit
$F --zone=public --set-target=DROP
sudo firewall-cmd --reload
```

`--set-target=DROP` matters for invisibility: with the default target, firewalld rejects and `nmap` sees the ports as `closed`, which means it sees there is a machine there. With `DROP` it sees them as `filtered`, as on Ubuntu.

To test before you have SPA, add your IP to the ipset by hand from the open session. Each entry inherits the 30 s and disappears on its own:

```bash
sudo firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7
sudo nft list set inet firewalld ssh_spa      # ... 198.51.100.7 expires 27s...
```

Within those 30 s, from another terminal, `ssh -p 65022 rocky@203.0.113.10`. If you get in, cancel the rollback and save the snapshot. The zone ends up like this in `/etc/firewalld/zones/public.xml` (I removed the description line), with no service other than `dhcpv6-client`:

```xml
<zone target="DROP">
  <short>Public</short>
  <service name="dhcpv6-client"/>
  <rule family="ipv4">
    <source ipset="ssh_spa"/>
    <port port="65022" protocol="tcp"/>
    <accept/>
  </rule>
  <forward/>
</zone>
```

## Step 3: knockd with firewalld

```bash
sudo dnf install epel-release
sudo dnf install knock-server
```

The sample `/etc/knockd.conf` on Rocky differs from Ubuntu's (it mixes UDP and TCP ports), but it also opens with `iptables`, which is useless here. What you need is another ipset, `ssh_knock`, created like `ssh_spa` and with its own rule:

```bash
F="sudo firewall-cmd --permanent"
$F --new-ipset=ssh_knock --type=hash:ip --option=timeout=30
$F --zone=public --add-rich-rule='rule family=ipv4 source ipset=ssh_knock port port=65022 protocol=tcp accept'
sudo firewall-cmd --reload
```

And `/etc/knockd.conf`, which puts the IP that knocks correctly into that ipset:

```ini
[options]
	UseSyslog
	Interface = ens3

[abrirSSH]
	sequence      = 7113,51092,23307
	seq_timeout   = 10
	tcpflags      = syn
	start_command = /usr/bin/firewall-cmd --ipset=ssh_knock --add-entry=%IP%
```

`Interface` defaults to `eth0`, and on a modern VPS the interface has a different name (here `ens3`, check it with `ip -br a`). There is no `stop_command`: the ipset removes the IP on its own after 30 s and nothing stays open if something fails.

Something that happened to me with both EPEL packages: right after installing them, `systemctl enable --now` left them stopped, and `systemctl status` warned that the unit had changed on disk. A `daemon-reload` before starting them fixed it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now knockd
```

From the client, with 300 ms between knocks (without a pause, on Ubuntu one in three attempts got stuck at the first one; I explain it on the [Ubuntu page](port_knocking.md#step-3-classic-port-knocking-with-knockd)):

```bash
knock -d 300 203.0.113.10 7113 51092 23307 && ssh -p 65022 rocky@203.0.113.10
```

The knockd journal shows `abrirSSH: running command: /usr/bin/firewall-cmd --ipset=ssh_knock --add-entry=198.51.100.7`. SELinux raised no objections: knockd and fwknopd run with the `bin_t` context and could call `firewall-cmd` without denials.

## Step 4: fwknop with firewalld

### Keys, on the client

The keys come first: the server needs them to recognise you. On macOS, `brew install fwknop`; on Debian and Ubuntu, `apt install fwknop-client`. A single command generates them and saves a named configuration in `~/.fwknoprc`:

```bash
fwknop -A tcp/65022 -a 198.51.100.7 -D 203.0.113.10 -p 62201 -P udp \
  --key-gen --use-hmac -n miservidor --save-rc-stanza
```

### Server: the native mode does not work

```bash
# server and client in the same package; the service is fwknopd
sudo dnf install fwknop
```

Here there are two pieces of good news and one bad:

- **Good**: the EPEL fwknop captures with libpcap. It reads the SPA packet on the interface before the firewall drops it, so UDP port 62201 can stay closed: there is nothing open to scan.
- **Good**: it is compiled for firewalld (`fwknopd -V` says `compiled for firewall bin: /usr/bin/firewall-cmd`).
- **Bad**: that native mode does not work on Rocky 10.

I tried it as is:

1. **It does not start.** On startup, fwknopd checks whether it can use comments in its rules with `firewall-cmd --direct --passthrough`; the check fails (`Warning: Could not use the 'comment' match`) and the process exits.
2. **It starts, but you cannot get in.** With `ENABLE_FIREWD_COMMENT_CHECK N;` it starts and, on receiving a valid SPA, logs `Added access rule to FWKNOP_INPUT`, but the connection does not get through.
3. **Why.** `--direct` rules go into a separate iptables-nft table (`table ip filter`), and in nftables a packet accepted in one table can still be dropped in another. The firewalld zone in `DROP` drops it anyway.

The solution is `CMD_CYCLE_OPEN`: a custom command fwknopd runs when it receives a valid packet, with the IP in `$IP`. Here, it adds the IP to the `ssh_spa` ipset from step 2.

### Tested configuration

In `/etc/fwknop/fwknopd.conf`, the interface (the default is `eth0`) and the comment check turned off, which is still needed for it to start:

```text
PCAP_INTF                   ens3;
ENABLE_FIREWD_COMMENT_CHECK N;
```

`/etc/fwknop/access.conf`, with `600` permissions. Copy `KEY_BASE64` and `HMAC_KEY_BASE64` from your `~/.fwknoprc` and paste them from the SSH session you already have open:

```text
SOURCE                  ANY
REQUIRE_SOURCE_ADDRESS  Y
OPEN_PORTS              tcp/65022
KEY_BASE64              <clave de cifrado>
HMAC_KEY_BASE64         <clave HMAC>
CMD_CYCLE_OPEN          /usr/bin/firewall-cmd --ipset=ssh_spa --add-entry=$IP
CMD_CYCLE_CLOSE         NONE
CMD_CYCLE_TIMER         30
```

`CMD_CYCLE_CLOSE NONE` is intentional: closing is done by the ipset expiry. `REQUIRE_SOURCE_ADDRESS Y` forces the client to put a specific IP inside the packet, instead of "whatever it arrives from".

```bash
sudo chmod 600 /etc/fwknop/access.conf
sudo systemctl daemon-reload
sudo systemctl enable --now fwknopd
```

There is nothing to open in firewalld for UDP 62201. On startup, the fwknopd journal says where it listens:

```text
Sniffing interface: ens3
PCAP filter is: 'udp port 62201'
```

The zone has been dropping everything since step 2, so the firewall does not change here. Even so, arm the rollback and test from **another** terminal:

```bash
fwknop -n miservidor && ssh -p 65022 rocky@203.0.113.10
```

On the server, `journalctl -u fwknopd` shows the accepted packet and the command it ran:

```text
(stanza #1) SPA Packet from IP: 198.51.100.7 received with access source match
[198.51.100.7] (stanza #1) Running CMD_CYCLE_OPEN command: /usr/bin/firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7
```

If you get in, cancel the rollback. If you came from step 3, remove knockd and its ipset, and save the snapshot:

```bash
sudo systemctl disable --now knockd
F="sudo firewall-cmd --permanent"
$F --zone=public --remove-rich-rule='rule family=ipv4 source ipset=ssh_knock port port=65022 protocol=tcp accept'
$F --delete-ipset=ssh_knock
sudo firewall-cmd --reload
```

The test that matters is resending an SPA packet that was already used. I captured a valid one, waited for the authorisation to expire and resent it unchanged: the port stayed closed and fwknopd rejected it just like on Ubuntu:

```text
Replay detected from source IP: 198.51.100.7, Destination proto/port: 17/62201, ...
```

To avoid typing `fwknop` before every `ssh`, `ProxyCommand` in `~/.ssh/config` works the same as on Ubuntu, with the user changed to `rocky`. The recipe, and which clients (Termius, SecureCRT, PuTTY…) can knock, are on the [Ubuntu page](port_knocking.md#knocking-without-thinking-proxycommand).

## Reboot and one remaining detail

A `systemd-run` timer does not survive a reboot, so before rebooting I left a persistent rescue unit armed: it opens 65022 to everyone unless someone disables it within 5 minutes of boot (I explain it in [Automatic rollback](../linux/vuelta_atras_automatica.md#and-if-you-reboot-a-rescue-unit)). It was not needed. By 11:15:04 UTC I was already in with SPA: firewalld, fwknopd and `sshd` had started on their own, SELinux was still in `Enforcing` and the zone had the `DROP` target and only the ipset rule. Then I disabled the rescue unit and deleted it.

One remaining detail: even though it is not used, fwknopd creates its `FWKNOP_INPUT` chain in an iptables-nft `table ip filter` on startup. Its policy is accept, so it neither opens nor closes anything, but it shows up in `nft list tables` and it is worth knowing where it comes from.

## Troubleshooting

| Symptom | Cause | Check |
|---|---|---|
| `sshd` active but the new port does not listen | SELinux does not allow that port for `sshd` | `journalctl -u sshd` (`Bind to port ... Permission denied`); `semanage port -a -t ssh_port_t -p tcp 65022` |
| It "works" but you cannot get in from outside | You tested from the open session (established connection) | Always test from a new terminal |
| `sudo` cannot find your scripts | RHEL's `secure_path` does not include `/usr/local/sbin` | Call them by their full path |
| knockd or fwknopd do not start after installing them | systemd has not reloaded the new units | `systemctl daemon-reload` and start them again |
| fwknopd exits right after starting | Its comment check with `firewall-cmd --direct` fails | `ENABLE_FIREWD_COMMENT_CHECK N;` in `fwknopd.conf` |
| fwknopd accepts the SPA but you cannot get in | Native `--direct` mode: the firewalld zone drops it anyway | `CMD_CYCLE_OPEN` with a firewalld ipset |
| `nmap` sees the ports as `closed` | Zone with the default target (rejects) | `firewall-cmd --permanent --zone=public --set-target=DROP` |
| knockd or fwknopd see nothing | They listen on `eth0`, which does not exist | `Interface =` or `PCAP_INTF` with the name from `ip -br a` |

## Best practices

- **The rollback before every change.** On RHEL, with `/etc/firewalld` and `restorecon` included in the snapshot.
- **SELinux stays in `Enforcing`.** Label the port with `semanage`; switching to `Permissive` to get past the problem leaves the server worse off than before.
- **Closing happens in the firewall.** ipsets with `timeout` instead of close commands: if the daemon dies, nothing stays open.
- **Check Cockpit.** If you do not use it, take it out of the zone; if you do, do not leave it exposed either.
- **IPv6, on purpose.** The ipset and the rule on this page are IPv4. With the zone in `DROP`, 65022 does not open over IPv6; if you need to get in over IPv6, you need an ipset and a rule for IPv6, which I have not tested.
- **SSH is still properly configured.** Keys, no passwords, no `root`: if someone manages to knock, they still cannot get in.

## References

- [Invisible SSH with port knocking and SPA (knockd and fwknop)](port_knocking.md), the Ubuntu version · [Automatic rollback](../linux/vuelta_atras_automatica.md) · [SSH Security](../linux/ssh_security.md)
- `man firewall-cmd` (ipsets and `--set-target`), `man firewalld.ipset`, `man firewalld.richlanguage`, `man semanage-port`
- `man knockd`, `man fwknopd`
- [EPEL: Fedora documentation](https://docs.fedoraproject.org/en-US/epel/)
- [fwknop: SPA documentation and tutorial](https://www.cipherdyne.org/fwknop/docs/fwknop-tutorial.html) · [repository](https://github.com/mrash/fwknop)

---
title: "Port knocking and SPA — Invisible SSH with knockd and fwknop"
description: "Close SSH to the whole Internet and open it only to whoever knocks right: a non-standard port, nftables or firewalld, port knocking with knockd and Single Packet Authorization with fwknop, tested on Ubuntu 26.04 and Rocky Linux 10."
keywords: "port knocking, knockd, fwknop, spa, single packet authorization, nftables, firewalld, selinux, rocky linux, rhel, ssh, ssh port, ssh.socket, hardening"
tags: ['cybersecurity', 'firewall', 'hardening']
updated: 2026-12-13
difficulty: intermediate
estimated_time: 36 min
category: Cybersecurity
status: published
last_reviewed: 2026-12-13
prerequisites:
  - "A Linux server with key-based SSH access and an alternative console (web, KVM or rescue)"
  - "[nftables + fail2ban](nftables_fail2ban.md) or equivalent nftables basics"
  - "[SSH Security](../linux/ssh_security.md)"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Port knocking and SPA — Invisible SSH with knockd and fwknop

## The problem

Your server has SSH open to the Internet and the logs never stop: thousands of attempts a day against `root`, `admin` and `ubuntu`. With keys and no passwords nobody is getting in, but the port is still there, answering anyone. Every new OpenSSH flaw is your problem from the day it is published, and [fail2ban](nftables_fail2ban.md) only acts once the attempt has already arrived.

This page takes the opposite approach: the SSH port answers nobody except whoever first proves they are allowed in. To a scanner, the server is empty. You, on the other hand, knock in an agreed way, the firewall opens for a few seconds to your IP only, and you connect.

Security first: if you can, do not expose SSH at all. I will always recommend putting administration behind a VPN, and in particular a mesh VPN such as [NetBird](../networking/netbird.md): the server listens to nothing on the Internet and you get in over the private network. But there are cases where something has to stay exposed, for example a machine from which you cannot install the VPN, or the very machine that gives access to it. This page is for those cases.

!!! note "Where this was tested"
    Everything here was tested on 13 December 2026 on a VPS running **Ubuntu 26.04.1** (OpenSSH 10.2p1, nftables 1.1.6, knockd 0.8, fwknop 2.6.11) and on another running **Rocky Linux 10.3** (OpenSSH 9.9p1, firewalld 2.4.3, SELinux `Enforcing`, knock and fwknop from EPEL), with a Mac as the client. Both machines were [SOAX](https://airetech.es/cloud/publica/computacion/) instances, the cloud provider I trust. The IPs in the examples are documentation addresses (`203.0.113.10` is the server, `198.51.100.7` your home).

Steps 1 to 4 are the Ubuntu ones; what changes on Rocky is in [its own section](#on-rocky-linux-10-and-other-rhel). None of this replaces the basics in [SSH Security](../linux/ssh_security.md): keys, no passwords, no `root`. It is one more layer, not the only one.

## 📋 Table of Contents

- [The options, from least to most](#the-options-from-least-to-most)
- [Before touching anything: a safety net](#before-touching-anything-a-safety-net)
- [Step 1: SSH off port 22](#step-1-ssh-off-port-22)
- [Step 2: a firewall that closes everything](#step-2-a-firewall-that-closes-everything)
- [Step 3: classic port knocking with knockd](#step-3-classic-port-knocking-with-knockd)
- [Step 4: Single Packet Authorization with fwknop](#step-4-single-packet-authorization-with-fwknop)
- [On Rocky Linux 10 (and other RHEL)](#on-rocky-linux-10-and-other-rhel)
- [Knocking without thinking: ProxyCommand](#knocking-without-thinking-proxycommand)
- [Clients: Termius, SecureCRT, PuTTY and friends](#clients-termius-securecrt-putty-and-friends)
- [Troubleshooting](#troubleshooting)
- [Best practices](#best-practices)
- [Wrapping up](#wrapping-up)
- [References](#references)

## The options, from least to most

| Option | What it does | The good | The bad |
|---|---|---|---|
| **Non-standard port** (e.g. 65022) | SSH listens on another port | Almost all bot noise disappears | Not security: a full `nmap` finds it |
| **fail2ban** | Bans IPs after several failures | Reacts to real attacks | The port is still open to everyone |
| **Port knocking (knockd)** | A sequence of ports opens the firewall to your IP | Port closed to everyone else | The sequence travels in clear: whoever sees it can replay it |
| **Knocking with nftables only** | The firewall's own sets track the sequence | No daemon | Same replay problem, and rules that are hard to read |
| **SPA (fwknop)** | A single encrypted, signed packet opens the port | Cannot be replayed or forged | Needs a specific client |
| **Mesh VPN** ([NetBird](../networking/netbird.md), [WireGuard](../linux/wireguard.md), [Tailscale](../networking/tailscale.md)) | SSH only over the private network | The most robust: nothing is left exposed | One more piece to maintain; if the VPN goes down, you are locked out |

The backbone of this page is the line I recommend when SSH has to stay exposed: **non-standard port + a firewall that closes everything + SPA with fwknop**. knockd is set up first because it is the clearest way to understand the idea and, above all, to see why it is not enough. If you only want the result, do steps 1, 2 and 4.

## Before touching anything: a safety net

Everything below changes SSH or the firewall on a machine you can only reach over SSH. One mistake and you are locked out. Before you start:

1. **Check that you have an alternative console** (the provider's web console, KVM or rescue mode).
2. **Always test from a new connection**, never from the open session: the `ct state established` rule keeps your session alive even after you have closed the door to everything else. It is the most common trap.
3. **Schedule the rollback before the change.** Save the good state and let systemd restore it in 5 minutes:

```bash
# Before the change: snapshot of the good state and a rollback timer
sudo nft list ruleset > /root/ruleset-bueno.nft
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  sh -c 'nft flush ruleset; nft -f /root/ruleset-bueno.nft'

# ...risky change, and test from ANOTHER terminal...

# If you get in: cancel
sudo systemctl stop vuelta-atras.timer
```

systemd runs it, not your session, so it fires even if the connection dies. In the test I loaded rules that forgot the SSH port: new connections stopped getting in and the timer, scheduled for 90 s, restored the good rules at 94. That gap is the reason for `AccuracySec=1s`: without it, systemd batches timers with up to a minute of slack.

The timer does not survive a reboot. To check that everything comes back on its own you need another net: a persistent unit with `OnBootSec=` that opens SSH unless someone disables it in time.

## Step 1: SSH off port 22

Changing the port does not protect you from a determined attacker, but it clears the logs of automated noise and leaves 22 free so nothing answers there. On Ubuntu 24.04 and later there is a detail that confuses many people: **SSH starts through a systemd socket** (`ssh.socket`), and the one listening on the port is systemd, not `sshd`. If you only change `Port`, it keeps listening on 22.

The package's own documentation (`/usr/share/doc/openssh-server/README.Debian.gz`) explains it: a generator, `sshd-socket-generator`, reads the `sshd` configuration and writes the socket's `ListenStream=` lines. The change goes in `sshd_config.d/`, then systemd is reloaded.

First, **both ports at once**:

```bash
printf 'Port 22\nPort 65022\n' | sudo tee /etc/ssh/sshd_config.d/10-puerto.conf
sudo sshd -t                        # validate the syntax before applying
sudo systemctl daemon-reload        # runs the generator again
sudo systemctl restart ssh.socket
sudo ss -tlnp | grep -E ':(22|65022) '
```

From another terminal, `ssh -p 65022 ubuntu@203.0.113.10`. Only once you are in, remove `Port 22` and repeat `daemon-reload` and `restart ssh.socket`. The generated drop-in lives in `/run/systemd/generator/ssh.socket.d/addresses.conf`, and that is where you can see which ports it really listens on.

## Step 2: a firewall that closes everything

A `drop` input policy and only the essentials. In `/etc/nftables.conf`:

```nft
#!/usr/sbin/nft -f
flush ruleset

table inet filtro {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif lo accept
    # ping, PMTU and IPv6 neighbour discovery
    meta l4proto { icmp, ipv6-icmp } accept
    # DHCP renewals: without them the server loses its IP
    udp dport 68 accept
    # SSH (closed in step 3)
    tcp dport 65022 accept
  }
  chain forward {
    type filter hook forward priority filter; policy drop;
  }
}
```

With the [rollback](#before-touching-anything-a-safety-net) armed, check and load the rules, and test from another terminal:

```bash
sudo nft -c -f /etc/nftables.conf      # checks the syntax only, not the logic
sudo nft -f /etc/nftables.conf
sudo systemctl enable --now nftables.service
```

The UDP 68 line is easy to forget. Replies to a normal DHCP renewal usually get through as established traffic, but it is not worth relying on that: a VPS that loses its IP cannot be fixed over SSH. I have not seen it fail; it is a cheap precaution. From outside, `nmap -Pn -p 22,80,443,65022 203.0.113.10` should show only 65022 open.

## Step 3: classic port knocking with knockd

knockd listens to the interface's traffic. When an IP touches a sequence of closed ports in order and in time, it runs a command: here, adding that IP to an nftables set with an expiry.

```mermaid
sequenceDiagram
    participant C as Your machine
    participant F as nftables
    participant K as knockd
    C->>F: SYN 7113 (dropped)
    C->>F: SYN 51092 (dropped)
    C->>F: SYN 23307 (dropped)
    K-->>F: nft add element ... { your IP timeout 30s }
    C->>F: SSH to 65022
    F->>C: accepted (your IP only, 30 s)
```

```bash
sudo apt install knockd
```

In `/etc/nftables.conf`, a set with per-element expiry and SSH only for whoever is in it:

```nft
table inet filtro {
  set ssh_knock {
    type ipv4_addr
    flags timeout
  }
  chain input {
    # ...the rules from step 2, replacing the SSH one with:
    ip saddr @ssh_knock tcp dport 65022 accept
  }
}
```

And `/etc/knockd.conf`:

```ini
[options]
	UseSyslog
	Interface = ens3

[abrirSSH]
	sequence      = 7113,51092,23307
	seq_timeout   = 10
	tcpflags      = syn
	start_command = /usr/sbin/nft add element inet filtro ssh_knock { %IP% timeout 30s }
```

Three decisions worth explaining:

- **`Interface`**: the default is `eth0`. On a modern VPS the interface has another name (here `ens3`, check it with `ip -br a`) and, without this line, knockd listens where there is nothing.
- **No `stop_command`**: the sample configuration shipped with the package opens with `iptables -A` and needs another sequence to close. With a `timeout` set, nftables removes the IP by itself after 30 s, and no rule stays open if something fails. What is already connected stays alive thanks to `ct state established`.
- **The sequence**: high ports in no obvious order. `7000,8000,9000`, the sample one, is known to everyone.

Again, with the rollback armed before loading:

```bash
sudo nft -f /etc/nftables.conf
sudo systemctl enable --now knockd
```

On Ubuntu, `/etc/default/knockd` ships `START_KNOCKD=0`, but the systemd unit does not read it (it only uses `KNOCKD_OPTS`): enabling the unit is enough. From the client:

```bash
knock -d 300 203.0.113.10 7113 51092 23307 && ssh -p 65022 ubuntu@203.0.113.10
```

The `-d 300` (300 ms between knocks) is not optional in practice. Without a pause, one in three knocks from my Mac stopped at the first one: knockd logged `Stage 1` and nothing else. Most likely the packets arrived out of order, because knockd discards the sequence if a port arrives out of order. With the pause, none failed.

### Why knockd is not enough

With `tcpdump` on the server (or at any point in between, such as hotel Wi-Fi), the sequence looks like this:

```text
IP 198.51.100.7.50529 > 203.0.113.10.7113: Flags [S] ...
IP 198.51.100.7.50531 > 203.0.113.10.51092: Flags [S] ...
IP 198.51.100.7.50533 > 203.0.113.10.23307: Flags [S] ...
```

Three ports, in clear. Whoever sees them can replay them from their own IP and the port opens for them just as it does for you. knockd has `One_Time_Sequences` (each sequence works once and is crossed out in a file), but then you have to keep the list in sync on the client. That is what SPA is for.

## Step 4: Single Packet Authorization with fwknop

With SPA, the client sends a single UDP packet, encrypted (Rijndael) and authenticated (HMAC-SHA256), carrying the IP to authorise, the port you ask for and a random value. The server never answers, so from outside there is nothing to scan. And if someone captures the packet and resends it, fwknopd rejects it: it keeps a digest of every valid packet and detects the replay.

```mermaid
sequenceDiagram
    participant C as Your machine
    participant D as fwknopd (UDP 62201)
    participant F as nftables
    C->>D: encrypted SPA packet + HMAC (no reply)
    D->>D: checks HMAC, decrypts, checks it is not a replay
    D-->>F: nft add element ... { your IP timeout 30s }
    C->>F: SSH to 65022
    F->>C: accepted (your IP only, 30 s)
```

### Two surprises on Ubuntu

1. **fwknopd cannot talk to nftables.** `fwknopd -V` says it is compiled for `/usr/sbin/iptables`. The way out is `CMD_CYCLE_OPEN`: your own command that fwknopd runs when it receives a valid packet, with the IP in `$IP`.
2. **Debian dropped libpcap capture** in version 2.6.10-19 (explained in `/usr/share/doc/fwknop-server/NEWS.Debian.gz`) and replaced it with NFQ, which is configured with an iptables table and chain. With an nftables-only firewall, the cleanest option is fwknopd's **UDP server**: a normal socket that receives the packet and never replies. If you start it without configuring anything, fwknopd itself warns: `pcap capture not compiled in, forcing UDP server mode`.

### Keys, on the client

The keys come first, before touching the firewall: the server needs them to recognise you. On macOS, `brew install fwknop`; on Debian and Ubuntu, `apt install fwknop-client`. A single command generates them and saves a named configuration in `~/.fwknoprc`:

```bash
fwknop -A tcp/65022 -a 198.51.100.7 -D 203.0.113.10 -p 62201 -P udp \
  --key-gen --use-hmac -n miservidor --save-rc-stanza
```

### Server

```bash
sudo apt install fwknop-server
```

In `/etc/fwknop/fwknopd.conf`, replace the `ENABLE_NFQ_CAPTURE Y;` line with:

```text
ENABLE_UDP_SERVER           Y;
UDPSERV_PORT                62201;
```

`/etc/fwknop/access.conf`, with `600` permissions. Copy `KEY_BASE64` and `HMAC_KEY_BASE64` from your `~/.fwknoprc` and paste them from the SSH session you already have open:

```text
SOURCE                  ANY
REQUIRE_SOURCE_ADDRESS  Y
OPEN_PORTS              tcp/65022
KEY_BASE64              <encryption key>
HMAC_KEY_BASE64         <HMAC key>
CMD_CYCLE_OPEN          /usr/sbin/nft add element inet filtro ssh_spa { $IP timeout 30s }
CMD_CYCLE_CLOSE         NONE
CMD_CYCLE_TIMER         30
```

`CMD_CYCLE_CLOSE NONE` is deliberate, as with knockd: closing is done by the set's expiry. `REQUIRE_SOURCE_ADDRESS Y` forces the client to put a specific IP inside the packet, instead of "whatever it arrives from".

```bash
# the package ships START_DAEMON="no"
sudo sed -i 's/^START_DAEMON=.*/START_DAEMON="yes"/' /etc/default/fwknop-server
sudo systemctl enable --now fwknop-server
sudo ss -ulnp | grep 62201
```

### Closing the door

Now the firewall. This is the complete, final `/etc/nftables.conf`, the one that stays on the server: the step 2 one plus the `ssh_spa` set and fwknopd's UDP port. If you skipped step 3, you need nothing from it.

```nft
#!/usr/sbin/nft -f
flush ruleset

table inet filtro {
  set ssh_spa {
    type ipv4_addr
    flags timeout
  }
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif lo accept
    # ping, PMTU and IPv6 neighbour discovery
    meta l4proto { icmp, ipv6-icmp } accept
    # DHCP renewals: without them the server loses its IP
    udp dport 68 accept
    # fwknopd: receives the SPA and never replies
    udp dport 62201 accept
    # SSH only after a valid SPA
    ip saddr @ssh_spa tcp dport 65022 accept
  }
  chain forward {
    type filter hook forward priority filter; policy drop;
  }
}
```

Arm the rollback and load the rules:

```bash
sudo nft list ruleset > /root/ruleset-bueno.nft
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  sh -c 'nft flush ruleset; nft -f /root/ruleset-bueno.nft'
sudo nft -f /etc/nftables.conf
```

And from **another** terminal:

```bash
fwknop -n miservidor && ssh -p 65022 ubuntu@203.0.113.10
```

If you get in, cancel the rollback with `sudo systemctl stop vuelta-atras.timer` and, if you came from step 3, retire knockd with `sudo systemctl disable --now knockd`. On the server, `journalctl -u fwknop-server` shows the accepted packet and the command it ran:

```text
(stanza #1) SPA Packet from IP: 198.51.100.7 received with access source match
[198.51.100.7] (stanza #1) Running CMD_CYCLE_OPEN command: /usr/sbin/nft add element inet filtro ssh_spa { 198.51.100.7 timeout 30s }
```

`-a` sets the IP to authorise. If your home IP changes, `-R` makes the client find it out by asking an external web service (configurable with `--resolve-url`); keep that in mind if you do not want to depend on third parties.

### The test that matters: replaying the packet

I captured a valid SPA packet on the server (247 bytes of base64, unreadable without the keys), waited for the authorisation to expire and resent it unchanged from the Mac with `nc -u`. The port stayed closed and fwknopd logged it like this:

```text
Replay detected from source IP: 198.51.100.7, Destination proto/port: 17/62201, ...
```

This is the test that justifies the whole setup, and exactly what knockd cannot do. After a reboot, nftables and fwknop-server start by themselves and SPA keeps working: I checked it by rebooting the server with a rescue unit just in case.

## On Rocky Linux 10 (and other RHEL)

The idea is the same, but on Rocky Linux 10.3 almost every piece changes. I tested it on a freshly created instance with the official cloud image. What follows should apply equally to RHEL 10 and AlmaLinux 10, which share packages, SELinux and firewalld, but I have only checked it on Rocky.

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

### SSH on 65022: SELinux first

With SELinux in `Enforcing`, `sshd` can only listen on ports of type `ssh_port_t`, which out of the box is just 22. I checked it on purpose by simply adding `Port 65022`:

- `sshd -t` said the configuration was fine.
- `systemctl restart sshd` finished fine and the service was `active`.
- But 65022 was not listening. Only the journal said so: `error: Bind to port 65022 on 0.0.0.0 failed: Permission denied.`

It is a silent trap: if you remove 22 at that point, you are locked out. The fix is to label the port first:

```bash
sudo semanage port -a -t ssh_port_t -p tcp 65022
sudo semanage port -l | grep ^ssh_port_t      # ssh_port_t  tcp  65022, 22
sudo systemctl restart sshd
```

`semanage` comes in `policycoreutils-python-utils`, already installed in the image. A minor difference: RHEL's `sudo` does not search `/usr/local/sbin` (its `secure_path` does not include it), so your own scripts must be called with their full path.

### firewalld instead of nftables by hand

The image ships no firewall. `dnf install firewalld` installs it with the `nftables` backend, and its `public` zone allows `ssh`, `dhcpv6-client` and `cockpit` by default. Cockpit, the web admin console, was already listening on 9090 with no firewall in front: check it on any RHEL image.

The safety net is the same as on Ubuntu, with one addition: the snapshot includes `/etc/firewalld`, and the rollback, besides loading the saved rules, restores that directory and restarts firewalld (or stops it, if it was not active before). That is how I tested it.

The equivalent of the set with expiry is a **firewalld ipset with `timeout`**, and the rule that opens SSH is a rich rule that only accepts the IPs in the ipset:

```bash
F="sudo firewall-cmd --permanent"
$F --new-ipset=ssh_spa --type=hash:ip --option=timeout=30
$F --zone=public --add-rich-rule='rule family=ipv4 source ipset=ssh_spa port port=65022 protocol=tcp accept'
$F --zone=public --remove-service=ssh --remove-service=cockpit
$F --zone=public --set-target=DROP
sudo firewall-cmd --reload
```

`--set-target=DROP` matters for invisibility: with the default target, firewalld rejects, and `nmap` sees the ports as `closed`, which means it sees there is a machine there. With `DROP` it sees them as `filtered`, as on Ubuntu.

Each entry added to the ipset inherits the 30 s and disappears by itself:

```bash
sudo firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7
sudo nft list set inet firewalld ssh_spa      # ... 198.51.100.7 expires 27s...
```

### knockd with firewalld

```bash
sudo dnf install epel-release
sudo dnf install knock-server
```

The sample `/etc/knockd.conf` on Rocky differs from Ubuntu's (it mixes UDP and TCP ports), but it also opens with `iptables`, which is useless here. With the ipset (`ssh_knock`, created like `ssh_spa`), changing the command is enough:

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

Something that happened to me with both EPEL packages: right after installing them, `systemctl enable --now` left them stopped, and `systemctl status` warned that the unit had changed on disk. A `sudo systemctl daemon-reload` before starting them solved it. SELinux did not object: knockd and fwknopd have the `bin_t` context and could call `firewall-cmd` without denials.

### fwknop with firewalld: native mode does not work

```bash
# server and client in the same package; the service is fwknopd
sudo dnf install fwknop
```

Here there are two pieces of good news and one bad:

- **Good**: EPEL's fwknop captures with libpcap (`PCAP_INTF ens3;` in `fwknopd.conf`; the default is `eth0`). It reads the SPA packet on the interface before the firewall drops it, so UDP port 62201 can stay closed: there is nothing open to scan.
- **Good**: it is compiled for firewalld (`fwknopd -V` says `compiled for firewall bin: /usr/bin/firewall-cmd`).
- **Bad**: that native mode does not work on Rocky 10.

I tried it as it comes:

1. **It does not start.** On startup, fwknopd checks whether it can use comments in its rules with `firewall-cmd --direct --passthrough`; the check fails (`Warning: Could not use the 'comment' match`) and the process exits.
2. **It starts, but you do not get in.** With `ENABLE_FIREWD_COMMENT_CHECK N;` it starts and, on receiving a valid SPA, logs `Added access rule to FWKNOP_INPUT`, but the connection does not get through.
3. **Why.** `--direct` rules go into a separate iptables-nft table (`table ip filter`), and in nftables a packet accepted in one table can still be dropped in another. The firewalld zone in `DROP` drops it anyway.

The solution is the same as on Ubuntu, `CMD_CYCLE_OPEN`, but calling `firewall-cmd`. In `/etc/fwknop/access.conf`:

```text
SOURCE                  ANY
REQUIRE_SOURCE_ADDRESS  Y
OPEN_PORTS              tcp/65022
KEY_BASE64              <encryption key>
HMAC_KEY_BASE64         <HMAC key>
CMD_CYCLE_OPEN          /usr/bin/firewall-cmd --ipset=ssh_spa --add-entry=$IP
CMD_CYCLE_CLOSE         NONE
CMD_CYCLE_TIMER         30
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now fwknopd
```

On the client, nothing changes: `fwknop -n miservidor && ssh -p 65022 rocky@203.0.113.10`. The journal shows `Running CMD_CYCLE_OPEN command: /usr/bin/firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7`. The test of resending a captured packet gives the same `Replay detected` as on Ubuntu. And after rebooting the server, firewalld and fwknopd start on their own with SELinux in `Enforcing`, and SPA still opens the door.

One detail remains: even though it is not used, fwknopd creates its `FWKNOP_INPUT` chain in an iptables-nft `table ip filter` on startup. Its policy is accept, so it neither opens nor closes anything, but it shows up in `nft list tables` and it is worth knowing where it comes from.

## Knocking without thinking: ProxyCommand

Typing `fwknop` before every `ssh` gets old. OpenSSH can do it for you: `ProxyCommand` runs a command instead of opening the connection, and that command can knock first and then connect. In `~/.ssh/config`:

```text
Host miservidor
    HostName 203.0.113.10
    User ubuntu
    Port 65022
    ProxyCommand sh -c 'fwknop -n %n >/dev/null 2>&1; sleep 1; exec nc %h %p'
```

`%n` is the name you type (`miservidor`), which matches the configuration saved in `~/.fwknoprc`; `%h` and `%p` are the real host and port. With this, `ssh miservidor`, `scp` and `rsync` work as usual. The same idea works for knockd by replacing `fwknop -n %n` with `knock -d 300 %h 7113 51092 23307`.

## Clients: Termius, SecureCRT, PuTTY and friends

No popular SSH client speaks SPA out of the box. What differs is whether it can run something before connecting, which is what you need to knock:

| Client | Built-in knocking | Before connecting | With fwknop |
|---|---|---|---|
| **OpenSSH** (Linux, macOS, Windows) | No | `ProxyCommand` | Yes, with the recipe above |
| **SecureCRT** | Not as such | "Execute local shell command" option (VanDyke says it is meant for port knocking) | Yes, calling `fwknop` |
| **PuTTY** | No | Since 0.84, "Command to run before connection" or `-preconnectcommand` | Yes, calling `fwknop` |
| **KiTTY** (PuTTY fork) | Yes, a port sequence in the Connection tab | — | No |
| **MobaXterm** | No | Not documented; in 2016 its developers recommended running a separate knock client | By hand, before connecting |
| **Termius** | Had it and dropped it (iOS 4.11.10, Android 5.8.0, 2022) | Snippets, according to Termius | Not from the app |

For phones, the SPA client is **Fwknop2** on Android, with key import by QR code. For Windows with a graphical interface there is **fwknop-gui**. I have not tested them; check them in your app store before relying on them to get in.

## Troubleshooting

| Symptom | Cause | Check |
|---|---|---|
| After changing `Port`, it still listens on 22 | SSH runs through `ssh.socket` and the generator was not reloaded | `daemon-reload` and `restart ssh.socket`; look in `/run/systemd/generator/ssh.socket.d/` |
| "It works" but you cannot get in from outside | You tested from the open session (`ct state established`) | Always test from a new terminal |
| knockd only logs `Stage 1` | Knocks too close together, arriving out of order | `knock -d 300` |
| knockd logs nothing | It listens on `eth0`, which does not exist | `Interface =` with the name from `ip -br a` |
| The server loses its network after a few hours | The firewall blocks DHCP renewals | `udp dport 68 accept` |
| fwknopd receives nothing | Still in NFQ mode, or the UDP port is not open | `ENABLE_UDP_SERVER Y;` and `ss -ulnp \| grep 62201` |
| `Replay detected` with your own client | You resent an already used packet | Generate a new one: `fwknop -n miservidor` |
| SPA accepted but you cannot get in | It sees you with another IP (NAT, VPN, IPv6) | Compare the IP in fwknopd's log with yours; `-a` or `-R` |
| Rocky: `sshd` active but the new port does not listen | SELinux does not allow that port for `sshd` | `journalctl -u sshd` (`Bind to port ... Permission denied`); `semanage port -a -t ssh_port_t -p tcp 65022` |
| Rocky: knockd or fwknopd do not start after installing them | systemd has not reloaded the new units | `systemctl daemon-reload` and start them again |
| Rocky: fwknopd accepts the SPA but you cannot get in | Native `--direct` mode: the firewalld zone drops it anyway | `CMD_CYCLE_OPEN` with a firewalld ipset |
| Rocky: `nmap` sees the ports as `closed` | Zone with the default target (rejects) | `firewall-cmd --permanent --zone=public --set-target=DROP` |

## Best practices

- **The rollback before the change.** A 5-minute timer costs one line and saves a trip to the provider's console.
- **SPA over knocking.** knockd is good for learning; for production, fwknop.
- **Closing, in the firewall.** Sets with `timeout` instead of close commands: if the daemon dies, nothing stays open.
- **SSH still properly configured.** Keys, no passwords, no `root`: if someone manages to knock, they still cannot get in.
- **Have a plan B to get in.** The provider's console or a VPN such as [WireGuard](../linux/wireguard.md). If you lose the fwknop keys, SPA locks you out too.
- **IPv6, on purpose.** The sets on this page are IPv4. If your server and network have IPv6, add an `ipv6_addr` set and `start_command_6` (knockd) or an equivalent rule; otherwise, make sure the port is not open over IPv6 either.

## Wrapping up

The first step is still to expose nothing: for administering servers, a mesh VPN such as [NetBird](../networking/netbird.md). If you are choosing, there is the [comparison between Tailscale, NetBird and ZeroTier](../networking/vpn_overlay_comparison.md) and how to [move from a traditional VPN to a mesh](../networking/vpn_to_mesh_migration.md).

When something has to stay exposed for some reason, my recipe is the one on this page: SSH on a non-standard port, a firewall that drops everything, and fwknop in front. knockd is fine for understanding the idea in an afternoon, but after watching its sequence go by in clear in `tcpdump` I would not leave it in production.

## References

- [fwknop: SPA documentation and tutorial](https://www.cipherdyne.org/fwknop/docs/fwknop-tutorial.html) · [repository](https://github.com/mrash/fwknop)
- `man knockd`, `man fwknopd`, `man ssh_config` (ProxyCommand), `man systemd-run`
- `man firewall-cmd` (ipsets and `--set-target`), `man firewalld.ipset`, `man semanage-port`
- [OpenSSH on Debian: socket activation](https://salsa.debian.org/ssh-team/openssh/-/blob/master/debian/openssh-server.README.Debian) (`README.Debian`)
- [nftables wiki: sets](https://wiki.nftables.org/wiki-nftables/index.php/Sets) · [port knocking example with nftables](https://wiki.nftables.org/wiki-nftables/index.php/Port_knocking_example)
- [PuTTY: command before connecting](https://www.chiark.greenend.org.uk/~sgtatham/putty/wishlist/connection-hook.html) · [SecureCRT: features](https://www.vandyke.com/products/securecrt/features.html) · [Termius: iOS changelog](https://docs.termius.com/changelog/ios)
- [nftables + fail2ban](nftables_fail2ban.md) · [SSH Security](../linux/ssh_security.md) · [Network Firewall](firewall_red.md) · [Zero Trust](zero_trust.md)

---
title: "Automatic rollback: change the firewall or SSH without locking yourself out"
description: "A systemd timer that undoes a firewall or SSH change unless you cancel it in time. Tested on Ubuntu 26.04 and Rocky Linux 10."
keywords: "systemd-run, rollback, automatic rollback, timer, AccuracySec, OnBootSec, nftables, firewalld, ssh, locked out, remote access, restorecon, selinux"
tags: ['linux', 'systemd', 'firewall', 'hardening']
updated: 2027-01-02
difficulty: intermediate
estimated_time: 25 min
category: Linux
status: published
last_reviewed: 2026-12-13
prerequisites:
  - "A Linux machine with systemd that you reach over SSH, with sudo rights"
  - "An alternative console (web, KVM or rescue) in case everything else fails"
  - "[Systemd](systemd.md): units and timers"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Automatic rollback: change the firewall or SSH without locking yourself out

## The problem

You are about to change the firewall or the SSH configuration of a machine you only reach over SSH. If you get a rule wrong, the next connection does not get in and your only way out is the provider's console, if it has one. And often you do not notice at the time, because the session you have open keeps working.

What I do is leave systemd a task before every change: "in 5 minutes, put the machine back the way it was". If the change goes well, I cancel the task. If I have locked myself out, I wait for the 5 minutes to pass and get back in. I used it at every step while setting up [invisible SSH with port knocking and SPA](../cybersecurity/port_knocking.md), on Ubuntu and on [Rocky Linux](../cybersecurity/port_knocking_rhel.md), but it works for any risky remote change, which is why it has its own page.

!!! note "Where it was tested"
    Everything here was tested on 13 December 2026 on a VPS running **Ubuntu 26.04.1** (systemd 259, nftables 1.1.6) and on another running **Rocky Linux 10.3** (systemd 257, firewalld 2.4.3, nftables 1.1.5, SELinux in `Enforcing`). Both machines were instances from [SOAX](https://airetech.es/cloud/publica/computacion/), the cloud provider I trust. The IPs in the examples are documentation addresses (`203.0.113.10` the server, `198.51.100.7` your home).

    The save and restore scripts changed on 1 and 2 January 2027, so that a failure while saving or a damaged snapshot cannot leave the server without a firewall or without its SSH configuration. The current version was tested on 2 January 2027 in Docker containers with systemd as PID 1, not on those two VPS: **Ubuntu 26.04.1** (systemd 259, nftables 1.1.6, OpenSSH 10.2p1) and **Rocky Linux 10.3** (systemd 257, firewalld 2.4.3, nftables 1.1.5, OpenSSH 9.9p1). With rules that forgot SSH, another container got back in 302-303 s after arming the 5 minutes. The rescue unit, with a container restart (not a machine reboot), fired on both after 5 minutes and then it was possible to get in. It does not cover SELinux in `Enforcing`, a real machine boot or a VPS. The timings below are from 13 December 2026, with the previous version.

!!! warning "If you already had these scripts"
    Versions from before 2 January 2027 have bugs that can lock you out. Reinstall `guardar-estado` and `restaurar-estado` and run `guardar-estado` once: the new ones do not read the `.tar` files of old snapshots.

## 📋 Table of Contents

- [How it works](#how-it-works)
- [The minimal version](#the-minimal-version)
- [The test: rules that forget SSH](#the-test-rules-that-forget-ssh)
- [The open-session trap](#the-open-session-trap)
- [Saving and restoring the real state](#saving-and-restoring-the-real-state)
- [And if you reboot: a rescue unit](#and-if-you-reboot-a-rescue-unit)
- [Troubleshooting](#troubleshooting)
- [Best practices](#best-practices)
- [References](#references)

## How it works

`systemd-run` creates transient units: they exist while the machine is running and leave no files in `/etc`. With `--on-active=`, instead of running the command right away, it creates a timer (`.timer`) and a service (`.service`) with the same name, and the timer starts the service when the time is up.

What matters is who runs it: systemd, not your session. If the connection drops or you close the terminal, the timer is still there and fires anyway. That is why it helps exactly when it is needed most.

```mermaid
sequenceDiagram
    participant T as You (SSH)
    participant S as systemd
    participant M as Server
    T->>M: save the good state
    T->>S: systemd-run --on-active=5min (restore)
    T->>M: risky change
    T->>M: test from a NEW connection
    alt you get in
        T->>S: systemctl stop vuelta-atras.timer
    else you are locked out
        S->>M: after 5 min, restore the good state
        T->>M: you get back in
    end
```

## The minimal version

If the only thing you are going to touch is the nftables ruleset, this is enough:

```bash
# Before the change: snapshot of the good state and rollback timer
sudo sh -c '! systemctl is-active -q vuelta-atras.timer &&
  r=$(nft list ruleset) &&
  printf "flush ruleset\n%s\n" "$r" > /root/ruleset-bueno.nft.tmp &&
  nft -c -f /root/ruleset-bueno.nft.tmp &&
  mv /root/ruleset-bueno.nft.tmp /root/ruleset-bueno.nft' &&
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  nft -f /root/ruleset-bueno.nft
# No "Running timer as unit" line means no safety net: change nothing

# ...risky change, and test from ANOTHER terminal...

# If you get in: cancel it
sudo systemctl stop vuelta-atras.timer
```

Each piece has its reason:

- **`--unit=vuelta-atras`**: a fixed name, so you can cancel it without looking for it. systemd creates `vuelta-atras.timer` and `vuelta-atras.service`.
- **`--on-active=5min`**: it counts from the moment you arm it. Five minutes are enough to test calmly from another terminal without the wait, if you are locked out, feeling endless.
- **`--timer-property=AccuracySec=1s`**: so it fires on time and not up to a minute later. I explain it in the next section.
- **`flush ruleset` inside the file**: what `nft list ruleset` writes does not start by clearing the rules, so loading it on top of the bad ones would add to them. With the flush inside the file, `nft -f` does everything in a single transaction: if loading fails, the current rules stay, never an empty firewall.
- **`sudo sh -c` and `&&`**: in `sudo nft list ruleset > /root/...`, your user does the redirection, not root, and it fails. Here root writes the snapshot, and the timer is only armed if it was saved and `nft -c` accepts it. The rules go through a variable first: on a full disk `nft list ruleset` leaves the file cut short and exits without an error, and the cut can fall where `nft -c` accepts it; `printf` does fail.
- **`! systemctl is-active`**: if a rollback is already armed, nothing is touched. Running the block again halfway through the change would save the bad state as good.
- **Without firewalld**: this version is for rules managed with `nft`. With firewalld, use the Rocky Linux scripts below.

To see whether it is still armed and how long it has left, `systemctl list-timers vuelta-atras.timer`.

## The test: rules that forget SSH

To check that it really works, on Ubuntu I armed the rollback at 90 s, this time without `AccuracySec`, and deliberately loaded rules that forgot the SSH port. New connections stopped getting in. The timer restored the good rules at 94 s and I got back in without going through the provider's console. In the journal, the two messages from the restore script (start and finish) have the same timestamp: the whole restore took less than a second.

Those extra 4 s are the reason for `AccuracySec=1s`. To wake the machine up less often, systemd batches timers and, unless you tell it otherwise, allows itself to delay each one by up to a minute (`AccuracySec=1min` by default, see `man systemd.timer`). In a 90-second test it does not matter; when you are locked out of your server waiting for it to come back, you would rather know exactly when it will happen.

## The open-session trap

Almost every firewall accepts traffic from connections that already exist: in nftables it is the `ct state established,related accept` rule, and firewalld does the same by default. That is correct, but it has a consequence: **your SSH session stays alive even when the new rules no longer let anyone else in**, including you as soon as you open another connection.

SSH has a similar catch: restarting `sshd` or `ssh.socket` does not cut open sessions, so yours does not warn you that the new port is not listening.

Hence the rule: **always test from a new connection**, in another terminal, and cancel the timer only once that connection has got in. If you cancel from the old session because "everything works", the safety net disappears exactly when you needed it.

## Saving and restoring the real state

The minimal version only restores the live rules. If the change also touches the SSH configuration, the firewalld files or which services are running, you need to save and restore more. For that I use two scripts: `guardar-estado` takes the snapshot of the last good state and `restaurar-estado` puts it back. Both keep their work in `/root/estado-bueno` and leave a trace in the journal with the `vuelta-atras` tag (`journalctl -t vuelta-atras`).

They are installed once:

```bash
sudo install -d -m 700 /root/estado-bueno
sudo install -m 755 guardar-estado restaurar-estado /usr/local/sbin/
```

And every change follows the same cycle:

```bash
sudo /usr/local/sbin/guardar-estado &&
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  /usr/local/sbin/restaurar-estado

# ...change, and test from ANOTHER terminal...

sudo systemctl stop vuelta-atras.timer
sudo /usr/local/sbin/guardar-estado     # the new state becomes the good one
```

The full path is not fussiness: on Rocky Linux and the rest of RHEL, `sudo`'s `secure_path` does not include `/usr/local/sbin` and `sudo guardar-estado` does not find it. On Ubuntu it would work without it, but this way the cycle is the same on both.

### Ubuntu with nftables

`/usr/local/sbin/guardar-estado`:

```sh
#!/bin/sh
# Save the current state (SSH and nftables) as the "last good state".
set -eu
# With the rollback armed, no new snapshot: it would capture the half-done change
if systemctl is-active -q vuelta-atras.timer; then echo "rollback armed: cancel it before saving" >&2; exit 1; fi
B=/root/estado-bueno
tar -C /etc/ssh/sshd_config.d -czf "$B/sshd.d.tar.gz.tmp" .
# Into a variable: on a full disk nft leaves a half-written file without failing; printf does fail
R=$(nft list ruleset)
printf 'flush ruleset\n%s\n' "$R" > "$B/ruleset.nft.tmp"
nft -c -f "$B/ruleset.nft.tmp"
: > "$B/services.tmp"
for s in knockd fwknop-server; do
  if systemctl is-active -q "$s"; then echo "$s" >> "$B/services.tmp"; fi
done
# Only now is the previous snapshot overwritten
mv "$B/sshd.d.tar.gz.tmp" "$B/sshd.d.tar.gz"
mv "$B/ruleset.nft.tmp" "$B/ruleset.nft"
mv "$B/services.tmp" "$B/services"
logger -t vuelta-atras "foto guardada"
```

- **`set -eu`**: if something fails while saving, the script stops and does not pass off a snapshot that was never taken as good.
- **`.tmp` and `mv` at the end**: if saving fails halfway, the previous snapshot stays intact. That is why the cycle chains `guardar-estado &&`: without a new snapshot, nothing is armed and nothing gets changed.
- **A compressed `tar` (`-z`)**: on restore it is checked with `tar -tzf` before anything is deleted. Uncompressed, a truncated `tar` can pass that check and leave the directory empty; with gzip, it fails.
- **The SSH drop-ins**: `/etc/ssh/sshd_config.d` holds the port file. The whole directory is saved.
- **`nft list ruleset`**: the rules loaded at that moment, not `/etc/nftables.conf`. What protects you is what is live. They go into a variable before the file because `nft` does not complain when the disk is full. If you also have `iptables-nft` rules (Docker ones, for instance), `nft -c` may reject the snapshot with `unsupported xtables compat expression`: then nothing is armed.
- **The services**: which daemons were active. Here they are the port knocking ones; change the list to yours.

`/usr/local/sbin/restaurar-estado`:

```sh
#!/bin/sh
# Go back to the last good state saved by guardar-estado. Started by a systemd timer.
set -u
B=/root/estado-bueno
# No snapshot, touch nothing: restoring blind would stop services
[ -f "$B/services" ] || { logger -t vuelta-atras "no snapshot: nothing restored"; exit 1; }
logger -t vuelta-atras "restaurando el último estado bueno"
# 1. Firewall: first, so you are not locked out even if the rest fails.
nft -f "$B/ruleset.nft"
# 2. SSH: the drop-ins from back then, and the socket regenerated with its port.
if tar -tzf "$B/sshd.d.tar.gz" >/dev/null; then
  find /etc/ssh/sshd_config.d -mindepth 1 -delete
  tar -C /etc/ssh/sshd_config.d -xzf "$B/sshd.d.tar.gz"
fi
systemctl daemon-reload
systemctl restart ssh.socket
# 3. Knocking daemons: only those that were active.
for s in knockd fwknop-server; do
  if grep -qx "$s" "$B/services" 2>/dev/null; then systemctl start "$s"; else systemctl stop "$s" 2>/dev/null; fi
done
logger -t vuelta-atras "restaurado"
```

- **`set -u` without `-e`**: the opposite of saving. If one step fails, the script carries on with the rest: better half restored with the firewall right than stopped at the first error.
- **The firewall goes first** because it is what almost always locks you out and the quickest thing to put back. If something about SSH fails later, at least the good port is already open.
- **The rules are loaded by hand**, with `nft -f`, not with `systemctl restart nftables`. The service would load `/etc/nftables.conf`, which may be exactly the file you have just broken; the snapshot is what worked. It also means it does not depend on any service starting.
- **SSH**: `find -mindepth 1 -delete` empties the directory without deleting it. Then `daemon-reload` and `restart ssh.socket`, because on Ubuntu the one listening on the port is `ssh.socket`, and its port comes from the `sshd` configuration through a generator (I cover it in [step 1 of port knocking](../cybersecurity/port_knocking.md#step-1-ssh-off-port-22)).
- **The daemons**: it starts the ones that were active in the snapshot and stops the rest.

One limit worth knowing: this snapshot does not include `/etc/nftables.conf`. If your change edited that file, the rollback restores the good rules now, but the file will be loaded on the next boot. If you are going to edit it, keep a copy yourself first or add it to the snapshot.

### Rocky Linux with firewalld

Rocky adds three things: firewalld keeps its configuration in `/etc/firewalld` and reloads it when restarted, SSH is `sshd.service` instead of a socket, and SELinux requires the restored files to have their context.

`/usr/local/sbin/guardar-estado`:

```sh
#!/bin/sh
# Save the current state (SSH, firewall, services) as the "last good state".
set -eu
# With the rollback armed, no new snapshot: it would capture the half-done change
if systemctl is-active -q vuelta-atras.timer; then echo "rollback armed: cancel it before saving" >&2; exit 1; fi
B=/root/estado-bueno
# Only what exists: firewalld and nftables may not be installed yet
set -- ssh/sshd_config.d
for f in firewalld sysconfig/nftables.conf; do
  if [ -e "/etc/$f" ]; then set -- "$@" "$f"; fi
done
tar -C /etc -czf "$B/etc.tar.gz.tmp" "$@"
# Into a variable: on a full disk nft leaves a half-written file without failing; printf does fail
R=$(nft list ruleset)
printf 'flush ruleset\n%s\n' "$R" > "$B/ruleset.nft.tmp"
# With firewalld running, nft -c rejects its table (it owns it): only check without it
systemctl is-active -q firewalld || nft -c -f "$B/ruleset.nft.tmp"
: > "$B/services.tmp"
for s in firewalld nftables knockd fwknopd; do
  if systemctl is-active -q "$s"; then echo "$s" >> "$B/services.tmp"; fi
done
# Only now is the previous snapshot overwritten
mv "$B/etc.tar.gz.tmp" "$B/etc.tar.gz"
mv "$B/ruleset.nft.tmp" "$B/ruleset.nft"
mv "$B/services.tmp" "$B/services"
logger -t vuelta-atras "foto guardada"
```

- **A single `tar` from `/etc`** with SSH and, if they exist, firewalld and the nftables configuration. The loop checks what is there first, so the same script works before and after installing firewalld. If `tar` fails (a full disk, for instance), the script stops and the previous snapshot stays intact.
- **`services.tmp`**: the list is written aside and replaces the previous one only if everything went well. It now includes the firewalls themselves: if firewalld was not active in the snapshot, restoring also means stopping it.

`/usr/local/sbin/restaurar-estado`:

```sh
#!/bin/sh
# Go back to the last good state saved by guardar-estado. Started by a systemd timer.
set -u
B=/root/estado-bueno
# No snapshot, touch nothing: restoring blind would stop services
[ -f "$B/services" ] || { logger -t vuelta-atras "no snapshot: nothing restored"; exit 1; }
logger -t vuelta-atras "restaurando el último estado bueno"
# 1. Firewall first: the rules snapshot, loaded by hand, so it does not depend on any service starting.
nft -f "$B/ruleset.nft" || { grep -qx firewalld "$B/services" && nft flush ruleset; }
# 2. Files: SSH, firewalld and nftables as they were.
if tar -tzf "$B/etc.tar.gz" >/dev/null; then
  rm -rf /etc/ssh/sshd_config.d/* /etc/firewalld
  tar -C /etc -xzf "$B/etc.tar.gz"
fi
restorecon -R /etc/ssh/sshd_config.d /etc/firewalld 2>/dev/null
systemctl restart sshd
# 3. Services: those that were active, and nothing else. firewalld/nftables reload their own configuration.
for s in firewalld nftables knockd fwknopd; do
  if grep -qx "$s" "$B/services"; then systemctl restart "$s"; else systemctl stop "$s" 2>/dev/null; fi
done
logger -t vuelta-atras "restaurado"
```

- **Firewall first, by hand**, for the same reason as on Ubuntu. Here it also acts as a bridge: when firewalld restarts in step 3, it rewrites its rules from the files already restored.
- **`|| { ... flush ruleset; }`**: the firewalld table may refuse to be loaded by hand. Only then, and only if firewalld was active in the snapshot, are the rules flushed: step 3 rebuilds them by restarting it. So if firewalld is running at restore time, any nftables tables you created separately do not come back.
- **`rm -rf /etc/firewalld`** before extracting: if the snapshot was taken without firewalld, the directory does not come back; if it was taken with it, it comes back exactly as it was, with nothing left over from the change.
- **`restorecon`**: the files `tar` creates do not necessarily carry the context the SELinux policy expects. `restorecon -R` gives it back so that `sshd` and firewalld can read them in `Enforcing`. The `2>/dev/null` is for when `/etc/firewalld` does not exist.
- **`systemctl restart sshd`**: there is no socket or generator here.
- **The services**: it restarts the ones that were active, so firewalld reloads its restored configuration, and stops the rest.

## And if you reboot: a rescue unit

`systemd-run` timers do not survive a reboot. And some things can only be checked by rebooting: that the firewall starts on its own, that the relevant daemon starts on its own, that the configuration you left is the one that loads. If any of that fails, there is no timer to save you after the reboot.

For that I use a persistent unit, in `/etc/systemd/system`, with `OnBootSec=5min`: five minutes after every boot it opens the SSH port to everyone, unless you have got in and disabled it first. This is the Ubuntu one, which uses the `inet filtro` table from [port knocking](../cybersecurity/port_knocking.md):

```ini
# /etc/systemd/system/rescate-arranque.service
[Unit]
Description=Rescate: abre SSH si nadie lo ha desactivado tras el arranque
After=nftables.service

[Service]
Type=oneshot
ExecStart=/usr/sbin/nft insert rule inet filtro input tcp dport 65022 accept
ExecStart=/usr/bin/logger -t rescate-arranque "65022 abierto a todos: el arranque no se confirmó"
```

```ini
# /etc/systemd/system/rescate-arranque.timer
[Unit]
Description=Rescate, 5 min después de arrancar

[Timer]
OnBootSec=5min
AccuracySec=1s

[Install]
WantedBy=timers.target
```

`insert`, not `add`: the rule goes first in the chain, before any other. On Rocky, the timer is the same and the service changes firewall:

```ini
# /etc/systemd/system/rescate-arranque.service (Rocky Linux)
[Unit]
Description=Rescate: abre SSH si nadie lo ha desactivado tras el arranque
After=firewalld.service

[Service]
Type=oneshot
ExecStart=/usr/bin/firewall-cmd --zone=public --add-port=65022/tcp
ExecStart=/usr/bin/logger -t rescate-arranque "65022 abierto a todos: el arranque no se confirmó"
```

`firewall-cmd` without `--permanent` changes only the live configuration: the port closes again with the next `--reload` or reboot.

The flow:

```bash
sudo systemctl daemon-reload
sudo systemctl enable rescate-arranque.timer
sudo systemctl reboot

# When it is back, and only if you got in the normal way:
sudo systemctl disable --now rescate-arranque.timer
journalctl -b -t rescate-arranque        # empty: the rescue did not fire
```

I tested it on both machines. On Ubuntu I got in with SPA at 10:05:41 UTC, with the rescue 4 min 47 s from firing: nftables and fwknop had started on their own and `sshd` was listening on 65022. On Rocky I got in at 11:15:04 UTC, 4 min 37 s before: firewalld, fwknopd and `sshd` active and SELinux in `Enforcing`. The rescue was not needed on either. When I was done, I deleted it:

```bash
sudo rm /etc/systemd/system/rescate-arranque.service /etc/systemd/system/rescate-arranque.timer
sudo systemctl daemon-reload
```

Keep the price in mind: if the boot really does fail, after 5 minutes the SSH port is open to the whole Internet until you get in and fix it. That is fine for a reboot test; do not leave it enabled.

## Troubleshooting

| Symptom | Cause | Check |
|---|---|---|
| It "works" from the open session, but a new connection does not get in | The established-connections rule keeps your session alive | Test from another terminal before cancelling the timer |
| The restore arrives several seconds late, or up to a minute | `AccuracySec=1min` by default: systemd batches timers | `--timer-property=AccuracySec=1s` |
| After a reboot, the timer is gone | It is transient: it does not survive a reboot | Persistent unit with `OnBootSec=` |
| `sudo` cannot find the scripts (RHEL) | `secure_path` does not include `/usr/local/sbin` | Call them by their full path |
| You do not know whether it is still armed | — | `systemctl list-timers vuelta-atras.timer` |
| Ubuntu: after restoring, the next boot goes back to the bad rules | The snapshot does not include `/etc/nftables.conf` | Copy the file before editing it or add it to the snapshot |
| Ubuntu: SSH restored but listening on the old port | `ssh.socket` was not regenerated | `systemctl daemon-reload` and `systemctl restart ssh.socket` |

## Best practices

- **Arm it before touching anything, not after.** The time to arm the rollback is while everything still works.
- **One change per timer.** If something fails, you know what it was.
- **Test from a new connection before cancelling.** The open session does not count.
- **Take a new snapshot when the change goes well.** Otherwise the next rollback takes you two steps back.
- **Keep the provider's console anyway.** The rollback does not save you if the machine does not boot.
- **The rescue unit, only for the test.** Disable it and delete it as soon as you get in.

## References

- `man systemd-run` (`--on-active`, `--timer-property`), `man systemd.timer` (`OnBootSec`, `AccuracySec`)
- `man nft`, `man firewall-cmd`, `man restorecon`
- [systemd-run](https://www.freedesktop.org/software/systemd/man/latest/systemd-run.html) · [systemd.timer](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html), on freedesktop.org
- [Systemd](systemd.md) · [SSH Security](ssh_security.md) · [Invisible SSH with port knocking and SPA](../cybersecurity/port_knocking.md) · [Port knocking and SPA on Rocky Linux 10 and RHEL](../cybersecurity/port_knocking_rhel.md)

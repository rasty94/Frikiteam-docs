---
title: "Open SSH without giving away the server or locking yourself out"
description: "ed25519 keys, passwords off, checking the effective configuration and fail2ban on Debian, in the order that keeps you from losing access."
updated: 2026-12-26
---

You open port 22 on the router to reach your server from outside. Within hours the authentication log fills with attempts as `root`, `admin` and `ubuntu` from half the world. With a weak password it is a matter of time.

Fixing it takes a little while. The danger lies elsewhere: a mistake in `sshd_config` locks you out. So order matters, and before you start you want **one SSH session open** that you do not close, plus another way in (the hypervisor console or a physical screen).

## First of all, does it need to be exposed?

If only you log in, the best option is not to open SSH to the internet and to get there through a VPN such as [WireGuard](wireguard.md). With several machines behind, leave just one reachable and jump from it. What follows applies in all three cases.

## The key comes first

On your laptop, an ed25519 key with a passphrase, then copy it to the server:

```bash
ssh-keygen -t ed25519 -C "antonio@portatil-2026"
ssh-copy-id -i ~/.ssh/id_ed25519.pub usuario@servidor
```

With `ssh-add` you type the passphrase once per session. Check now that you can log in with the key. Disabling passwords before verifying this is the classic way to lock yourself out.

## Then shut off passwords

Instead of editing the main file, create `/etc/ssh/sshd_config.d/10-hardening.conf`:

```bash
PermitRootLogin no
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowUsers antonio deploy
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
```

`AllowUsers` is an allow list: change the names to yours, because anyone not on it cannot get in even with a key. `KbdInteractiveAuthentication` is turned off because in some PAM setups it reopens the door to passwords.

The `10` in the name is there for a reason. In `sshd_config` [the first value read wins](https://man.openbsd.org/sshd_config), the opposite of what people usually assume. If an earlier fragment says `PasswordAuthentication yes`, your line is silently ignored. So do not trust what you wrote: ask the server what it is going to apply.

```bash
sudo sshd -t
sudo sshd -T | grep -E 'passwordauthentication|permitrootlogin|allowusers'
sudo systemctl reload ssh
```

`sshd -t` validates the syntax and `sshd -T` shows the effective values. On the RHEL family the unit is called `sshd`. Now open **a second terminal** and log in. Only once that works, close the first.

Changing the port removes noise from the logs, but does not stop someone who is after you. It replaces none of the above.

## Fail2ban as a safety net

Without passwords, brute force has nothing left to guess. Fail2ban is still useful to cut off whoever keeps trying:

```bash
sudo apt install fail2ban
```

On Debian 13 the SSH jail [comes enabled and reads from the journal](https://sources.debian.org/src/fail2ban/1.1.0-8/debian/debian-files/jail.d_defaults-debian.conf/), so the many guides that have you point it at `/var/log/auth.log` are unnecessary. What I would add is your network to the exceptions, so you do not ban yourself, in `/etc/fail2ban/jail.local`:

```ini
[sshd]
maxretry = 3
bantime = 3600
ignoreip = 127.0.0.1/8 ::1 192.168.1.0/24
```

```bash
sudo systemctl restart fail2ban
sudo fail2ban-client status sshd
```

The second command lists banned IPs. If you changed the SSH port, add `port` with the new one.

## Keys that age

A server hardened today loosens over time through `authorized_keys`: the key of the laptop you sold, the one for the script that no longer exists. Use one key per device, with a comment that identifies it, and remove any that gets lost. Scripts and CI deserve their own key, restricted with `restrict`, `from=` or `command=` so that, if it leaks, it is good for one thing only.

Once there are many users or many machines, pruning files by hand stops being viable, and that is where SSH certificates come in, which expire on their own.

## Going further

- [The full SSH page](https://docs.frikiteam.es/en/doc/linux/ssh_security/): `Match`, jump hosts, certificates and a troubleshooting table.
- [What to close on a freshly installed server](../cybersecurity/hardening_linux.md), because SSH is only one of the doors.
- [Automatic rollback](vuelta_atras_automatica.md), for remote changes that could lock you out.

---
title: "Automatic updates on Debian without nasty surprises"
description: "What unattended-upgrades installs on Debian 13, what to leave out and how to schedule the reboot so a security patch does not sit waiting for weeks."
updated: 2026-12-26
---

You have a Debian server at home that works, and for that very reason you have not logged in for weeks. Meanwhile OpenSSL or OpenSSH patches have come out, and there they are in the repository, waiting for someone to type `apt upgrade`.

Putting `apt upgrade -y` in a cron job looks like the quick way out and is a bad idea: it upgrades anything from any repository you have and does not tell you if it stops halfway. Debian has `unattended-upgrades` for this. It installs only what comes from the origins you allow, leaves out the packages you name and logs every decision.

What follows has been checked against the Debian 13 (trixie) files and documentation, not tested on a machine.

## Turning it on

```bash
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

Answer yes to the question. That writes `/etc/apt/apt.conf.d/20auto-upgrades`, which is the switch: without that file the APT timers run and upgrade nothing.

```text
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
```

## What it will install

With the [stock configuration](https://sources.debian.org/src/unattended-upgrades/2.12/data/50unattended-upgrades.Debian/) you get updates from `trixie-security` and from `trixie` itself, which only changes at each point release (13.1, 13.2…). `trixie-updates`, backports and anything third-party, such as Docker or Grafana, stay out. Nor will it ever move you to the next Debian release.

For almost any home server that split is fine and I would not widen it. Every third-party repository you add is software that gets upgraded in the small hours without you having read what changes.

## What I would leave out

Databases, to begin with. A minor PostgreSQL or MariaDB release is usually safe, but the package may restart the service in the middle of the night. Do not touch the package's `50unattended-upgrades`, because every upgrade will ask what to do with your changes. Create a file that is read afterwards:

```text
// /etc/apt/apt.conf.d/52unattended-upgrades-local
Unattended-Upgrade::Package-Blacklist {
    "postgresql-";
    "mariadb-";
};
```

These are Python regular expressions matched from the start of the name. Those packages will still show up in `apt list --upgradable` and you upgrade them yourself, with a recent backup at hand.

The other case is a Proxmox VE host. Proxmox asks you to upgrade with `apt full-upgrade` ([administration guide](https://pve.proxmox.com/pve-docs/pve-admin-guide.html)), and its repository is already out by default. Leave it that way and do not enable automatic reboot: rebooting the host means rebooting every virtual machine.

## The reboot

A new kernel protects nothing until the machine boots into it. If the box can go down for a few minutes at night, add this to the same file:

```text
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "05:00";
```

It reboots without asking, even with open sessions. If you do not want that, set `Automatic-Reboot-WithUsers` to `"false"`. A reboot that is already scheduled is cancelled with `sudo shutdown -c`.

Out of the box the installation starts between 06:00 and 07:00, so a 05:00 reboot would be left for the next day. Move the timer earlier with `sudo systemctl edit apt-daily-upgrade.timer`:

```ini
[Timer]
OnCalendar=
OnCalendar=04:00
RandomizedDelaySec=15m
```

The empty `OnCalendar=` line clears the original time. Without it you would have two triggers.

## Checking it does what you think

Before trusting it, simulate a run:

```bash
sudo unattended-upgrade --dry-run --debug
```

You will see the allowed origins, the blacklist and what it decides for each package, without installing anything. Once it runs for real, the history is in `/var/log/unattended-upgrades/unattended-upgrades.log`, and `apt-config dump | grep Unattended-Upgrade` shows the configuration merged from all files, which is the one that counts.

You still need to hear about failures. These two lines send mail only on error:

```text
Unattended-Upgrade::Mail "root";
Unattended-Upgrade::MailReport "only-on-error";
```

The catch: you need a `/usr/bin/mail` or a `sendmail` that can get the message off the machine. Mail to a local `root` nobody reads is the same as no alert.

And one thing that often catches people out. Upgrading a library does not restart the services that have it loaded. If you install `needrestart`, when it runs without a terminal it only lists them. You can check at any time with `sudo needrestart -r l` and decide what to restart.

## Going further

- [The full page](https://docs.frikiteam.es/en/doc/linux/unattended_upgrades/), with third-party origins, needrestart in automatic mode and common failures.
- [SSH security](ssh_security.md), the other half of a server you leave on its own.

---
title: "Upgrade Proxmox VE 8 to Proxmox VE 9 (Debian 13 Trixie)"
description: "How to upgrade Proxmox VE 8 to Proxmox VE 9 (Debian 13 Trixie) safely: pre-checks, pve8to9, and post-upgrade verification."
tags: ['documentation', 'proxmox', 'virtualization', 'migration', 'linux']
category: General
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: advanced
status: published
estimated_time: 3 min
prerequisites: ["Basic DevOps knowledge"]
---

# Upgrade Proxmox VE 8 to Proxmox VE 9 (Debian 13 Trixie)

> Practical guide to upgrade a node or cluster from Proxmox VE 8 (Debian 12) to Proxmox VE 9 (Debian 13). Recommended to test first in lab or have backups and maintenance window.

## 1) Pre-upgrade Checklist (essential)

- **Complete backup** of VMs/CTs and configuration (`/etc/pve`, `/etc/network/interfaces`, storage, etc.)
- **Cluster health OK**: `pvecm status`, `systemctl status pve*`, `journalctl -p err -b`
- **Free space** sufficient (min. 5-10 GB in `/` and `/var`)
- **Clean repositories**: no broken external repos, enterprise commented if no subscription
- **Kernel and packages updated** in PVE 8: `apt update && apt full-upgrade -y` and reboot
- **CPU/BIOS/firmware versions** up to date if applicable (especially for ZFS)
- **Maintenance window**: planned; service interruption likely
- **Starting version**: PVE 8.4.1 or later on every node. PVE 8 [has been unsupported since August 2026](https://pve.proxmox.com/wiki/FAQ)
- **Hyper-converged Ceph**: on Ceph 19.2 Squid before you start
- **`pve8to9 --full`** with no pending errors; run it again after each fix and after upgrading

## 2) Preparation in PVE 8 (Bookworm)

Make sure you're fully up to date in PVE 8:

```bash
apt update && apt full-upgrade -y
reboot
```

Disable enterprise repos if you don't have subscription:

```bash
sed -i.bak 's/^deb /# deb /' /etc/apt/sources.list.d/pve-enterprise.list || true
apt update
```

## 3) Switch to Proxmox 9 repos (Trixie)

Add the PVE 9 repository in deb822 format, as the [official guide](https://pve.proxmox.com/wiki/Upgrade_from_8_to_9) does. This is `pve-no-subscription`; with a subscription, use the `enterprise` one from the guide:

```bash
cat > /etc/apt/sources.list.d/proxmox.sources << EOF
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

Move the Debian base repositories to `trixie`:

```bash
sed -i 's/bookworm/trixie/g' /etc/apt/sources.list
```

Check `/etc/apt/sources.list.d/`: delete the old PVE 8 entry, adapt or comment out the other Bookworm entries (including Ceph, which the official guide moves to `ceph-squid` for Trixie) and verify the result with `apt update` and `apt policy`.

## 4) Perform the major upgrade

Update indexes and perform dist-upgrade:

```bash
apt update
apt dist-upgrade -y
```

Resolve configuration prompts if they appear (keep local files unless you know otherwise). When finished, reboot:

```bash
reboot
```

Verify version after reboot:

```bash
pveversion -v
cat /etc/os-release | grep PRETTY_NAME
```

## 5) Post-upgrade validations

- UI at `https://<host>:8006` functional and without errors
- Services OK:

```bash
systemctl status pvedaemon pve-cluster pveproxy
journalctl -p err -b | tail -n +1
```

- Network operational; if using `ifupdown`, confirm `/etc/network/interfaces` and bridges/bonds
- Storages mounted and accessible (LVM, ZFS, NFS, CIFS)
- ZFS healthy:

```bash
zpool status
```

- Scheduled backups active and tested

## 6) Notes and common changes in PVE 9

- Base Debian 13 (trixie), newer packages and kernels
- Possible changes in network/storage drivers; verify interface names
- If using `networkd` vs `ifupdown`, make sure to use only one network stack
- Enterprise repo may come enabled; comment if you don't have subscription

## 7) Rollback (options and warnings)

No supported automatic rollback exists between major versions. Options:

- Restore from complete system backup (host image or snapshot)
- Reinstall PVE 8 and restore VM/CT backups
- If network fails, maintain physical access to correct `/etc/network/interfaces`

## 8) Useful commands

```bash
# Simulate before (optional)
apt -o APT::Get::Trivial-Only=true dist-upgrade

# See held packages
apt-mark showhold || true

# Clean obsolete packages
apt autoremove --purge
apt clean
```

## References

- [Official PVE 9 upgrade](https://pve.proxmox.com/wiki/Upgrade_from_8_to_9)
- [Release notes](https://pve.proxmox.com/wiki/Roadmap)
- [Debian 13 repos](https://www.debian.org/releases/trixie/)
- [Install Proxmox VE 9 on Debian 13 (Trixie)](proxmox_en_debian13.md)
- [Proxmox VE - Complete Enterprise Virtualization Guide](../proxmox/proxmox_base.md)

---
title: "From Proxmox VE 8 to 9 without reinstalling: the order of the steps"
description: "In-place upgrade of a node from Proxmox VE 8 to 9: what to check with pve8to9, how to switch repositories and what can fail on reboot."
updated: 2026-12-26
---

You have a Proxmox VE 8 that works and that you have been leaving alone. It has been [unsupported since August 2026](https://pve.proxmox.com/wiki/FAQ), so it is time to move to 9. It can be done on the same server with `apt`, without reinstalling, as long as you respect the order. The reference is the [official guide](https://pve.proxmox.com/wiki/Upgrade_from_8_to_9), and what follows is its path for one node.

The commands come from that guide; they have not been tested on a machine here.

## What has to be in place first

First, backups of the machines and containers that you have **restored at least once**, plus `/etc/pve` and the network configuration. There is no supported way back from 9 to 8: if it goes wrong, you reinstall and restore.

Second, a way to reach the server that does not depend on its network, such as IPMI or a monitor and keyboard. If you only have SSH, work inside `tmux` or `screen`. Do not use the web UI console, which drops halfway.

Third, at least 5 GB free on `/`, preferably more than 10. And if you run hyper-converged Ceph, upgrade it to 19.2 (Squid) beforehand.

## Ask pve8to9

```bash
apt update && apt dist-upgrade
pveversion               # 8.4.1 at least
pve8to9 --full
```

`pve8to9` only looks and warns, it changes nothing. Fix what it points out and run it again until nothing left worries you. In a cluster, move off the node the machines that must stay running.

## Switch repositories

```bash
sed -i 's/bookworm/trixie/g' /etc/apt/sources.list
sed -i 's/bookworm/trixie/g' /etc/apt/sources.list.d/pve-enterprise.list   # if it exists

# only without a subscription
cat > /etc/apt/sources.list.d/proxmox.sources << EOF
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

With a subscription do not add that block: use the enterprise repository shown in the guide. Check `/etc/apt/sources.list.d/`, delete the old PVE 8 entry, move the Ceph one to Trixie and comment out anything third-party that has no version for the new base.

## Upgrade

```bash
apt update
apt policy
apt dist-upgrade
```

`apt policy` is the moment to stop: if anything from Bookworm shows up or the Proxmox repository is missing, fix it before going on. If `apt` proposes **removing `proxmox-ve`**, say no. It usually means a Trixie repository is missing, or that you installed Proxmox on top of Debian and the `linux-image-amd64` package is in the way.

During the upgrade it will ask about configuration files you have touched. Look at the differences; the official guide says what to choose for the usual ones, such as `sshd_config`, `lvm.conf` or `grub`.

```bash
pve8to9 --full
reboot
```

## What may surprise you afterwards

A network card may change name with the new kernel and leave you offline, which is when you are grateful for out-of-band access. Whatever you had in `/etc/sysctl.conf` stops applying: move it to `/etc/sysctl.d/`. Containers with a very old systemd, such as CentOS 7 or Ubuntu 16.04, are no longer supported.

Check the web UI (reload without cache), the storages, the network bridges and that the next scheduled backup finishes properly. In a cluster, repeat everything node by node and do not call the migration finished until all of them are on 9.

If the server is old, or you use third-party storage plugins, vGPU or passthrough, read the guide's known issues first.

## Where to go next

- [The full page](https://docs.frikiteam.es/en/doc/curiosidades/upgrade_pve8_a_pve9/) with the checklist.
- [Known issues in the official guide](https://pve.proxmox.com/wiki/Upgrade_from_8_to_9#Known_Upgrade_Issues).

---
title: "Install Proxmox VE 9 on Debian 13 (Trixie)"
description: "Step-by-step installation of Proxmox VE 9 on Debian 13 (Trixie): repositories, kernel, network bridge, and checks."
tags: ['documentation', 'proxmox', 'virtualization', 'linux']
category: General
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: advanced
status: published
estimated_time: 13 min
prerequisites: ["Basic DevOps knowledge"]
---

# Install Proxmox VE 9 on Debian 13 (Trixie)

> This guide describes how to install Proxmox VE 9.x on a minimal Debian 13 (Trixie) installation. It is oriented towards home and lab environments. For production, follow the official Proxmox documentation.

## Prerequisites

- **Base system**: Debian 13 minimal (amd64) with network and sudo access
- **Hostname** configured (FQDN recommended)
- **Updates applied** and reboot if kernel requires it
- **Root access** or user with sudo

## 1) Prepare the system

Update the system and essential packages:

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y curl gnupg lsb-release ca-certificates apt-transport-https
```

Configure the hostname and `/etc/hosts` (adjust `pve01` and the domain):

```bash
echo "pve01.example.lan" | sudo tee /etc/hostname
sudo hostnamectl set-hostname pve01.example.lan
# Remove the 127.0.1.1 line Debian leaves: the hostname must resolve to the real IP
sudo sed -i.bak '/^127\.0\.1\.1/d' /etc/hosts
cat <<'EOF' | sudo tee -a /etc/hosts
# Proxmox
192.168.1.10  pve01.example.lan pve01
EOF
hostname --ip-address   # must return the real IP
```

If you want, disable `swap` (optional, the official guide does not ask for it):

```bash
sudo swapoff -a
sudo sed -i.bak '/\sswap\s/s/^/#/' /etc/fstab
```

Configure timezone and NTP:

```bash
sudo timedatectl set-timezone Europe/Madrid
sudo apt install -y chrony   # the official guide advises against systemd-timesyncd on servers
```

## 2) Proxmox Repositories

Add the `pve-no-subscription` repository (suitable for lab) for Proxmox 9 on Debian 13 (trixie):

```bash
sudo wget https://enterprise.proxmox.com/debian/proxmox-archive-keyring-trixie.gpg -O /usr/share/keyrings/proxmox-archive-keyring.gpg
sha256sum /usr/share/keyrings/proxmox-archive-keyring.gpg
# 136673be77aba35dcce385b28737689ad64fd785a797e57897589aed08db6e45

sudo tee /etc/apt/sources.list.d/pve-install-repo.sources <<'EOF'
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

## 3) Install Proxmox VE

First the Proxmox kernel and a reboot; then the packages ([official guide](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie)):

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y proxmox-default-kernel
sudo reboot
```

```bash
sudo apt install -y proxmox-ve postfix open-iscsi chrony
sudo apt remove linux-image-amd64 'linux-image-6.12*'
sudo update-grub
sudo apt remove os-prober
sudo reboot
```

- Select `No configuration` in Postfix if you won't send mail from the host.
- Removing the Debian kernel avoids trouble in later upgrades. `os-prober` can add VM partitions to the boot menu; keep it only if you dual boot.

## 4) First Web UI Access

Access via browser at:

- https://pve01.example.lan:8006
- User: `root`
- Authentication: `PAM` (default)

A subscription notice will appear: without a key, that is expected.

## 5) Recommended Settings

- Update the system from `Shell` or the UI.
- Configure `Datacenter → Storage` according to your disks (LVM-Thin, ZFS, NFS, CIFS).
- Enable `open-iscsi` at boot:

```bash
sudo systemctl enable --now iscsid
```

- If using ZFS, adjust ARC if RAM is limited:

```bash
echo "options zfs zfs_arc_max=$((4*1024*1024*1024))" | sudo tee /etc/modprobe.d/zfs.conf
sudo update-initramfs -u
```

### Network and `vmbr0` bridge (ifupdown: /etc/network/interfaces)

Proxmox manages networking with `ifupdown2` and `/etc/network/interfaces`, which is what the web interface reads. Do not define `vmbr0` with `systemd-networkd`. Use these examples as a starting point:

- Make sure to include the line for `interfaces.d` directory (optional):

```bash
sudo mkdir -p /etc/network/interfaces.d
printf "source /etc/network/interfaces.d/*\n" | sudo tee -a /etc/network/interfaces >/dev/null
```

- Example 1: physical interface in manual mode + `vmbr0` bridge with static IP:

```text
auto lo
iface lo inet loopback

# Physical interface without IP; IP goes in the bridge
auto eno1
iface eno1 inet manual

# Main bridge for VMs/CTs
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports eno1
    bridge-stp off
    bridge-fd 0
```

- Example 2: 802.3ad bonding (LACP) over two NICs and bridge on top:

```text
# LACP Bond
auto bond0
iface bond0 inet manual
    bond-slaves eno1 eno2
    bond-miimon 100
    bond-mode 802.3ad
    bond-xmit-hash-policy layer3+4
    lacp-rate 1

# Bridge with IP over the bond
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports bond0
    bridge-stp off
    bridge-fd 0
```

- Optional: VLAN-aware bridge (management without IP or with IP in a VLAN):

```text
# VLAN-aware bridge (no IP)
auto vmbr0
iface vmbr0 inet manual
    bridge-ports bond0
    bridge-stp off
    bridge-fd 0
    bridge-vlan-aware yes

# VLAN interface for management (e.g. VLAN 10)
auto vmbr0.10
iface vmbr0.10 inet static
    address 192.168.10.10/24
    gateway 192.168.10.1
```

- Network reload and utilities:

```bash
sudo ifreload -a || sudo systemctl restart networking
ip -br a
bridge link
```

- Troubleshooting tips:

- Verify interface names (e.g. `ip -br a`), they may vary (`ens18`, `enp3s0`, etc.)
- Check that there are no two simultaneous gateways or active DHCP on the same network
- If using LACP, configure the switch port as LAG/802.3ad and ensure all bond members match
- Avoid conflicts with NetworkManager: disable it if it manages the same NICs (`systemctl disable --now NetworkManager`)

## 6) Enterprise Repository Cleanup (optional)

To avoid Enterprise repo notices without subscription:

```bash
sudo sed -i.bak '/^Types:/a Enabled: false' /etc/apt/sources.list.d/pve-enterprise.sources
sudo apt update
```

## 7) Backup and snapshots

- Configure `Datacenter → Backup` with local or remote storage
- Test a manual `backup` and restoration of a test VM
- Enable `Guest Agent` in VMs for better integrations

## 8) Useful CLI

```bash
# Cluster and services status
pveversion -v
systemctl status pvedaemon pve-cluster pveproxy

# Disks and ZFS
lsblk
zpool status

# Networks
ip -br a
bridge link

```

## References

- [Official documentation](https://pve.proxmox.com/wiki/Main_Page)
- [Proxmox repos](https://pve.proxmox.com/wiki/Package_Repositories)
- [Proxmox 9 on Debian guide](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie)
- [Upgrade Proxmox VE 8 to Proxmox VE 9 (Debian 13 Trixie)](upgrade_pve8_a_pve9.md)

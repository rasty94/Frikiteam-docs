---
title: "Proxmox VE - Complete Enterprise Virtualization Guide"
tags: ['proxmox', 'virtualization', 'containers', 'backups']
description: "Learn to install, configure and manage Proxmox Virtual Environment. Complete virtualization guide with KVM, LXC, clustering and high availability."
keywords: "Proxmox VE, virtualization, KVM, LXC, clustering, high availability, Debian, open source"
sync_date: "2025-11-15"
updated: 2027-01-02
last_reviewed: 2026-12-26
difficulty: beginner
category: Virtualization
status: published
estimated_time: 28 min
prerequisites: ["None"]
---

Complete guide to Proxmox Virtual Environment: enterprise-grade open-source virtualization platform.

## 📋 Table of Contents

- [Introduction](#introduction)
- [Installation](#installation)
- [Basic Configuration](#basic-configuration)
- [Virtual Machine Management](#virtual-machine-management)
- [LXC Containers](#lxc-containers)
- [Storage](#storage)
- [Networking](#networking)
- [Backup and Recovery](#backup-and-recovery)
- [Clustering](#clustering)
- [Security](#security)
- [Monitoring](#monitoring)
- [Use Cases](#use-cases)
- [Useful Tools](#useful-tools)
- [References](#references)

## Introduction

Proxmox Virtual Environment (Proxmox VE) is an enterprise-grade open-source virtualization platform that combines:

- **Virtual machine virtualization** (KVM/QEMU)
- **LXC containers** for lightweight applications
- **Unified web management** with intuitive interface
- **Distributed storage** with multiple options
- **Clustering** for high availability
- **Integrated backup** with multiple destinations

### Key Features

- **Open source**: Based on Debian GNU/Linux
- **High performance**: KVM for hardware virtualization
- **Scalability**: Native clustering for multiple nodes
- **Flexibility**: Support for multiple storage types
- **Security**: Isolated LXC containers
- **Monitoring**: Real-time metrics

## Installation

### System Requirements

- **CPU**: 64-bit with virtualization support (Intel VT-x/AMD-V)
- **RAM**: Minimum 4GB, recommended 8GB+
- **Storage**: Minimum 32GB, recommended 100GB+
- **Network**: Configured network interface

### Installation from ISO

1. **Download ISO** from [proxmox.com](https://www.proxmox.com/en/downloads)
2. **Create bootable USB** or use PXE
3. **Boot** from installation media
4. **Follow** the installation wizard

```bash
# Unattended installation: the answer file is a TOML (answer.toml)
# that gets embedded in the ISO with proxmox-auto-install-assistant
proxmox-auto-install-assistant prepare-iso /path/proxmox-ve.iso \
  --fetch-from iso --answer-file /path/answer.toml
```

The file format is documented in [Automated Installation](https://pve.proxmox.com/wiki/Automated_Installation).

### Installation on Debian

```bash
# Proxmox VE 9 on Debian 13 (Trixie). Follow the official guide first:
# hostname and /etc/hosts come before this.
cat > /etc/apt/sources.list.d/pve-install-repo.sources << EOF
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
wget https://enterprise.proxmox.com/debian/proxmox-archive-keyring-trixie.gpg \
  -O /usr/share/keyrings/proxmox-archive-keyring.gpg

apt update && apt full-upgrade
apt install proxmox-default-kernel
systemctl reboot
# After the reboot
apt install proxmox-ve postfix open-iscsi chrony
```

Official guide: [Install Proxmox VE on Debian 13 Trixie](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie).

## Basic Configuration

### Web Interface Access

```text
# Access URL
https://SERVER-IP:8006

# Default credentials
Username: root
Password: (configured during installation)
```

### Network Configuration

```bash
# Edit network configuration
nano /etc/network/interfaces

# Example configuration
auto lo
iface lo inet loopback

auto vmbr0
iface vmbr0 inet static
    address 192.168.1.100/24
    gateway 192.168.1.1
    bridge-ports eth0
    bridge-stp off
    bridge-fd 0
```

### DNS Configuration

```bash
# Edit resolv.conf
nano /etc/resolv.conf

# Add DNS servers
nameserver 8.8.8.8
nameserver 8.8.4.4
```

## Virtual Machine Management

### Create VM from Web Interface

1. **Navigate** to Datacenter → Node → Create VM
2. **Configure** basic parameters:

   - **General**: Name, ID, OS Type
   - **OS**: ISO image, OS version
   - **System**: SCSI controller, Qemu agent
   - **Hard Disk**: Size, storage location
   - **CPU**: Sockets, cores
   - **Memory**: RAM allocation
   - **Network**: Bridge, model

### Create VM from Command Line

```bash
# Create VM with ID 100
qm create 100 --name "Ubuntu-Server" --memory 2048 --cores 2

# Add disk
qm set 100 --scsi0 local-lvm:32

# Add ISO
qm set 100 --ide2 local:iso/ubuntu-22.04-server-amd64.iso,media=cdrom

# Configure boot
qm set 100 --boot order='scsi0;ide2'

# Configure network
qm set 100 --net0 virtio,bridge=vmbr0

# Start VM
qm start 100
```

### Advanced VM Management

```bash
# Clone VM
qm clone 100 101 --name "Ubuntu-Server-Clone"

# Migrate VM
qm migrate 100 target-node --online

# Snapshot
qm snapshot 100 snap1

# Backup
vzdump 100 --storage local --mode snapshot

# Monitor
qm monitor 100
```

## LXC Containers

### Create Container

```bash
# Create Ubuntu container
pct create 200 local:vztmpl/ubuntu-22.04-standard_22.04-1_amd64.tar.zst \
  --hostname ubuntu-ct \
  --memory 512 \
  --cores 1 \
  --rootfs local-lvm:8 \
  --net0 name=eth0,bridge=vmbr0,ip=192.168.1.200/24,gw=192.168.1.1

# Start container
pct start 200

# Access container
pct enter 200
```

### Container Management

```bash
# List containers
pct list

# Stop container
pct stop 200

# Restart container
pct reboot 200

# Clone container
pct clone 200 201

# Backup
vzdump 200 --storage local --mode snapshot
```

## Storage

### Storage Types

- **local**: Local storage on the node
- **local-lvm**: LVM for VMs and containers
- **NFS**: Network file system
- **Ceph**: Distributed storage
- **iSCSI**: Network block storage
- **ZFS**: Advanced file system

### Configure NFS

```bash
# Add NFS storage
pvesm add nfs nfs-storage --server 192.168.1.10 --export /mnt/storage --content images,iso,vztmpl
```

### Configure Ceph

```bash
# On every node: install the Ceph packages
pveceph install

# On one node: initial configuration, with a dedicated network
pveceph init --network 10.10.10.0/24

# On at least three nodes: a monitor and the OSDs (wipes whatever is on the disk)
pveceph mon create
pveceph osd create /dev/sdb

# Once: create the pool and add it as storage
pveceph pool create vmpool --add_storages
```

## Networking

### Bridge Configuration

```bash
# Simple bridge
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.100/24
    gateway 192.168.1.1
    bridge-ports eth0
    bridge-stp off
    bridge-fd 0
```

### VLAN

```bash
# Bridge with VLAN
auto vmbr0.100
iface vmbr0.100 inet static
    address 192.168.100.100/24
    vlan-raw-device vmbr0
```

### Bonding

```bash
# Bond of two interfaces
auto bond0
iface bond0 inet manual
    bond-slaves eth0 eth1
    bond-mode 802.3ad
    bond-miimon 100

auto vmbr0
iface vmbr0 inet static
    address 192.168.1.100/24
    gateway 192.168.1.1
    bridge-ports bond0
    bridge-stp off
    bridge-fd 0
```

## Backup and Recovery

### Configure Backup

```bash
# Scheduled jobs are created in Datacenter -> Backup
# and are stored in /etc/pve/jobs.cfg
cat /etc/pve/jobs.cfg
```

### Manual Backup

```bash
# Back up a VM or a container (same command)
vzdump 100 --storage local --mode snapshot --compress zstd
vzdump 200 --storage local --mode snapshot --compress zstd

# Restore: mind the argument order. Use a free ID to test
qmrestore /var/lib/vz/dump/vzdump-qemu-100-<date>.vma.zst 110
pct restore 210 /var/lib/vz/dump/vzdump-lxc-200-<date>.tar.zst
```

## Clustering

### Create Cluster

```bash
# On first node
pvecm create cluster1

# On additional nodes
pvecm add 192.168.1.100
```

### Cluster Management

```bash
# View cluster status
pvecm status

# Migrate VM between nodes
qm migrate 100 node2 --online

# Configure HA (High Availability)
ha-manager add vm:100
ha-manager add ct:200
```

## Security

### Firewall Configuration

```bash
# The firewall is configured in the GUI or in files under /etc/pve/firewall/
# /etc/pve/firewall/cluster.fw
#   [OPTIONS]
#   enable: 1
# Before enabling it, make sure your management network reaches ports 8006 and 22

# Enable filtering on a VM interface (rules go in 100.fw)
# Also, 100.fw needs enable: 1 under [OPTIONS] (VM -> Firewall -> Options)
qm set 100 --net0 virtio,bridge=vmbr0,firewall=1
```

### SSL Certificates

```bash
# Let's Encrypt with the built-in ACME client (port 80 reachable from the Internet)
pvenode acme account register default admin@yourdomain.com
pvenode config set --acme domains=proxmox.yourdomain.com
pvenode acme cert order
```

## Monitoring

### System Metrics

```bash
# View resource usage
pvesm status
qm list
pct list

# Network monitoring
iftop -i vmbr0
```

### Logs

```bash
# Proxmox services
journalctl -u pvedaemon -u pveproxy -f

# Tasks (backups, migrations...)
ls /var/log/pve/tasks/
```

## Use Cases

### Development Environment

```bash
# Create development VM
qm create 300 --name "Dev-Ubuntu" --memory 4096 --cores 4
qm set 300 --scsi0 local-lvm:50
qm set 300 --net0 virtio,bridge=vmbr0
qm set 300 --ide2 local:iso/ubuntu-22.04-desktop-amd64.iso,media=cdrom
```

### Web Server

```bash
# Create container for web
pct create 400 local:vztmpl/ubuntu-22.04-standard_22.04-1_amd64.tar.zst \
  --hostname webserver \
  --memory 1024 \
  --cores 2 \
  --rootfs local-lvm:20 \
  --net0 name=eth0,bridge=vmbr0,ip=192.168.1.10/24,gw=192.168.1.1
```

### Database Server

```bash
# VM for database
qm create 500 --name "DB-Server" --memory 8192 --cores 4
qm set 500 --scsi0 local-lvm:100
qm set 500 --scsi1 local-lvm:200  # Additional disk for data
qm set 500 --net0 virtio,bridge=vmbr0
```

## Best Practices

- ✅ **Use snapshots** before important changes
- ✅ **Configure automatic backups** regularly
- ✅ **Monitor system resources**
- ✅ **Use LXC containers** for lightweight applications
- ✅ **Configure HA** for critical services
- ✅ **Keep system updated**
- ✅ **Document important configurations**
- ✅ **Use VLANs** to separate networks

## Useful Tools

### ProxMenux

[ProxMenux](https://github.com/MacRimi/ProxMenux) is a community, interactive terminal menu for common Proxmox VE tasks. Installation is in its README; review the script before running it as root.

### PVETUI

PVETUI (Proxmox Virtual Environment Terminal User Interface) is a terminal-based user interface tool written in Go that allows you to manage Proxmox VE entirely from the terminal, inspired by tools like k9s and lazydocker.

**Main features:**

- Fast performance and smooth navigation between nodes, VMs, and containers
- Complete management of virtual machines, LXC containers, and Proxmox clusters
- Support for multiple connection profiles
- Secure authentication with API tokens or passwords, with automatic token renewal
- Integrated SSH shells and embedded VNC access
- Plugin support (including Community Scripts installer)
- Vim-style keyboard navigation (h, j, k, l, etc.)
- Customizable themes and cross-platform (Linux, macOS, Windows)

**Installation:**

```bash
# Option 1: Using Go (Linux/macOS)
go install github.com/devnullvoid/pvetui/cmd/pvetui@latest

# Option 2: Precompiled binaries
# Download from https://github.com/devnullvoid/pvetui/releases

# Option 3: Using package managers
# Arch Linux: yay -S pvetui-bin
# macOS: brew install --cask devnullvoid/pvetui/pvetui
# Windows: scoop bucket add pvetui https://github.com/devnullvoid/scoop-pvetui; scoop install pvetui

# Option 4: Docker
git clone https://github.com/devnullvoid/pvetui.git
cd pvetui
cp .env.example .env
docker compose run --rm pvetui
```

**Basic usage:**

- Run `pvetui` to start the interface
- On first launch, configure connection profile
- Navigate with Alt+1 (Nodes), Alt+2 (Guests), Alt+3 (Tasks)
- Use 'm' for action menus, 's' for SSH, 'v' for VNC

## References

- [Official documentation](https://pve.proxmox.com/pve-docs/)
- [Proxmox Wiki](https://pve.proxmox.com/wiki/Main_Page)
- [Community forum](https://forum.proxmox.com/)
- [Git repository](https://git.proxmox.com/)
- [Downloads](https://www.proxmox.com/en/downloads)
- [PVETUI](https://github.com/devnullvoid/pvetui)
- [Upgrade Proxmox VE 8 to Proxmox VE 9 (Debian 13 Trixie)](../curiosidades/upgrade_pve8_a_pve9.md)

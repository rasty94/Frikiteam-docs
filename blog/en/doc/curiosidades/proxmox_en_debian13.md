---
title: "Installing Proxmox VE 9 on top of a Debian 13 you already have"
description: "When it pays off to build Proxmox on Debian instead of using the ISO, and the steps in order: hostname, kernel, packages and network bridge."
updated: 2026-12-26
---

You have a server with a freshly installed Debian 13, partitioned the way you wanted, and you want it to be a hypervisor too. It can be done.

If you do not have that reason, use the Proxmox ISO. It is the recommended route and saves you everything that follows. Installing on top of Debian makes sense when you need a partition layout the installer does not give you. This follows the [official guide](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie), not tested on a machine here.

Start from a minimal amd64 Debian, with a static IP, no desktop and administrator access.

## The name has to resolve to the real IP

Debian usually leaves a `127.0.1.1` line with the hostname in `/etc/hosts`. Proxmox needs that name to point to a non-loopback IP, and otherwise the cluster services fail. Replace the IP and name with yours:

```bash
sudo sed -i.bak '/^127\.0\.1\.1/d' /etc/hosts
echo "192.168.1.10  pve01.example.lan pve01" | sudo tee -a /etc/hosts
hostname --ip-address   # must return 192.168.1.10, not 127.x
```

Do not go on until the last command returns the right address.

## The repository

```bash
sudo wget https://enterprise.proxmox.com/debian/proxmox-archive-keyring-trixie.gpg -O /usr/share/keyrings/proxmox-archive-keyring.gpg
sha256sum /usr/share/keyrings/proxmox-archive-keyring.gpg
# it must match:
# 136673be77aba35dcce385b28737689ad64fd785a797e57897589aed08db6e45

sudo tee /etc/apt/sources.list.d/pve-install-repo.sources <<'EOF'
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

This is the no-subscription repository, fine for home or lab. If you are going to use it in production, the subscription gives access to the enterprise repository.

## Kernel first

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y proxmox-default-kernel
sudo reboot
```

The order matters: some Proxmox packages expect features of its kernel, so you boot into it before installing anything else.

## Then Proxmox

```bash
sudo apt install -y proxmox-ve postfix open-iscsi chrony
sudo apt remove linux-image-amd64 'linux-image-6.12*'
sudo update-grub
sudo apt remove os-prober
```

Postfix will ask how to send mail. If you have no mail server of your own, `Local only` is enough.

The Debian kernel is removed so it does not cause trouble in later upgrades. `os-prober` is removed because it scans every partition, including those of your virtual machines, and may offer them at boot; if you dual boot, keep it.

The installation adds the enterprise repository. Without a subscription, `apt update` will complain: add `Enabled: false` to `/etc/apt/sources.list.d/pve-enterprise.sources`.

## The network bridge

Open `https://pve01.example.lan:8006` and log in as `root` with PAM authentication. For machines to reach the network you need a bridge, `vmbr0`, which installing on Debian does not create. Proxmox manages it in `/etc/network/interfaces`, and you can create it from the web UI or write it like this, with your card's real name instead of `eno1`:

```text
auto lo
iface lo inet loopback

auto eno1
iface eno1 inet manual

auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports eno1
    bridge-stp off
    bridge-fd 0
```

The IP moves from the card to the bridge. Make this change with physical or remote console access: one mistake here and you can no longer get in over SSH.

With networking up, define storage under Datacenter, schedule backups and restore a test machine before trusting them.

## Where to go next

- [The full page](https://docs.frikiteam.es/en/doc/curiosidades/proxmox_en_debian13/), with bonding, VLANs and later tuning.
- [cloud-init templates](../proxmox/cloud_init_templates.md) for your first machines.
